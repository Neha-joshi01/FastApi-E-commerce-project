import traceback
from decimal import Decimal, InvalidOperation
from datetime import datetime

import stripe
from fastapi import HTTPException
from fastapi.responses import Response
from sqlalchemy.orm import Session

from app.config import STRIPE_SECRET_KEY, FRONTEND_URL
from app.models.order import Order
from app.models.payment import Payment

stripe.api_key = STRIPE_SECRET_KEY
from io import BytesIO
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas

def create_checkout_session_service(order_id: int, current_user, db: Session):
    try:
        if not STRIPE_SECRET_KEY:
            raise HTTPException(status_code=500, detail="Stripe secret key is missing")

        if not FRONTEND_URL:
            raise HTTPException(status_code=500, detail="FRONTEND_URL is missing")

        order = db.query(Order).filter(Order.id == order_id).first()
        if not order:
            raise HTTPException(status_code=404, detail="Order not found")

        user_role = (getattr(current_user, "role", "") or "").lower()
        current_user_id = getattr(current_user, "id", None)

        if order.user_id != current_user_id and user_role != "admin":
            raise HTTPException(status_code=403, detail="Not allowed")

        if (order.payment_status or "").lower() == "paid":
            raise HTTPException(status_code=400, detail="Order already paid")

        try:
            amount_rupees = Decimal(str(order.total_amount or 0))
        except (InvalidOperation, TypeError, ValueError):
            raise HTTPException(status_code=400, detail="Invalid order total amount")

        amount_paise = int(amount_rupees * 100)

        if amount_paise <= 0:
            raise HTTPException(status_code=400, detail="Invalid order amount")

        session = stripe.checkout.Session.create(
            mode="payment",
            payment_method_types=["card"],
            line_items=[
                {
                    "price_data": {
                        "currency": "inr",
                        "product_data": {
                            "name": f"Order #{order.id}",
                        },
                        "unit_amount": amount_paise,
                    },
                    "quantity": 1,
                }
            ],
            success_url=f"{FRONTEND_URL}/payment-success?session_id={{CHECKOUT_SESSION_ID}}",
            cancel_url=f"{FRONTEND_URL}/payment-cancel?order_id={order.id}",
            metadata={
                "order_id": str(order.id),
                "user_id": str(current_user_id),
            },
            customer_email=order.user_email if getattr(order, "user_email", None) else None,
        )

        existing_payment = (
            db.query(Payment)
            .filter(Payment.stripe_session_id == session.id)
            .first()
        )

        if not existing_payment:
            payment = Payment(
                order_id=order.id,
                stripe_session_id=session.id,
                amount=amount_rupees,
                currency="inr",
                status="PENDING",
                payment_method="card",
            )
            db.add(payment)
            db.commit()
            db.refresh(payment)

        return {
            "session_id": session.id,
            "checkout_url": session.url,
        }

    except HTTPException:
        raise

    except stripe.error.StripeError as e:
        db.rollback()
        print("Stripe error:", repr(e))
        traceback.print_exc()
        message = getattr(e, "user_message", None) or str(e)
        raise HTTPException(status_code=400, detail=message)

    except Exception as e:
        db.rollback()
        print("General error:", repr(e))
        traceback.print_exc()
        raise HTTPException(
            status_code=500,
            detail=f"Payment session creation failed: {str(e)}",
        )


def handle_stripe_webhook_service(
    payload: bytes,
    sig_header: str | None,
    webhook_secret: str,
    db: Session,
):
    if not webhook_secret:
        raise HTTPException(status_code=500, detail="Stripe webhook secret is missing")

    try:
        event = stripe.Webhook.construct_event(
            payload=payload,
            sig_header=sig_header,
            secret=webhook_secret,
        )
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid payload")
    except stripe.error.SignatureVerificationError:
        raise HTTPException(status_code=400, detail="Invalid signature")

    try:
        event_type = event["type"]
        data = event["data"]["object"]

        print("Webhook received:", event_type)

        if event_type == "checkout.session.completed":
            session_id = data.get("id")
            payment_intent_id = data.get("payment_intent")

            payment = (
                db.query(Payment)
                .filter(Payment.stripe_session_id == session_id)
                .first()
            )

            if not payment:
                print("Payment row not found for session:", session_id)
                return {"received": True, "message": "Payment not found"}

            payment.stripe_payment_intent_id = payment_intent_id
            payment.status = "SUCCESS"

            payment_method_types = data.get("payment_method_types") or []
            if payment_method_types:
                payment.payment_method = ",".join(payment_method_types)

            order = db.query(Order).filter(Order.id == payment.order_id).first()
            if order:
                order.payment_status = "Paid"
                order.status = "Confirmed"

            db.commit()

        elif event_type in ["checkout.session.async_payment_failed", "payment_intent.payment_failed"]:
            session_id = data.get("id")

            # for payment_intent.payment_failed, data["id"] is payment_intent id
            payment = (
                db.query(Payment)
                .filter(
                    (Payment.stripe_session_id == session_id)
                    | (Payment.stripe_payment_intent_id == session_id)
                )
                .first()
            )

            if not payment:
                print("Payment row not found for failed payment:", session_id)
                return {"received": True, "message": "Payment not found"}

            payment.status = "FAILED"

            order = db.query(Order).filter(Order.id == payment.order_id).first()
            if order:
                order.payment_status = "Failed"

            db.commit()

        return {"received": True}

    except HTTPException:
        raise

    except Exception as e:
        db.rollback()
        print("Webhook error:", repr(e))
        traceback.print_exc()
        raise HTTPException(
            status_code=500,
            detail=f"Webhook handling failed: {str(e)}",
        )


def verify_checkout_session_service(session_id: str, current_user, db: Session):
    if not STRIPE_SECRET_KEY:
        raise HTTPException(status_code=500, detail="Stripe secret key is missing")

    if not session_id:
        raise HTTPException(status_code=400, detail="Session id is required")

    try:
        session = stripe.checkout.Session.retrieve(session_id)

        payment = (
            db.query(Payment)
            .filter(Payment.stripe_session_id == session_id)
            .first()
        )
        if not payment:
            raise HTTPException(status_code=404, detail="Payment record not found")

        order = db.query(Order).filter(Order.id == payment.order_id).first()
        if not order:
            raise HTTPException(status_code=404, detail="Order not found")

        user_role = (getattr(current_user, "role", "") or "").lower()
        current_user_id = getattr(current_user, "id", None)

        if order.user_id != current_user_id and user_role != "admin":
            raise HTTPException(status_code=403, detail="Not allowed")

        payment_status = (session.payment_status or "").lower()

        if payment_status == "paid":
            payment.stripe_payment_intent_id = session.payment_intent
            payment.status = "SUCCESS"

            payment_method_types = session.get("payment_method_types") or []
            if payment_method_types:
                payment.payment_method = ",".join(payment_method_types)

            order.payment_status = "Paid"
            order.status = "Confirmed"

            db.commit()

            return {
                "success": True,
                "message": "Payment verified successfully",
                "order_id": order.id,
                "payment_status": order.payment_status,
                "order_status": order.status,
            }

        payment.status = "FAILED"
        order.payment_status = "Failed"
        db.commit()

        return {
            "success": False,
            "message": "Payment not completed",
            "order_id": order.id,
            "payment_status": order.payment_status,
            "order_status": order.status,
        }

    except HTTPException:
        raise

    except stripe.error.StripeError as e:
        db.rollback()
        message = getattr(e, "user_message", None) or str(e)
        raise HTTPException(status_code=400, detail=message)

    except Exception as e:
        db.rollback()
        traceback.print_exc()
        raise HTTPException(
            status_code=500,
            detail=f"Verify session failed: {str(e)}",
        )


def map_payment_intent_status(stripe_status: str) -> str:
    status = (stripe_status or "").lower()

    if status == "succeeded":
        return "SUCCESS"
    if status == "processing":
        return "PROCESSING"
    if status in [
        "requires_payment_method",
        "requires_confirmation",
        "requires_action",
        "requires_capture",
    ]:
        return "PENDING"
    if status == "canceled":
        return "CANCELLED"

    return "UNKNOWN"


def get_payment_intent_status_service(stripe_payment_intent_id: str, db: Session):
    try:
        intent = stripe.PaymentIntent.retrieve(stripe_payment_intent_id)
    except stripe.error.InvalidRequestError:
        raise HTTPException(status_code=404, detail="Invalid stripe_payment_intent_id")
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

    stripe_status = intent.get("status")
    mapped_status = map_payment_intent_status(stripe_status)

    payment = (
        db.query(Payment)
        .filter(Payment.stripe_payment_intent_id == stripe_payment_intent_id)
        .first()
    )

    if payment:
        payment.status = mapped_status
        db.commit()

    return {
        "stripe_payment_intent_id": intent.get("id"),
        "order_id": payment.order_id if payment else None,
        "stripe_status": stripe_status,
        "payment_status": mapped_status,
        "is_paid": stripe_status == "succeeded",
        "message": "Payment completed" if stripe_status == "succeeded" else "Payment not completed",
    }


# def download_invoice_by_order_id_service(order_id: int, current_user, db: Session):
#     order = db.query(Order).filter(Order.id == order_id).first()
#     if not order:
#         raise HTTPException(status_code=404, detail="Order not found")
#
#     user_role = (getattr(current_user, "role", "") or "").lower()
#     current_user_id = getattr(current_user, "id", None)
#
#     if order.user_id != current_user_id and user_role != "admin":
#         raise HTTPException(status_code=403, detail="Not allowed")
#
#     payment = (
#         db.query(Payment)
#         .filter(Payment.order_id == order.id)
#         .order_by(Payment.id.desc())
#         .first()
#     )
#
#     if not payment:
#         raise HTTPException(status_code=404, detail="Payment record not found")
#
#     invoice_text = f"""
# INVOICE
# ----------------------------------------
# Invoice Date : {datetime.now().strftime("%Y-%m-%d %H:%M:%S")}
# Order ID     : {order.id}
# User Name    : {getattr(order, "user_name", "")}
# User Email   : {getattr(order, "user_email", "")}
# User Phone   : {getattr(order, "user_phone", "")}
# Address      : {getattr(order, "delivery_address", "")}
#
# Payment Status      : {getattr(order, "payment_status", "")}
# Order Status        : {getattr(order, "status", "")}
# Stripe Session ID   : {getattr(payment, "stripe_session_id", "")}
# Payment Intent ID   : {getattr(payment, "stripe_payment_intent_id", "")}
# Payment Method      : {getattr(payment, "payment_method", "")}
# Currency            : {getattr(payment, "currency", "")}
# Amount              : {getattr(payment, "amount", "")}
# ----------------------------------------
# """.strip()
#
#     return Response(
#         content=invoice_text,
#         media_type="text/plain",
#         headers={
#             "Content-Disposition": f'attachment; filename="invoice_order_{order.id}.txt"'
#         },
#     )
def download_invoice_by_order_id_service(order_id: int, current_user, db: Session):
    order = db.query(Order).filter(Order.id == order_id).first()
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")

    user_role = (getattr(current_user, "role", "") or "").lower()
    current_user_id = getattr(current_user, "id", None)

    if order.user_id != current_user_id and user_role != "admin":
        raise HTTPException(status_code=403, detail="Not allowed")

    payment = (
        db.query(Payment)
        .filter(Payment.order_id == order.id)
        .order_by(Payment.id.desc())
        .first()
    )

    if not payment:
        raise HTTPException(status_code=404, detail="Payment record not found")

    buffer = BytesIO()
    pdf = canvas.Canvas(buffer, pagesize=A4)
    width, height = A4

    y = height - 50

    pdf.setFont("Helvetica-Bold", 16)
    pdf.drawString(50, y, "INVOICE")

    y -= 30
    pdf.setFont("Helvetica", 11)

    lines = [
        f"Invoice Date: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
        f"Order ID: {order.id}",
        f"User Name: {getattr(order, 'user_name', '')}",
        f"User Email: {getattr(order, 'user_email', '')}",
        f"User Phone: {getattr(order, 'user_phone', '')}",
        f"Delivery Address: {getattr(order, 'delivery_address', '')}",
        "",
        f"Payment Status: {getattr(order, 'payment_status', '')}",
        f"Order Status: {getattr(order, 'status', '')}",
        f"Stripe Session ID: {getattr(payment, 'stripe_session_id', '')}",
        f"Payment Intent ID: {getattr(payment, 'stripe_payment_intent_id', '')}",
        f"Payment Method: {getattr(payment, 'payment_method', '')}",
        f"Currency: {getattr(payment, 'currency', '')}",
        f"Amount: {getattr(payment, 'amount', '')}",
    ]

    for line in lines:
        pdf.drawString(50, y, line)
        y -= 20

        if y < 50:
            pdf.showPage()
            pdf.setFont("Helvetica", 11)
            y = height - 50

    pdf.save()
    buffer.seek(0)

    return Response(
        content=buffer.getvalue(),
        media_type="application/pdf",
        headers={
            "Content-Disposition": f'attachment; filename="invoice-order-{order.id}.pdf"'
        },
    )
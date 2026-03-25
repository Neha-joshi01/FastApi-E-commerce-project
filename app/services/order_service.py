from decimal import Decimal
from fastapi import HTTPException
from sqlalchemy.orm import Session, joinedload

from app.models.order import Order
from app.models.order_item import OrderItem
from app.models.sku import Sku

ALLOWED_ORDER_STATUSES = {"Pending", "Confirmed", "Shipped", "Delivered", "Cancelled"}
ALLOWED_PAYMENT_STATUSES = {"Pending", "Paid", "Failed"}


def create_order_service(db: Session, payload, current_user):
    if not payload.items:
        raise HTTPException(status_code=400, detail="Order items are required")

    order = Order(
        user_id=current_user.id,
        user_name=payload.name.strip(),
        user_email=payload.email.strip(),
        user_phone=payload.phone.strip(),
        delivery_address=payload.address.strip(),
        status="Pending",
        payment_status="Pending",
        total_amount=Decimal("0.00"),
    )
    db.add(order)
    db.flush()

    total_amount = Decimal("0.00")

    for item in payload.items:
        sku = db.query(Sku).filter(Sku.id == item.sku_id).first()

        if not sku:
            raise HTTPException(
                status_code=404,
                detail=f"SKU not found: {item.sku_id}",
            )

        quantity = int(item.quantity)

        if quantity <= 0:
            raise HTTPException(
                status_code=400,
                detail="Quantity must be greater than 0",
            )

        if (sku.stock_qty or 0) < quantity:
            raise HTTPException(
                status_code=400,
                detail=f"Insufficient stock for SKU {sku.id}. Available: {sku.stock_qty}",
            )

        price = Decimal(str(sku.price))
        subtotal = price * quantity

        order_item = OrderItem(
            order_id=order.id,
            sku_id=sku.id,
            quantity=quantity,
            price=price,
            subtotal=subtotal,
        )
        db.add(order_item)

        sku.stock_qty = (sku.stock_qty or 0) - quantity
        total_amount += subtotal

    order.total_amount = total_amount

    db.commit()

    saved_order = (
        db.query(Order)
        .options(joinedload(Order.items))
        .filter(Order.id == order.id)
        .first()
    )

    return saved_order
def get_my_orders_service(db, current_user):
    orders = (
        db.query(Order)
        .filter(Order.user_id == current_user.id)
        .order_by(Order.id.desc())
        .all()
    )

    result = []

    for order in orders:
        items = []
        for item in order.items:
            product_name = None

            try:
                if item.sku and item.sku.variant and item.sku.variant.product:
                    product_name = item.sku.variant.product.title
            except Exception:
                product_name = None

            items.append({
                "id": item.id,
                "sku_id": item.sku_id,
                "quantity": item.quantity,
                "price": float(item.price),
                "subtotal": float(item.subtotal),
                "product_name": product_name,
            })

        result.append({
            "id": order.id,
            "user_id": order.user_id,
            "user_name": order.user_name,
            "user_email": order.user_email,
            "user_phone": order.user_phone,
            "delivery_address": order.delivery_address,
            "status": order.status,
            "payment_status": order.payment_status,
            "total_amount": float(order.total_amount),
            "items": items,
        })

    return result


def get_order_details_service(db: Session, order_id: int, current_user):
    order = (
        db.query(Order)
        .options(joinedload(Order.items))
        .filter(Order.id == order_id)
        .first()
    )

    if not order:
        raise HTTPException(status_code=404, detail="Order not found")

    is_admin = (getattr(current_user, "role", "") or "").lower() == "admin"

    if order.user_id != current_user.id and not is_admin:
        raise HTTPException(status_code=403, detail="Not allowed")

    return order


def update_order_status_service(db: Session, order_id: int, payload, current_user):
    if (getattr(current_user, "role", "") or "").lower() != "admin":
        raise HTTPException(status_code=403, detail="Admin only")

    if payload.status not in ALLOWED_ORDER_STATUSES:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid status. Allowed: {', '.join(sorted(ALLOWED_ORDER_STATUSES))}",
        )

    order = (
        db.query(Order)
        .options(joinedload(Order.items))
        .filter(Order.id == order_id)
        .first()
    )

    if not order:
        raise HTTPException(status_code=404, detail="Order not found")

    order.status = payload.status

    db.commit()
    db.refresh(order)

    return order


def update_payment_status_service(db: Session, order_id: int, payload, current_user):
    if (getattr(current_user, "role", "") or "").lower() != "admin":
        raise HTTPException(status_code=403, detail="Admin only")

    if payload.payment_status not in ALLOWED_PAYMENT_STATUSES:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid payment status. Allowed: {', '.join(sorted(ALLOWED_PAYMENT_STATUSES))}",
        )

    order = (
        db.query(Order)
        .options(joinedload(Order.items))
        .filter(Order.id == order_id)
        .first()
    )

    if not order:
        raise HTTPException(status_code=404, detail="Order not found")

    order.payment_status = payload.payment_status

    db.commit()
    db.refresh(order)

    return order
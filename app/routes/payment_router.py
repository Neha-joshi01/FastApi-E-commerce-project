from fastapi import APIRouter, Depends, Request
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import get_current_user
from app.config import STRIPE_WEBHOOK_SECRET
from app.schemas import (
    CreateCheckoutSessionRequest,
    CreateCheckoutSessionResponse,
    VerifyCheckoutSessionRequest,
    VerifyCheckoutSessionResponse,
)
from app.services.payment_service import (
    create_checkout_session_service,
    handle_stripe_webhook_service,
    verify_checkout_session_service,
    download_invoice_by_order_id_service,
)

router = APIRouter(prefix="/payments", tags=["Payments"])


@router.post("/create-checkout-session", response_model=CreateCheckoutSessionResponse)
def create_checkout_session(
    payload: CreateCheckoutSessionRequest,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    result = create_checkout_session_service(
        order_id=payload.order_id,
        current_user=current_user,
        db=db,
    )
    return CreateCheckoutSessionResponse(**result)


@router.post("/verify-session", response_model=VerifyCheckoutSessionResponse)
def verify_checkout_session(
    payload: VerifyCheckoutSessionRequest,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    result = verify_checkout_session_service(
        session_id=payload.session_id,
        current_user=current_user,
        db=db,
    )
    return VerifyCheckoutSessionResponse(**result)


@router.post("/webhook")
async def stripe_webhook(request: Request, db: Session = Depends(get_db)):
    payload = await request.body()
    sig_header = request.headers.get("Stripe-Signature")

    result = handle_stripe_webhook_service(
        payload=payload,
        sig_header=sig_header,
        webhook_secret=STRIPE_WEBHOOK_SECRET,
        db=db,
    )
    return JSONResponse(content=result)


@router.get("/order/{order_id}/invoice")
def download_invoice_by_order_id(
    order_id: int,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    return download_invoice_by_order_id_service(
        order_id=order_id,
        current_user=current_user,
        db=db,
    )
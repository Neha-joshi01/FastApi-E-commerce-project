from fastapi import APIRouter, Depends, status, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import get_current_user
from app.models.order import Order
from app.schemas import (
    OrderCreate,
    OrderOut,
    OrderStatusUpdate,
    PaymentStatusUpdate,
)
from app.services.order_service import (
    create_order_service,
    get_my_orders_service,
    get_order_details_service,
    update_order_status_service,
    update_payment_status_service,
)

router = APIRouter(prefix="/orders", tags=["Orders"])


@router.post("", response_model=OrderOut, status_code=status.HTTP_201_CREATED)
def create_order(
    payload: OrderCreate,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    return create_order_service(db, payload, current_user)


@router.get("", response_model=list[OrderOut])
def get_all_orders(
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    user_role = (getattr(current_user, "role", "") or "").lower()
    if user_role != "admin":
        raise HTTPException(status_code=403, detail="Not allowed")

    rows = db.query(Order).order_by(Order.id.desc()).all()
    return rows


@router.get("/my-orders", response_model=list[OrderOut])
def get_my_orders(
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    return get_my_orders_service(db, current_user)


@router.get("/{order_id}", response_model=OrderOut)
def get_order_details(
    order_id: int,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    return get_order_details_service(db, order_id, current_user)


@router.patch("/{order_id}/status", response_model=OrderOut)
def update_order_status(
    order_id: int,
    payload: OrderStatusUpdate,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    return update_order_status_service(db, order_id, payload, current_user)


@router.patch("/{order_id}/payment-status", response_model=OrderOut)
def update_payment_status(
    order_id: int,
    payload: PaymentStatusUpdate,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    return update_payment_status_service(db, order_id, payload, current_user)

from fastapi import HTTPException

@router.patch("/{order_id}/cancel", response_model=OrderOut)
def cancel_order(
    order_id: int,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    order = db.query(Order).filter(Order.id == order_id).first()

    if not order:
        raise HTTPException(status_code=404, detail="Order not found")

    # Only owner or admin can cancel
    user_role = (getattr(current_user, "role", "") or "").lower()
    if order.user_id != current_user.id and user_role != "admin":
        raise HTTPException(status_code=403, detail="Not allowed")

    # Only pending orders can be cancelled
    if (order.payment_status or "").lower() == "paid":
        raise HTTPException(status_code=400, detail="Cannot cancel paid order")

    order.status = "Cancelled"
    order.payment_status = "Cancelled"

    db.commit()
    db.refresh(order)

    return order
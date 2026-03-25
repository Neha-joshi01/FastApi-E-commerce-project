from __future__ import annotations
from fastapi import HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import or_

from app.models.seller import Seller
from app.schemas import SellerCreate, SellerUpdate


def _is_admin_or_employee(user) -> bool:
    return (getattr(user, "role", "") or "").lower() in ("admin", "employee")


def _is_admin(user) -> bool:
    return (getattr(user, "role", "") or "").lower() == "admin"


def create_seller_service(payload: SellerCreate, db: Session, current_user) -> Seller:
    if not _is_admin_or_employee(current_user):
        raise HTTPException(status_code=403, detail="Not allowed")

    name = payload.name.strip()
    email = (payload.email.strip().lower() if payload.email else None)
    phone = (payload.phone.strip() if payload.phone else None)

    if email:
        exists = db.query(Seller).filter(Seller.email == email).first()
        if exists:
            raise HTTPException(status_code=409, detail="Seller email already exists")

    row = Seller(name=name, email=email, phone=phone)
    db.add(row)
    db.commit()
    db.refresh(row)
    return row


def list_sellers_service(
    db: Session,
    page: int = 1,
    limit: int = 10,
    q: str | None = None,
):
    query = db.query(Seller)

    if q and q.strip():
        like = f"%{q.strip()}%"
        query = query.filter(
            or_(
                Seller.name.ilike(like),
                Seller.email.ilike(like),
                Seller.phone.ilike(like),
            )
        )

    total = query.count()

    items = (
        query.order_by(Seller.id.desc())
        .offset((page - 1) * limit)
        .limit(limit)
        .all()
    )
    return items, total


def get_seller_service(db: Session, seller_id: int) -> Seller:
    row = db.query(Seller).filter(Seller.id == seller_id).first()
    if not row:
        raise HTTPException(status_code=404, detail="Seller not found")
    return row


def update_seller_service(
    db: Session,
    seller_id: int,
    payload: SellerUpdate,
    current_user,
) -> Seller:
    if not _is_admin_or_employee(current_user):
        raise HTTPException(status_code=403, detail="Not allowed")

    row = db.query(Seller).filter(Seller.id == seller_id).first()
    if not row:
        raise HTTPException(status_code=404, detail="Seller not found")

    if payload.name is not None:
        row.name = payload.name.strip()

    if payload.phone is not None:
        row.phone = payload.phone.strip() or None

    if payload.email is not None:
        new_email = payload.email.strip().lower() if payload.email else None
        if new_email != row.email:
            if new_email:
                exists = db.query(Seller).filter(Seller.email == new_email).first()
                if exists:
                    raise HTTPException(status_code=409, detail="Seller email already exists")
            row.email = new_email

    db.commit()
    db.refresh(row)
    return row


def delete_seller_service(db: Session, seller_id: int, current_user):
    if not _is_admin(current_user):
        raise HTTPException(status_code=403, detail="Admin only")

    row = db.query(Seller).filter(Seller.id == seller_id).first()
    if not row:
        raise HTTPException(status_code=404, detail="Seller not found")

    db.delete(row)
    db.commit()
    return {"message": "Seller deleted", "id": seller_id}
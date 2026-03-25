from __future__ import annotations
from fastapi import HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import or_

from app.models.seller import Seller
from app.models.seller_location import SellerLocation
from app.schemas import SellerLocationCreate, SellerLocationUpdate


def _is_admin_or_employee(user) -> bool:
    return (getattr(user, "role", "") or "").lower() in ("admin", "employee")


def _is_admin(user) -> bool:
    return (getattr(user, "role", "") or "").lower() == "admin"


def _ensure_seller_exists(db: Session, seller_id: int) -> None:
    exists = db.query(Seller.id).filter(Seller.id == seller_id).first()
    if not exists:
        raise HTTPException(status_code=404, detail="Seller not found")


def create_seller_location_service(
    payload: SellerLocationCreate,
    db: Session,
    current_user,
) -> SellerLocation:
    if not _is_admin_or_employee(current_user):
        raise HTTPException(status_code=403, detail="Not allowed")

    _ensure_seller_exists(db, payload.seller_id)

    row = SellerLocation(
        seller_id=payload.seller_id,
        city=(payload.city or "").strip() or None,
        state=(payload.state or "").strip() or None,
        pincode=(payload.pincode or "").strip() or None,
        address=(payload.address or "").strip() or None,
    )

    db.add(row)
    db.commit()
    db.refresh(row)
    return row


def list_seller_locations_service(
    db: Session,
    page: int = 1,
    limit: int = 10,
    seller_id: int | None = None,
    q: str | None = None,
):
    query = db.query(SellerLocation)

    if seller_id is not None:
        query = query.filter(SellerLocation.seller_id == seller_id)

    if q and q.strip():
        like = f"%{q.strip()}%"
        query = query.filter(
            or_(
                SellerLocation.city.ilike(like),
                SellerLocation.state.ilike(like),
                SellerLocation.pincode.ilike(like),
                SellerLocation.address.ilike(like),
            )
        )

    total = query.count()

    items = (
        query.order_by(SellerLocation.id.desc())
        .offset((page - 1) * limit)
        .limit(limit)
        .all()
    )

    return items, total


def get_seller_location_service(db: Session, location_id: int) -> SellerLocation:
    row = db.query(SellerLocation).filter(SellerLocation.id == location_id).first()
    if not row:
        raise HTTPException(status_code=404, detail="Seller location not found")
    return row


def update_seller_location_service(
    db: Session,
    location_id: int,
    payload: SellerLocationUpdate,
    current_user,
) -> SellerLocation:
    if not _is_admin_or_employee(current_user):
        raise HTTPException(status_code=403, detail="Not allowed")

    row = db.query(SellerLocation).filter(SellerLocation.id == location_id).first()
    if not row:
        raise HTTPException(status_code=404, detail="Seller location not found")

    if payload.seller_id is not None:
        _ensure_seller_exists(db, payload.seller_id)
        row.seller_id = payload.seller_id

    if payload.city is not None:
        row.city = payload.city.strip() or None

    if payload.state is not None:
        row.state = payload.state.strip() or None

    if payload.pincode is not None:
        row.pincode = payload.pincode.strip() or None

    if payload.address is not None:
        row.address = payload.address.strip() or None

    db.commit()
    db.refresh(row)
    return row


def delete_seller_location_service(db: Session, location_id: int, current_user):
    if not _is_admin(current_user):
        raise HTTPException(status_code=403, detail="Admin only")

    row = db.query(SellerLocation).filter(SellerLocation.id == location_id).first()
    if not row:
        raise HTTPException(status_code=404, detail="Seller location not found")

    db.delete(row)
    db.commit()
    return {"message": "Seller location deleted", "id": location_id}
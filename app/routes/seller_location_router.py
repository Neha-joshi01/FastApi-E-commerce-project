from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import get_current_user
from app.schemas import (
    SellerLocationCreate,
    SellerLocationUpdate,
    SellerLocationOut,
    SellerLocationListOut,
)
from app.services.seller_location_service import (
    create_seller_location_service,
    list_seller_locations_service,
    get_seller_location_service,
    update_seller_location_service,
    delete_seller_location_service,
)

router = APIRouter(prefix="/seller-locations", tags=["Seller Locations"])


@router.post("", response_model=SellerLocationOut, status_code=status.HTTP_201_CREATED)
def create_seller_location(
    payload: SellerLocationCreate,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    return create_seller_location_service(payload, db, current_user)


@router.get("", response_model=SellerLocationListOut)
def list_seller_locations(
    page: int = Query(1, ge=1),
    limit: int = Query(10, ge=1, le=100),
    seller_id: int | None = Query(None, description="Filter by seller_id"),
    q: str | None = Query(None, description="Search city/state/pincode/address"),
    db: Session = Depends(get_db),
):
    items, total = list_seller_locations_service(
        db=db,
        page=page,
        limit=limit,
        seller_id=seller_id,
        q=q,
    )
    return {"items": items, "total": total, "page": page, "limit": limit}


@router.get("/{location_id}", response_model=SellerLocationOut)
def get_seller_location(location_id: int, db: Session = Depends(get_db)):
    return get_seller_location_service(db, location_id)


@router.put("/{location_id}", response_model=SellerLocationOut)
def update_seller_location(
    location_id: int,
    payload: SellerLocationUpdate,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    return update_seller_location_service(db, location_id, payload, current_user)


@router.delete("/{location_id}")
def delete_seller_location(
    location_id: int,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    return delete_seller_location_service(db, location_id, current_user)
from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import get_current_user
from app.schemas import SellerCreate, SellerUpdate, SellerOut, SellerListOut

from app.services.seller_service import (
    create_seller_service,
    list_sellers_service,
    get_seller_service,
    update_seller_service,
    delete_seller_service,
)

router = APIRouter(prefix="/sellers", tags=["Sellers"])

@router.post("", response_model=SellerOut, status_code=status.HTTP_201_CREATED)
def create_seller(
    payload: SellerCreate,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    return create_seller_service(payload, db, current_user)


@router.get("", response_model=SellerListOut)
def list_sellers(
    page: int = Query(1, ge=1),
    limit: int = Query(10, ge=1, le=100),
    q: str | None = Query(None, description="Search name/email/phone"),
    db: Session = Depends(get_db),
):
    items, total = list_sellers_service(db=db, page=page, limit=limit, q=q)
    return {"items": items, "total": total, "page": page, "limit": limit}
@router.get("/{seller_id}", response_model=SellerOut)
def get_seller(
    seller_id: int,
    db: Session = Depends(get_db),
):
    return get_seller_service(db, seller_id)

@router.put("/{seller_id}", response_model=SellerOut)
def update_seller(
    seller_id: int,
    payload: SellerUpdate,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    return update_seller_service(db, seller_id, payload, current_user)

@router.delete("/{seller_id}")
def delete_seller(
    seller_id: int,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    return delete_seller_service(db, seller_id, current_user)
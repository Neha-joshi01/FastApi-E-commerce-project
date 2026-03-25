from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import get_current_user
from app.schemas import ProductCreate, ProductUpdate, ProductOut, ProductListOut

from app.services.product_service import (
    build_product_out_schema,
    create_product_service,
    list_products_service,
    get_product_service,
    update_product_service,
    delete_product_service,
    approve_product_service,
    get_product_seller_details,
)

router = APIRouter(prefix="/products", tags=["Products"])


@router.post("", response_model=ProductOut, status_code=status.HTTP_201_CREATED)
def create_product(
    payload: ProductCreate,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    p, minp, minmrp, stock = create_product_service(payload, db, current_user)

    class Agg:
        pass

    a = Agg()
    a.min_price = minp
    a.min_mrp = minmrp
    a.total_stock = stock

    seller_details = get_product_seller_details(db, p)
    return build_product_out_schema(ProductOut, p, a, seller_details)


@router.get("", response_model=ProductListOut)
def list_products(
    page: int = Query(1, ge=1),
    limit: int = Query(10, ge=1, le=100),
    q: str | None = Query(None),
    category_id: int | None = Query(None),
    subcategory_id: int | None = Query(None),
    seller_id: int | None = Query(None),
    is_published: bool | None = Query(None),
    in_stock: bool | None = Query(None),
    min_price: float | None = Query(None),
    max_price: float | None = Query(None),
    sort_by: str = Query("id"),
    sort_dir: str = Query("desc"),
    db: Session = Depends(get_db),
):
    rows, total = list_products_service(
        db=db,
        page=page,
        limit=limit,
        q=q,
        category_id=category_id,
        subcategory_id=subcategory_id,
        seller_id=seller_id,
        is_published=is_published,
        in_stock=in_stock,
        min_price=min_price,
        max_price=max_price,
        sort_by=sort_by,
        sort_dir=sort_dir,
    )

    items = []
    for p, minp, minmrp, stock in rows:
        class Agg:
            pass

        a = Agg()
        a.min_price = minp
        a.min_mrp = minmrp
        a.total_stock = stock

        seller_details = get_product_seller_details(db, p)
        items.append(build_product_out_schema(ProductOut, p, a, seller_details))

    return {
        "items": items,
        "total": total,
        "page": page,
        "limit": limit,
    }


@router.get("/{product_id}", response_model=ProductOut)
def get_product(
    product_id: int,
    db: Session = Depends(get_db),
):
    p, minp, minmrp, stock = get_product_service(db, product_id)

    class Agg:
        pass

    a = Agg()
    a.min_price = minp
    a.min_mrp = minmrp
    a.total_stock = stock

    seller_details = get_product_seller_details(db, p)
    return build_product_out_schema(ProductOut, p, a, seller_details)

@router.put("/{product_id}", response_model=ProductOut)
def update_product(
    product_id: int,
    payload: ProductUpdate,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    p, minp, minmrp, stock = update_product_service(db, product_id, payload, current_user)

    class Agg:
        pass

    a = Agg()
    a.min_price = minp
    a.min_mrp = minmrp
    a.total_stock = stock

    seller_details = get_product_seller_details(db, p)
    return build_product_out_schema(ProductOut, p, a, seller_details)


@router.post("/{product_id}/approve", response_model=ProductOut)
def approve_product(
    product_id: int,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    p, minp, minmrp, stock = approve_product_service(db, product_id, current_user)

    class Agg:
        pass

    a = Agg()
    a.min_price = minp
    a.min_mrp = minmrp
    a.total_stock = stock

    seller_details = get_product_seller_details(db, p)
    return build_product_out_schema(ProductOut, p, a, seller_details)

@router.delete("/{product_id}")
def delete_product(
    product_id: int,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    return delete_product_service(db, product_id, current_user)
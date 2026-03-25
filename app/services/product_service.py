from sqlalchemy.orm import Session, joinedload
from sqlalchemy import or_, func
from fastapi import HTTPException

from app.models.product import Product
from app.models.product_image import ProductImage
from app.models.product_variant import ProductVariant
from app.models.sku import Sku
from app.models.product_stats import ProductStats
from app.models.seller import Seller
from app.models.seller_location import SellerLocation
from app.models.order_item import OrderItem

import re
import base64


def is_admin(user) -> bool:
    return (getattr(user, "role", "") or "").lower() == "admin"


def is_base64_image(value: str) -> bool:
    if not value or not isinstance(value, str):
        return False

    pattern = r"^data:image\/(png|jpeg|jpg|webp);base64,"
    if not re.match(pattern, value):
        return False

    try:
        base64_part = value.split(",", 1)[1]
        base64.b64decode(base64_part, validate=True)
        return True
    except Exception:
        return False


# def build_product_out_schema(ProductOut, p: Product, agg_row=None, seller_details=None):
#     out = ProductOut.model_validate(p)
#
#     if agg_row is not None:
#         out.min_price = float(agg_row.min_price) if agg_row.min_price is not None else None
#         out.min_mrp = float(agg_row.min_mrp) if agg_row.min_mrp is not None else None
#         out.total_stock = int(agg_row.total_stock or 0)
#
#         if agg_row.min_mrp is not None and agg_row.min_price is not None:
#             out.min_discount_amount = float(agg_row.min_mrp - agg_row.min_price)
#         else:
#             out.min_discount_amount = None
#
#     out.seller_details = seller_details
#     return out
def build_product_out_schema(ProductOut, p: Product, agg_row=None, seller_details=None):
    out = ProductOut.model_validate(p)

    if agg_row is not None:
        out.min_price = float(agg_row.min_price) if agg_row.min_price is not None else None
        out.min_mrp = float(agg_row.min_mrp) if agg_row.min_mrp is not None else None
        out.total_stock = int(agg_row.total_stock or 0)

        if agg_row.min_mrp is not None and agg_row.min_price is not None:
            out.min_discount_amount = float(agg_row.min_mrp - agg_row.min_price)
        else:
            out.min_discount_amount = None

        out.is_published = out.total_stock > 0

    out.seller_details = seller_details
    return out

def get_product_seller_details(db: Session, product: Product):
    seller = None
    location = None

    if getattr(product, "seller_id", None):
        seller = db.query(Seller).filter(Seller.id == product.seller_id).first()

    if seller:
        location = (
            db.query(SellerLocation)
            .filter(SellerLocation.seller_id == seller.id)
            .first()
        )

    if not seller:
        return None

    return {
        "seller_id": seller.id,
        "name": seller.name,
        "email": seller.email,
        "phone": seller.phone,
        "city": location.city if location else None,
        "state": location.state if location else None,
        "pincode": location.pincode if location else None,
        "address": location.address if location else None,
    }


def create_product_service(payload, db: Session, current_user):
    if (current_user.role or "").lower() not in ("admin", "employee"):
        raise HTTPException(status_code=403, detail="Not allowed")

    slug = payload.slug.strip()
    if db.query(Product).filter(Product.slug == slug).first():
        raise HTTPException(status_code=409, detail="Product slug already exists")

    p = Product(
        category_id=payload.category_id,
        subcategory_id=payload.subcategory_id,
        seller_id=payload.seller_id,
        title=payload.title.strip(),
        slug=slug,
        brand=(payload.brand or "").strip() or None,
        description=payload.description,
        is_published=False,
    )

    db.add(p)
    db.flush()

    for img in payload.images or []:
        image_value = (img.url or "").strip()

        if not image_value:
            raise HTTPException(status_code=400, detail="Image data is required")

        if not is_base64_image(image_value):
            raise HTTPException(status_code=400, detail="Invalid base64 image format")

        db.add(
            ProductImage(
                product_id=p.id,
                url=image_value,
                is_primary=bool(img.is_primary),
                sort_order=int(img.sort_order or 0),
            )
        )

    for v in payload.variants or []:
        pv = ProductVariant(
            product_id=p.id,
            variant_name=(v.variant_name or "").strip() or None,
            color=(v.color or "").strip() or None,
            size=(v.size or "").strip() or None,
        )
        db.add(pv)
        db.flush()

        for s in v.skus or []:
            sku_code = s.sku_code.strip()

            if db.query(Sku).filter(Sku.sku_code == sku_code).first():
                raise HTTPException(status_code=409, detail=f"SKU code already exists: {sku_code}")

            db.add(
                Sku(
                    variant_id=pv.id,
                    seller_id=s.seller_id,
                    seller_location_id=s.seller_location_id,
                    sku_code=sku_code,
                    mrp=s.mrp,
                    price=s.price,
                    stock_qty=int(s.stock_qty or 0),
                )
            )

    db.add(ProductStats(product_id=p.id, avg_rating=0.0, review_count=0, view_count=0))
    db.commit()

    return get_product_service(db, p.id)


def list_products_service(
    db: Session,
    page: int,
    limit: int,
    q: str | None,
    category_id: int | None,
    subcategory_id: int | None,
    seller_id: int | None,
    is_published: bool | None,
    in_stock: bool | None,
    min_price: float | None,
    max_price: float | None,
    sort_by: str,
    sort_dir: str,
):
    agg = (
        db.query(
            ProductVariant.product_id.label("pid"),
            func.min(Sku.price).label("min_price"),
            func.min(Sku.mrp).label("min_mrp"),
            func.sum(Sku.stock_qty).label("total_stock"),
        )
        .join(Sku, Sku.variant_id == ProductVariant.id)
        .group_by(ProductVariant.product_id)
        .subquery()
    )

    base = (
        db.query(Product, agg.c.min_price, agg.c.min_mrp, agg.c.total_stock)
        .outerjoin(agg, agg.c.pid == Product.id)
    )

    if q and q.strip():
        like = f"%{q.strip()}%"
        base = base.filter(
            or_(
                Product.title.ilike(like),
                Product.slug.ilike(like),
                Product.brand.ilike(like),
            )
        )

    if category_id is not None:
        base = base.filter(Product.category_id == category_id)

    if subcategory_id is not None:
        base = base.filter(Product.subcategory_id == subcategory_id)

    if seller_id is not None:
        base = base.filter(Product.seller_id == seller_id)

    if is_published is not None:
        base = base.filter(Product.is_published == is_published)

    if in_stock is not None:
        if in_stock:
            base = base.filter(func.coalesce(agg.c.total_stock, 0) > 0)
        else:
            base = base.filter(func.coalesce(agg.c.total_stock, 0) <= 0)

    if min_price is not None:
        base = base.filter(func.coalesce(agg.c.min_price, 0) >= min_price)

    if max_price is not None:
        base = base.filter(func.coalesce(agg.c.min_price, 0) <= max_price)

    total = base.count()

    sb = (sort_by or "id").lower()
    sd = (sort_dir or "desc").lower()

    if sb == "title":
        col = Product.title
    elif sb == "published":
        col = Product.is_published
    elif sb == "price":
        col = func.coalesce(agg.c.min_price, 0)
    elif sb == "stock":
        col = func.coalesce(agg.c.total_stock, 0)
    else:
        col = Product.id

    base = base.order_by(col.asc() if sd == "asc" else col.desc())
    rows = base.offset((page - 1) * limit).limit(limit).all()

    return rows, total


def get_product_service(db: Session, product_id: int):
    agg = (
        db.query(
            ProductVariant.product_id.label("pid"),
            func.min(Sku.price).label("min_price"),
            func.min(Sku.mrp).label("min_mrp"),
            func.sum(Sku.stock_qty).label("total_stock"),
        )
        .join(Sku, Sku.variant_id == ProductVariant.id)
        .group_by(ProductVariant.product_id)
        .subquery()
    )

    row = (
        db.query(Product, agg.c.min_price, agg.c.min_mrp, agg.c.total_stock)
        .options(
            joinedload(Product.images),
            joinedload(Product.stats),
            joinedload(Product.variants).joinedload(ProductVariant.skus),
        )
        .outerjoin(agg, agg.c.pid == Product.id)
        .filter(Product.id == product_id)
        .first()
    )

    if not row:
        raise HTTPException(status_code=404, detail="Product not found")

    return row


def update_product_service(db: Session, product_id: int, payload, current_user):
    p = (
        db.query(Product)
        .options(joinedload(Product.variants).joinedload(ProductVariant.skus))
        .filter(Product.id == product_id)
        .first()
    )
    if not p:
        raise HTTPException(status_code=404, detail="Product not found")

    if (current_user.role or "").lower() not in ("admin", "employee"):
        raise HTTPException(status_code=403, detail="Not allowed")

    if payload.slug is not None:
        new_slug = payload.slug.strip()
        if new_slug != p.slug:
            exists = (
                db.query(Product)
                .filter(Product.slug == new_slug, Product.id != product_id)
                .first()
            )
            if exists:
                raise HTTPException(status_code=409, detail="Product slug already exists")
            p.slug = new_slug

    if payload.title is not None:
        p.title = payload.title.strip()

    if payload.brand is not None:
        p.brand = (payload.brand or "").strip() or None

    if payload.description is not None:
        p.description = payload.description

    if payload.category_id is not None:
        p.category_id = payload.category_id

    if payload.subcategory_id is not None:
        p.subcategory_id = payload.subcategory_id

    if payload.seller_id is not None:
        p.seller_id = payload.seller_id

    if payload.is_published is not None:
        if not is_admin(current_user):
            raise HTTPException(status_code=403, detail="Admin only can publish/unpublish")
        p.is_published = payload.is_published

    if payload.images is not None:
        db.query(ProductImage).filter(ProductImage.product_id == product_id).delete()

        for img in payload.images:
            image_value = (img.url or "").strip()

            if not image_value:
                raise HTTPException(status_code=400, detail="Image data is required")

            if not is_base64_image(image_value):
                raise HTTPException(status_code=400, detail="Invalid base64 image format")

            db.add(
                ProductImage(
                    product_id=product_id,
                    url=image_value,
                    is_primary=bool(img.is_primary),
                    sort_order=int(img.sort_order or 0),
                )
            )

    if payload.variants is not None and len(payload.variants) > 0:
        incoming_variant = payload.variants[0]
        incoming_skus = incoming_variant.skus or []

        existing_variants = p.variants or []

        if existing_variants:
            first_variant = existing_variants[0]

            first_variant.variant_name = (incoming_variant.variant_name or "").strip() or first_variant.variant_name
            first_variant.color = (incoming_variant.color or "").strip() or None
            first_variant.size = (incoming_variant.size or "").strip() or None

            existing_skus = first_variant.skus or []

            if incoming_skus:
                incoming_sku = incoming_skus[0]

                if existing_skus:
                    old_sku = existing_skus[0]

                    if incoming_sku.seller_id is not None:
                        old_sku.seller_id = incoming_sku.seller_id

                    if incoming_sku.seller_location_id is not None:
                        old_sku.seller_location_id = incoming_sku.seller_location_id

                    if incoming_sku.mrp is not None:
                        old_sku.mrp = incoming_sku.mrp

                    if incoming_sku.price is not None:
                        old_sku.price = incoming_sku.price

                    if incoming_sku.stock_qty is not None:
                        old_sku.stock_qty = int(incoming_sku.stock_qty or 0)

                    # keep old_sku.sku_code unchanged on edit
                else:
                    sku_code = (incoming_sku.sku_code or "").strip()
                    if not sku_code:
                        raise HTTPException(status_code=400, detail="SKU code is required")

                    exists = db.query(Sku).filter(Sku.sku_code == sku_code).first()
                    if exists:
                        raise HTTPException(status_code=409, detail=f"SKU code already exists: {sku_code}")

                    db.add(
                        Sku(
                            variant_id=first_variant.id,
                            seller_id=incoming_sku.seller_id,
                            seller_location_id=incoming_sku.seller_location_id,
                            sku_code=sku_code,
                            mrp=incoming_sku.mrp,
                            price=incoming_sku.price,
                            stock_qty=int(incoming_sku.stock_qty or 0),
                        )
                    )
        else:
            for v in payload.variants:
                pv = ProductVariant(
                    product_id=product_id,
                    variant_name=(v.variant_name or "").strip() or None,
                    color=(v.color or "").strip() or None,
                    size=(v.size or "").strip() or None,
                )
                db.add(pv)
                db.flush()

                for s in v.skus or []:
                    sku_code = (s.sku_code or "").strip()
                    if not sku_code:
                        raise HTTPException(status_code=400, detail="SKU code is required")

                    exists = db.query(Sku).filter(Sku.sku_code == sku_code).first()
                    if exists:
                        raise HTTPException(status_code=409, detail=f"SKU code already exists: {sku_code}")

                    db.add(
                        Sku(
                            variant_id=pv.id,
                            seller_id=s.seller_id,
                            seller_location_id=s.seller_location_id,
                            sku_code=sku_code,
                            mrp=s.mrp,
                            price=s.price,
                            stock_qty=int(s.stock_qty or 0),
                        )
                    )

    db.commit()
    return get_product_service(db, product_id)


def delete_product_service(db: Session, product_id: int, current_user):
    if not is_admin(current_user):
        raise HTTPException(status_code=403, detail="Admin only")

    p = db.query(Product).filter(Product.id == product_id).first()
    if not p:
        raise HTTPException(status_code=404, detail="Product not found")

    existing_sku_ids = (
        db.query(Sku.id)
        .join(ProductVariant, ProductVariant.id == Sku.variant_id)
        .filter(ProductVariant.product_id == product_id)
        .all()
    )
    existing_sku_ids = [row[0] for row in existing_sku_ids]

    if existing_sku_ids:
        used_in_orders = (
            db.query(OrderItem)
            .filter(OrderItem.sku_id.in_(existing_sku_ids))
            .first()
        )
        if used_in_orders:
            raise HTTPException(
                status_code=400,
                detail="This product has order history and cannot be deleted."
            )

    db.delete(p)
    db.commit()
    return {"message": "Product deleted", "id": product_id}


def approve_product_service(db: Session, product_id: int, current_user):
    if not is_admin(current_user):
        raise HTTPException(status_code=403, detail="Admin only")

    p = db.query(Product).filter(Product.id == product_id).first()
    if not p:
        raise HTTPException(status_code=404, detail="Product not found")

    p.is_published = True
    db.commit()
    return get_product_service(db, product_id)
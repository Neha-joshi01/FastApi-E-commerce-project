from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session
from sqlalchemy import or_

from app.database import get_db
from app.models.subcategory import SubCategory
from app.models.category import Category
from app.schemas import SubCategoryCreate, SubCategoryUpdate, SubCategoryOut

router = APIRouter(prefix="/subcategories", tags=["SubCategories"])


@router.post("", response_model=SubCategoryOut, status_code=status.HTTP_201_CREATED)
def create_subcategory(payload: SubCategoryCreate, db: Session = Depends(get_db)):
    if not db.query(Category).filter(Category.id == payload.category_id).first():
        raise HTTPException(status_code=404, detail="Category not found")

    name = (payload.name or "").strip()
    slug = (payload.slug or "").strip() or None

    if not name:
        raise HTTPException(status_code=400, detail="Name is required")

    if slug:
        existing = db.query(SubCategory).filter(SubCategory.slug == slug).first()
        if existing:
            raise HTTPException(status_code=409, detail="SubCategory slug already exists")

    row = SubCategory(
        category_id=payload.category_id,
        name=name,
        slug=slug,
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return row


@router.get("")
def list_subcategories(
    page: int = Query(1, ge=1),
    limit: int = Query(10, ge=1, le=1000),
    category_id: int | None = Query(default=None),
    q: str | None = Query(default=None, description="Search name/slug"),
    db: Session = Depends(get_db),
):
    query = db.query(SubCategory)

    if category_id is not None:
        query = query.filter(SubCategory.category_id == category_id)

    if q and q.strip():
        like = f"%{q.strip()}%"
        query = query.filter(
            or_(
                SubCategory.name.ilike(like),
                SubCategory.slug.ilike(like),
            )
        )

    total = query.count()

    items = (
        query.order_by(SubCategory.id.desc())
        .offset((page - 1) * limit)
        .limit(limit)
        .all()
    )

    return {
        "items": items,
        "total": total,
        "page": page,
        "limit": limit,
    }


@router.get("/{subcategory_id}", response_model=SubCategoryOut)
def get_subcategory(subcategory_id: int, db: Session = Depends(get_db)):
    row = db.query(SubCategory).filter(SubCategory.id == subcategory_id).first()
    if not row:
        raise HTTPException(status_code=404, detail="SubCategory not found")
    return row


@router.put("/{subcategory_id}", response_model=SubCategoryOut)
def update_subcategory(
    subcategory_id: int,
    payload: SubCategoryUpdate,
    db: Session = Depends(get_db)
):
    row = db.query(SubCategory).filter(SubCategory.id == subcategory_id).first()
    if not row:
        raise HTTPException(status_code=404, detail="SubCategory not found")

    if payload.category_id is not None and payload.category_id != row.category_id:
        category = db.query(Category).filter(Category.id == payload.category_id).first()
        if not category:
            raise HTTPException(status_code=404, detail="Category not found")
        row.category_id = payload.category_id

    if payload.name is not None:
        name = payload.name.strip()
        if not name:
            raise HTTPException(status_code=400, detail="Name is required")
        row.name = name

    if payload.slug is not None:
        slug = payload.slug.strip()
        if slug == "":
            row.slug = None
        else:
            existing = (
                db.query(SubCategory)
                .filter(SubCategory.slug == slug, SubCategory.id != subcategory_id)
                .first()
            )
            if existing:
                raise HTTPException(status_code=409, detail="SubCategory slug already exists")
            row.slug = slug

    db.commit()
    db.refresh(row)
    return row
@router.delete("/{subcategory_id}")
def delete_subcategory(subcategory_id: int, db: Session = Depends(get_db)):
    row = db.query(SubCategory).filter(SubCategory.id == subcategory_id).first()
    if not row:
        raise HTTPException(status_code=404, detail="SubCategory not found")

    db.delete(row)
    db.commit()
    return {"message": "SubCategory deleted", "id": subcategory_id}
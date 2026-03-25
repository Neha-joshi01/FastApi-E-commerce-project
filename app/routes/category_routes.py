from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session
from sqlalchemy import or_

from app.database import get_db
from app.models.category import Category
from app.schemas import CategoryCreate, CategoryUpdate, CategoryOut, CategoryListOut

router = APIRouter(prefix="/categories", tags=["Categories"])

@router.post("", response_model=CategoryOut, status_code=status.HTTP_201_CREATED)
def create_category(payload: CategoryCreate, db: Session = Depends(get_db)):
    name = (payload.name or "").strip()
    slug = (payload.slug or "").strip() or None  #  safe

    if not name:
        raise HTTPException(status_code=400, detail="Name is required")

    if slug:
        exists = db.query(Category).filter(Category.slug == slug).first()
        if exists:
            raise HTTPException(status_code=409, detail="Category slug already exists")

    row = Category(name=name, slug=slug)
    db.add(row)
    db.commit()
    db.refresh(row)
    return row


@router.get("", response_model=CategoryListOut)
def list_categories(
    page: int = Query(1, ge=1),
    limit: int = Query(10, ge=1, le=100),
    q: str | None = Query(default=None, description="Search name/slug"),
    sort_by: str = Query(default="id", description="Sort by: id, name, slug"),
    sort_dir: str = Query(default="desc", description="Sort dir: asc, desc"),
    db: Session = Depends(get_db),
):
    query = db.query(Category)

    if q and q.strip():
        like = f"%{q.strip()}%"
        query = query.filter(or_(Category.name.ilike(like), Category.slug.ilike(like)))

    total = query.count()

    sort_map = {
        "id": Category.id,
        "name": Category.name,
        "slug": Category.slug,
    }
    col = sort_map.get(sort_by, Category.id)

    if (sort_dir or "").lower() == "asc":
        query = query.order_by(col.asc())
    else:
        query = query.order_by(col.desc())
    items = query.offset((page - 1) * limit).limit(limit).all()

    return {"items": items, "total": total, "page": page, "limit": limit}


@router.get("/{category_id}", response_model=CategoryOut)
def get_category(category_id: int, db: Session = Depends(get_db)):
    row = db.query(Category).filter(Category.id == category_id).first()
    if not row:
        raise HTTPException(status_code=404, detail="Category not found")
    return row


@router.put("/{category_id}", response_model=CategoryOut)
def update_category(category_id: int, payload: CategoryUpdate, db: Session = Depends(get_db)):
    row = db.query(Category).filter(Category.id == category_id).first()
    if not row:
        raise HTTPException(status_code=404, detail="Category not found")

    if payload.name is not None:
        name = (payload.name or "").strip()
        if not name:
            raise HTTPException(status_code=400, detail="Name is required")
        row.name = name

    if payload.slug is not None:
        slug = (payload.slug or "").strip()
        if slug == "":
            row.slug = None
        else:
            if slug != (row.slug or ""):
                exists = db.query(Category).filter(Category.slug == slug, Category.id != category_id).first()
                if exists:
                    raise HTTPException(status_code=409, detail="Category slug already exists")
            row.slug = slug

    db.commit()
    db.refresh(row)
    return row


@router.delete("/{category_id}")
def delete_category(category_id: int, db: Session = Depends(get_db)):
    row = db.query(Category).filter(Category.id == category_id).first()
    if not row:
        raise HTTPException(status_code=404, detail="Category not found")

    db.delete(row)
    db.commit()
    return {"message": "Category deleted", "id": category_id}
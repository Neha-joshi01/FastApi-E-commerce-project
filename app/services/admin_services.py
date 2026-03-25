from sqlalchemy.orm import Session
from sqlalchemy import or_, asc, desc
from sqlalchemy.exc import IntegrityError
from fastapi import HTTPException
from passlib.context import CryptContext
from app.models.user import User

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

def hash_password(password: str) -> str:
    return pwd_context.hash(password)

def create_user_service(data, db: Session) -> User:
    exists = db.query(User).filter(User.email == data.email).first()
    if exists:
        raise HTTPException(status_code=400, detail="Email already exists")

    user = User(
        full_name=data.full_name,
        email=data.email,
        hashed_password=hash_password(data.password),
        role=data.role,
        is_active=data.is_active,
        otp=None,
        phone_number=data.phone_number,
        designation=data.designation,
    )
    db.add(user)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=400, detail="Email already exists")

    db.refresh(user)
    return user


def update_user_service(user_id: int, data, db: Session) -> User:
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    payload = data.model_dump(exclude_unset=True)
    for k, v in payload.items():
        setattr(user, k, v)

    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=400, detail="Email already exists")

    db.refresh(user)
    return user


def delete_user_service(user_id: int, db: Session):
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    db.delete(user)
    db.commit()
    return {"message": "User deleted successfully"}


def list_users_service(db: Session, q, role, is_active, page, limit, sort_by, sort_dir):
    query = db.query(User)

    if q:
        like = f"%{q.strip()}%"
        query = query.filter(
            or_(
                User.full_name.like(like),
                User.email.like(like),
                User.phone_number.like(like),
                User.designation.like(like),
            )
        )

    if role:
        query = query.filter(User.role == role)

    if is_active is not None:
        query = query.filter(User.is_active == is_active)

    total = query.count()

    allowed_sort_fields = {
        "id": User.id,
        "full_name": User.full_name,
        "email": User.email,
        "role": User.role,
        "is_active": User.is_active,
        "phone_number": User.phone_number,
        "designation": User.designation,
        "created_at": User.created_at,
        "updated_at": User.updated_at,
    }
    sort_col = allowed_sort_fields.get(sort_by, User.id)
    order_fn = asc if (sort_dir or "").lower() == "asc" else desc

    items = (
        query.order_by(order_fn(sort_col))
        .offset((page - 1) * limit)
        .limit(limit)
        .all()
    )

    return total, items


def create_employee_service(data, db: Session) -> User:
    user = db.query(User).filter(User.id == data.user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    user.role = "employee"
    user.is_active = data.is_active

    if data.phone_number is not None:
        user.phone_number = data.phone_number
    if data.designation is not None:
        user.designation = data.designation

    db.commit()
    db.refresh(user)
    return user


def update_employee_service(employee_id: int, data, db: Session) -> User:
    user = db.query(User).filter(User.id == employee_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="Employee not found")

    if user.role != "employee":
        raise HTTPException(status_code=400, detail="User is not an employee")

    payload = data.model_dump(exclude_unset=True)
    for k in ["phone_number", "designation", "is_active"]:
        if k in payload:
            setattr(user, k, payload[k])

    db.commit()
    db.refresh(user)
    return user


def delete_employee_service(employee_id: int, db: Session):
    user = db.query(User).filter(User.id == employee_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="Employee not found")

    if user.role != "employee":
        raise HTTPException(status_code=400, detail="User is not an employee")
    user.role = "user"
    db.commit()
    return {"message": "Employee removed successfully"}


def list_employees_service(db: Session, q, is_active, page, limit, sort_by, sort_dir):
    query = db.query(User).filter(User.role == "employee")

    if q:
        like = f"%{q.strip()}%"
        query = query.filter(
            or_(
                User.full_name.like(like),
                User.email.like(like),
                User.phone_number.like(like),
                User.designation.like(like),
            )
        )

    if is_active is not None:
        query = query.filter(User.is_active == is_active)

    total = query.count()

    allowed_sort_fields = {
        "id": User.id,
        "full_name": User.full_name,
        "email": User.email,
        "phone_number": User.phone_number,
        "designation": User.designation,
        "is_active": User.is_active,
        "created_at": User.created_at,
        "updated_at": User.updated_at,
    }
    sort_col = allowed_sort_fields.get(sort_by, User.id)
    order_fn = asc if (sort_dir or "").lower() == "asc" else desc

    items = (
        query.order_by(order_fn(sort_col))
        .offset((page - 1) * limit)
        .limit(limit)
        .all()
    )

    return total, items
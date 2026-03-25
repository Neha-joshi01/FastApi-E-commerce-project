from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from sqlalchemy import func

from app.database import get_db
from app.deps import require_admin
from app.models.user import User
from app import schemas

from app.services.admin_services import (
    create_user_service,
    update_user_service,
    delete_user_service,
    list_users_service,
    create_employee_service,
    update_employee_service,
    delete_employee_service,
    list_employees_service,
)

router = APIRouter()

@router.post("/users", dependencies=[Depends(require_admin)])
def create_user(payload: schemas.AdminUserCreate, db: Session = Depends(get_db)):
    u = create_user_service(payload, db)
    return {
        "message": "User created successfully",
        "user": {
            "id": u.id,
            "full_name": u.full_name,
            "email": u.email,
            "role": u.role,
            "is_active": u.is_active,
            "phone_number": u.phone_number,
            "designation": u.designation,
            "created_at": u.created_at,
            "updated_at": u.updated_at,
        },
    }

@router.put("/users/{user_id}", dependencies=[Depends(require_admin)])
def update_user(user_id: int, payload: schemas.AdminUserUpdate, db: Session = Depends(get_db)):
    update_user_service(user_id, payload, db)
    return {"message": "User updated successfully"}

@router.delete("/users/{user_id}", dependencies=[Depends(require_admin)])
def delete_user(user_id: int, db: Session = Depends(get_db)):
    return delete_user_service(user_id, db)

@router.get("/users", dependencies=[Depends(require_admin)])
def list_users(
    db: Session = Depends(get_db),
    q: str | None = Query(default=None, description="Search by name/email/phone/designation"),
    role: str | None = Query(default=None, description="Filter by role: admin/user/employee"),
    is_active: bool | None = Query(default=None),
    page: int = Query(default=1, ge=1),
    limit: int = Query(default=10, ge=1, le=100),
    sort_by: str = Query(default="id"),
    sort_dir: str = Query(default="desc"),
):
    total, users = list_users_service(db, q, role, is_active, page, limit, sort_by, sort_dir)
    return {
        "total": total,
        "page": page,
        "limit": limit,
        "sort_by": sort_by,
        "sort_dir": sort_dir,
        "users": [
            {
                "id": u.id,
                "full_name": u.full_name,
                "email": u.email,
                "role": u.role,
                "is_active": u.is_active,
                "phone_number": u.phone_number,
                "designation": u.designation,
                "created_at": u.created_at,
                "updated_at": u.updated_at,
            }
            for u in users
        ],
    }
from fastapi import HTTPException

@router.get("/users/{user_id}", dependencies=[Depends(require_admin)])
def get_user_by_id(user_id: int, db: Session = Depends(get_db)):
    u = db.query(User).filter(User.id == user_id).first()
    if not u:
        raise HTTPException(status_code=404, detail="User not found")

    return {
        "id": u.id,
        "full_name": u.full_name,
        "email": u.email,
        "role": u.role,
        "is_active": u.is_active,
        "phone_number": u.phone_number,
        "designation": u.designation,
        "created_at": u.created_at,
        "updated_at": u.updated_at,
    }

@router.post("/employees", dependencies=[Depends(require_admin)])
def create_employee(payload: schemas.EmployeeCreate, db: Session = Depends(get_db)):
    u = create_employee_service(payload, db)
    return {"message": "Employee created successfully", "employee_id": u.id}

@router.put("/employees/{employee_id}", dependencies=[Depends(require_admin)])
def update_employee(employee_id: int, payload: schemas.EmployeeUpdate, db: Session = Depends(get_db)):
    update_employee_service(employee_id, payload, db)
    return {"message": "Employee updated successfully"}

@router.delete("/employees/{employee_id}", dependencies=[Depends(require_admin)])
def delete_employee(employee_id: int, db: Session = Depends(get_db)):
    return delete_employee_service(employee_id, db)

@router.get("/employees", dependencies=[Depends(require_admin)])
def list_employees(
    db: Session = Depends(get_db),
    q: str | None = Query(default=None, description="Search by name/email/phone/designation"),
    is_active: bool | None = Query(default=None),
    page: int = Query(default=1, ge=1),
    limit: int = Query(default=10, ge=1, le=100),
    sort_by: str = Query(default="id"),
    sort_dir: str = Query(default="desc"),
):
    total, employees = list_employees_service(db, q, is_active, page, limit, sort_by, sort_dir)
    return {
        "total": total,
        "page": page,
        "limit": limit,
        "sort_by": sort_by,
        "sort_dir": sort_dir,
        "employees": [
            {
                "id": u.id,
                "user_id": u.id,
                "full_name": u.full_name,
                "email": u.email,
                "phone_number": u.phone_number,
                "designation": u.designation,
                "is_active": u.is_active,
                "created_at": u.created_at,
                "updated_at": u.updated_at,
            }
            for u in employees
        ],
    }

@router.get("/admin-dashboard", dependencies=[Depends(require_admin)])
def admin_dashboard_counts(db: Session = Depends(get_db)):
    total_users = db.query(func.count(User.id)).scalar() or 0
    total_employees = db.query(func.count(User.id)).filter(User.role == "employee").scalar() or 0
    return {"users": total_users, "employees": total_employees, "products": 0}
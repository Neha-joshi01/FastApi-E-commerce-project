from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from typing import List
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import get_current_user
from app.models.employee_permission import EmployeePermission
from app.models.employee_permission_master import EmployeePermissionMaster

router = APIRouter(prefix="/employee-permissions", tags=["Employee Permissions"])


DEFAULT_PERMISSION_CODES = [
    "can_view_users",
    "can_view_product",
    "can_view_category",
    "can_view_subcategory",
]


class BulkAssign(BaseModel):
    user_id: int
    permission_ids: List[int]


def _default_permission_ids(db: Session) -> List[int]:
    """
    Convert default permission 'code' -> permission master 'id'
    """
    rows = (
        db.query(EmployeePermissionMaster.id)
        .filter(EmployeePermissionMaster.code.in_(DEFAULT_PERMISSION_CODES))
        .all()
    )
    return [r[0] for r in rows]


@router.get("/all")
def get_all_permissions(db: Session = Depends(get_db)):
    """
    Returns all master permissions.
    Frontend should use this for BOTH Add + Edit screens.
    """
    return (
        db.query(EmployeePermissionMaster)
        .order_by(EmployeePermissionMaster.id.asc())
        .all()
    )


@router.get("/user/{user_id}")
def get_user_permissions(user_id: int, db: Session = Depends(get_db)):
    """
    Returns selected permission ids for a user.
    Frontend uses this to pre-check on Edit.
    """
    rows = (
        db.query(EmployeePermission.permission_id)
        .filter(EmployeePermission.user_id == user_id)
        .all()
    )
    return {"user_id": user_id, "permission_ids": [r[0] for r in rows]}


@router.post("/bulk-assign")
def bulk_assign_permissions(
    payload: BulkAssign,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    """
    Adds permissions if not already present (does not remove old ones).
    """
    if (current_user.role or "").lower() != "admin":
        raise HTTPException(status_code=403, detail="Admin only")

    for pid in payload.permission_ids:
        exists = (
            db.query(EmployeePermission)
            .filter(
                EmployeePermission.user_id == payload.user_id,
                EmployeePermission.permission_id == pid,
            )
            .first()
        )

        if not exists:
            db.add(EmployeePermission(user_id=payload.user_id, permission_id=pid))

    db.commit()
    return {"message": "Permissions assigned successfully"}


@router.post("/set")
def set_permissions(
    payload: BulkAssign,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    """
     Best for checkbox save:
    Replace all permissions for this user with the provided list,
    BUT always keep the 4 default permissions checked.
    """
    if (current_user.role or "").lower() != "admin":
        raise HTTPException(status_code=403, detail="Admin only")

    # Always include defaults
    default_ids = _default_permission_ids(db)
    final_ids = sorted(set(payload.permission_ids + default_ids))

    db.query(EmployeePermission).filter(
        EmployeePermission.user_id == payload.user_id
    ).delete()

    for pid in final_ids:
        db.add(EmployeePermission(user_id=payload.user_id, permission_id=pid))

    db.commit()
    return {
        "message": "Permissions updated",
        "user_id": payload.user_id,
        "count": len(final_ids),
        "permission_ids": final_ids,
    }
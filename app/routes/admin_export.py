from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
from io import BytesIO
from openpyxl import Workbook
from app.database import get_db
from app.models.user import User
from app.deps import get_current_user

router = APIRouter(prefix="/admin/export", tags=["Export"])

@router.get("/users.xlsx")
def export_users_excel(
    role: str | None = None,
    q: str | None = None,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    if (current_user.role or "").lower() != "admin":
        raise HTTPException(status_code=403, detail="Admin only")

    query = db.query(User)

    if role:
        query = query.filter(User.role == role)

    if q:
        like = f"%{q.strip()}%"
        query = query.filter(
            (User.full_name.ilike(like)) |
            (User.email.ilike(like))
        )

    users = query.all()
    wb = Workbook()
    ws = wb.active
    ws.title = "Users"
    ws.append([
        "ID",
        "Full Name",
        "Email",
        "Role",
        "Active",
        "Phone Number",
        "Designation",
        "Created At"
    ])
    for u in users:
        ws.append([
            u.id,
            u.full_name,
            u.email,
            u.role,
            u.is_active,
            u.phone_number,
            u.designation,
            str(u.created_at),
        ])
    stream = BytesIO()
    wb.save(stream)
    stream.seek(0)

    return StreamingResponse(
        stream,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={
            "Content-Disposition": "attachment; filename=users.xlsx"
        },
    )
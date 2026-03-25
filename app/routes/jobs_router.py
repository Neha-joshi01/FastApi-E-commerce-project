from fastapi import APIRouter, Depends, Query, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import desc, asc

from app.database import get_db
from app.deps import get_current_user
from app.models.jobs import Job
from app.models.job_execution import JobExecutionLog
from app.schemas import JobListOut, JobExecutionLogListOut

router = APIRouter(prefix="/jobs", tags=["Jobs"])


def is_admin(user) -> bool:
    return (getattr(user, "role", "") or "").lower() == "admin"


@router.get("", response_model=JobListOut)
def list_jobs(
    page: int = Query(1, ge=1),
    limit: int = Query(10, ge=1, le=100),
    sort_by: str = Query("id"),
    sort_dir: str = Query("desc"),
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    if not is_admin(current_user):
        raise HTTPException(status_code=403, detail="Admin only")

    query = db.query(Job)

    sort_map = {
        "id": Job.id,
        "job_code": Job.job_code,
        "job_name": Job.job_name,
        "job_type": Job.job_type,
        "schedule_type": Job.schedule_type,
        "interval_minutes": Job.interval_minutes,
        "cron_expression": Job.cron_expression,
        "is_active": Job.is_active,
        "next_run_at": Job.next_run_at,
        "last_run_at": Job.last_run_at,
        "last_status": Job.last_status,
    }

    col = sort_map.get((sort_by or "id").lower(), Job.id)
    direction = (sort_dir or "desc").lower()

    if direction == "asc":
        query = query.order_by(asc(col))
    else:
        query = query.order_by(desc(col))

    total = query.count()
    items = query.offset((page - 1) * limit).limit(limit).all()

    return {
        "items": items,
        "total": total,
        "page": page,
        "limit": limit,
    }


@router.get("/{job_id}/execution-logs", response_model=JobExecutionLogListOut)
def list_job_execution_logs(
    job_id: int,
    page: int = Query(1, ge=1),
    limit: int = Query(10, ge=1, le=200),
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    if not is_admin(current_user):
        raise HTTPException(status_code=403, detail="Admin only")

    job = db.query(Job).filter(Job.id == job_id).first()
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")

    query = (
        db.query(JobExecutionLog)
        .filter(JobExecutionLog.job_id == job_id)
        .order_by(desc(JobExecutionLog.id))
    )

    total = query.count()
    items = query.offset((page - 1) * limit).limit(limit).all()

    return {
        "items": items,
        "total": total,
        "page": page,
        "limit": limit,
    }
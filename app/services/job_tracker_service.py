from datetime import datetime
from sqlalchemy.orm import Session

from app.models.jobs import Job
from app.models.job_execution import JobExecutionLog


def get_job_by_code(db: Session, job_code: str):
    return db.query(Job).filter(Job.job_code == job_code).first()


def start_job_log(db: Session, job: Job) -> JobExecutionLog:
    job.last_status = "Running"
    job.last_run_at = datetime.now()

    log = JobExecutionLog(
        job_id=job.id,
        job_name=job.job_name,
        job_type=job.job_type,
        start_time=datetime.now(),
        status="Running",
        processed_count=0,
    )
    db.add(log)
    db.commit()
    db.refresh(log)
    return log


def complete_job_log(db: Session, job: Job, log: JobExecutionLog, processed_count: int = 0):
    log.end_time = datetime.now()
    log.status = "Completed"
    log.processed_count = processed_count

    job.last_status = "Completed"
    job.last_run_at = datetime.now()

    db.commit()


def fail_job_log(db: Session, job: Job, log: JobExecutionLog, error_message: str):
    log.end_time = datetime.now()
    log.status = "Failed"
    log.error_message = error_message

    job.last_status = "Failed"
    job.last_run_at = datetime.now()

    db.commit()
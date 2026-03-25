from sqlalchemy import Column, Integer, String, Boolean, DateTime
from sqlalchemy.sql import func
from app.database import Base


class Job(Base):
    __tablename__ = "jobs"

    id = Column(Integer, primary_key=True, index=True)

    job_code = Column(String(100), unique=True)
    job_name = Column(String(200))
    job_type = Column(String(100))

    schedule_type = Column(String(50))
    interval_minutes = Column(Integer, nullable=True)
    cron_expression = Column(String(100), nullable=True)

    is_active = Column(Boolean, default=True)

    next_run_at = Column(DateTime, nullable=True)
    last_run_at = Column(DateTime, nullable=True)

    last_status = Column(String(20), default="Completed")

    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, onupdate=func.now())
from app.database import SessionLocal
from app.services.stock_service import check_low_and_out_of_stock, send_daily_stock_summary
from app.services.job_tracker_service import (
    get_job_by_code,
    start_job_log,
    complete_job_log,
    fail_job_log,
)
from apscheduler.schedulers.background import BackgroundScheduler

scheduler = BackgroundScheduler()


def run_low_stock_job():
    db = SessionLocal()
    try:
        job = get_job_by_code(db, "LOW_STOCK_JOB")
        if not job or not job.is_active:
            return

        log = start_job_log(db, job)

        try:
            processed_count = check_low_and_out_of_stock()
            complete_job_log(db, job, log, processed_count)
        except Exception as e:
            fail_job_log(db, job, log, str(e))
            raise

    finally:
        db.close()


def run_daily_stock_summary_job():
    db = SessionLocal()
    try:
        job = get_job_by_code(db, "DAILY_STOCK_EMAIL")
        if not job or not job.is_active:
            return

        log = start_job_log(db, job)

        try:
            processed_count = send_daily_stock_summary()
            complete_job_log(db, job, log, processed_count)
        except Exception as e:
            fail_job_log(db, job, log, str(e))
            raise

    finally:
        db.close()


scheduler.add_job(
    run_low_stock_job,
    "interval",
    minutes=5,
    id="LOW_STOCK_JOB",
    replace_existing=True,
)

scheduler.add_job(
    run_daily_stock_summary_job,
    "cron",
    hour=16,
    minute=00,
    id="DAILY_STOCK_EMAIL",
    replace_existing=True,
)



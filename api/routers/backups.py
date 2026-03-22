from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from api.database import get_db
from api.models.job_model import BackupJob, BackupSchedule, BackupJobLog
from api.models.database_model import RegisteredDatabase
from api.schemas.job_schema import BackupCreate, BackupResponse, BackupJobLogResponse
from api.schemas.database_schema import ScheduleCreate, ScheduleResponse
from api.job_queue.producer import publish_backup_job
from api.services.database_service import decrypt_password
from croniter import croniter
from datetime import datetime
import uuid

router = APIRouter(prefix="/backups", tags=["Backups"])


@router.post("", response_model=BackupResponse, status_code=status.HTTP_202_ACCEPTED)
def create_backup(backup_req: BackupCreate, db: Session = Depends(get_db)):
    """Create and enqueue a backup job."""
    # Validate database exists and is active
    db_model = db.query(RegisteredDatabase).filter(
        RegisteredDatabase.id == backup_req.database_id
    ).first()
    if not db_model or not db_model.is_active:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Database not found or inactive")

    # Create backup job
    job = BackupJob(
        id=uuid.uuid4(),
        database_id=backup_req.database_id,
        status="PENDING",
        trigger="manual",
    )
    db.add(job)
    db.commit()
    db.refresh(job)

    # Publish to Redis queue
    payload = {
        "job_id": str(job.id),
        "database_id": str(backup_req.database_id),
        "db_type": db_model.db_type,
        "host": db_model.host,
        "port": db_model.port,
        "database_name": db_model.database_name,
        "username": db_model.username,
        "password_encrypted": db_model.password_encrypted,
    }
    publish_backup_job(payload)

    return job


@router.get("", response_model=list[BackupResponse])
def list_backups(
    database_id: uuid.UUID = None,
    status: str = None,
    limit: int = 100,
    db: Session = Depends(get_db),
):
    """List backup jobs with optional filters."""
    query = db.query(BackupJob)

    if database_id:
        query = query.filter(BackupJob.database_id == database_id)
    if status:
        query = query.filter(BackupJob.status == status)

    return query.order_by(BackupJob.created_at.desc()).limit(limit).all()


@router.get("/{job_id}", response_model=BackupResponse)
def get_backup(job_id: uuid.UUID, db: Session = Depends(get_db)):
    """Get a specific backup job."""
    job = db.query(BackupJob).filter(BackupJob.id == job_id).first()
    if not job:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Backup job not found")
    return job


@router.get("/{job_id}/logs", response_model=list[BackupJobLogResponse])
def get_backup_logs(job_id: uuid.UUID, db: Session = Depends(get_db)):
    """Get logs for a backup job."""
    logs = (
        db.query(BackupJobLog)
        .filter(BackupJobLog.job_id == job_id)
        .order_by(BackupJobLog.created_at)
        .all()
    )
    return logs


@router.post("/schedule", response_model=ScheduleResponse, status_code=status.HTTP_201_CREATED)
def create_schedule(sched_req: ScheduleCreate, db: Session = Depends(get_db)):
    """Set or update a cron schedule for a database."""
    # Validate cron expression
    if not croniter.is_valid(sched_req.cron_expression):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid cron expression"
        )

    # Verify database exists
    db_model = db.query(RegisteredDatabase).filter(
        RegisteredDatabase.id == sched_req.database_id
    ).first()
    if not db_model:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Database not found")

    # Calculate next run time
    cron = croniter(sched_req.cron_expression, datetime.utcnow())
    next_run = cron.get_next(datetime)

    # Check if schedule already exists for this database
    existing = db.query(BackupSchedule).filter(
        BackupSchedule.database_id == sched_req.database_id
    ).first()

    if existing:
        existing.cron_expression = sched_req.cron_expression
        existing.next_run_at = next_run
        existing.is_active = True
        db.commit()
        db.refresh(existing)
        return existing

    # Create new schedule
    schedule = BackupSchedule(
        id=uuid.uuid4(),
        database_id=sched_req.database_id,
        cron_expression=sched_req.cron_expression,
        next_run_at=next_run,
        is_active=True,
    )
    db.add(schedule)
    db.commit()
    db.refresh(schedule)
    return schedule


@router.get("/schedule/{database_id}", response_model=ScheduleResponse)
def get_schedule(database_id: uuid.UUID, db: Session = Depends(get_db)):
    """Get schedule for a database."""
    schedule = db.query(BackupSchedule).filter(
        BackupSchedule.database_id == database_id
    ).first()
    if not schedule:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Schedule not found")
    return schedule


@router.delete("/schedule/{database_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_schedule(database_id: uuid.UUID, db: Session = Depends(get_db)):
    """Deactivate a schedule."""
    schedule = db.query(BackupSchedule).filter(
        BackupSchedule.database_id == database_id
    ).first()
    if not schedule:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Schedule not found")
    schedule.is_active = False
    db.commit()

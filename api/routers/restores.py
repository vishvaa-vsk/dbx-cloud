from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from api.database import get_db
from api.models.job_model import RestoreJob, BackupJob
from api.models.database_model import RegisteredDatabase
from api.schemas.job_schema import RestoreCreate, RestoreResponse
from api.job_queue.producer import publish_restore_job
import uuid

router = APIRouter(prefix="/restores", tags=["Restores"])


@router.post("", response_model=RestoreResponse, status_code=status.HTTP_202_ACCEPTED)
def create_restore(restore_req: RestoreCreate, db: Session = Depends(get_db)):
    """Create and enqueue a restore job."""
    # Validate backup job exists and has succeeded
    backup = db.query(BackupJob).filter(BackupJob.id == restore_req.backup_job_id).first()
    if not backup or backup.status != "SUCCEEDED":
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Backup not found or not in SUCCEEDED status",
        )

    # Validate target database exists
    target_db = db.query(RegisteredDatabase).filter(
        RegisteredDatabase.id == restore_req.target_database_id
    ).first()
    if not target_db or not target_db.is_active:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Target database not found or inactive"
        )

    # Create restore job
    restore_job = RestoreJob(
        id=uuid.uuid4(),
        backup_job_id=restore_req.backup_job_id,
        target_database_id=restore_req.target_database_id,
        status="PENDING",
    )
    db.add(restore_job)
    db.commit()
    db.refresh(restore_job)

    # Publish to Redis queue
    payload = {
        "restore_job_id": str(restore_job.id),
        "backup_job_id": str(restore_req.backup_job_id),
        "storage_path": backup.storage_path,
        "storage_backend": backup.storage_backend,
        "target_database_id": str(restore_req.target_database_id),
        "target_host": target_db.host,
        "target_port": target_db.port,
        "target_db_name": target_db.database_name,
        "target_username": target_db.username,
        "target_password_encrypted": target_db.password_encrypted,
        "checksum": backup.checksum,
    }
    publish_restore_job(payload)

    return restore_job


@router.get("", response_model=list[RestoreResponse])
def list_restores(db: Session = Depends(get_db)):
    """List all restore jobs."""
    return db.query(RestoreJob).order_by(RestoreJob.created_at.desc()).all()


@router.get("/{restore_id}", response_model=RestoreResponse)
def get_restore(restore_id: uuid.UUID, db: Session = Depends(get_db)):
    """Get a specific restore job."""
    job = db.query(RestoreJob).filter(RestoreJob.id == restore_id).first()
    if not job:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Restore job not found")
    return job

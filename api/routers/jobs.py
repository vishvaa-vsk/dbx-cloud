from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from api.database import get_db
from api.models.job_model import BackupJob, RestoreJob
import uuid

router = APIRouter(prefix="/jobs", tags=["Jobs"])


@router.get("/{job_id}/status")
def get_job_status(job_id: uuid.UUID, db: Session = Depends(get_db)):
    """Get status of a job (backup or restore)."""
    # Check if it's a backup job
    backup = db.query(BackupJob).filter(BackupJob.id == job_id).first()
    if backup:
        return {
            "job_id": str(backup.id),
            "job_type": "backup",
            "status": backup.status,
            "updated_at": backup.updated_at or backup.created_at,
        }

    # Check if it's a restore job
    restore = db.query(RestoreJob).filter(RestoreJob.id == job_id).first()
    if restore:
        return {
            "job_id": str(restore.id),
            "job_type": "restore",
            "status": restore.status,
            "updated_at": restore.created_at,
        }

    raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Job not found")

from pydantic import BaseModel, ConfigDict
from uuid import UUID
from datetime import datetime
from typing import Optional


class BackupCreate(BaseModel):
    database_id: UUID


class BackupResponse(BaseModel):
    id: UUID
    database_id: UUID
    status: str
    trigger: str
    storage_backend: Optional[str] = None
    storage_path: Optional[str] = None
    file_size_bytes: Optional[int] = None
    checksum: Optional[str] = None
    retry_count: int
    error_message: Optional[str] = None
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class BackupJobLogResponse(BaseModel):
    id: UUID
    level: str
    message: str
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class RestoreCreate(BaseModel):
    backup_job_id: UUID
    target_database_id: UUID


class RestoreResponse(BaseModel):
    id: UUID
    backup_job_id: UUID
    target_database_id: UUID
    status: str
    verified: bool
    error_message: Optional[str] = None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)

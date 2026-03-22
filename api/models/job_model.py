from sqlalchemy import Column, String, Integer, DateTime, Boolean, BigInteger, Text, ForeignKey, Index
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from api.database import Base
from datetime import datetime
import uuid


class BackupJob(Base):
    __tablename__ = "backup_jobs"
    __table_args__ = (
        Index('idx_backup_database_id', 'database_id'),
        Index('idx_backup_status', 'status'),
        Index('idx_backup_created_at', 'created_at'),
    )

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    database_id = Column(UUID(as_uuid=True), ForeignKey("registered_databases.id"), nullable=False)
    status = Column(String(20), default="PENDING", nullable=False)  # PENDING, RUNNING, SUCCEEDED, FAILED, RETRYING, CANCELLED
    trigger = Column(String(20), default="manual", nullable=False)  # "manual" or "scheduled"
    storage_backend = Column(String(10))  # "s3" or "local"
    storage_path = Column(String(500))  # path/key where backup is stored
    file_size_bytes = Column(BigInteger)  # size of compressed archive
    checksum = Column(String(64))  # SHA-256 hash
    retry_count = Column(Integer, default=0, nullable=False)
    error_message = Column(Text)
    started_at = Column(DateTime)
    completed_at = Column(DateTime)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    # Relationships
    logs = relationship("BackupJobLog", back_populates="job", cascade="all, delete-orphan")

    def __repr__(self):
        return f"<BackupJob(id={self.id}, database_id={self.database_id}, status={self.status})>"


class BackupJobLog(Base):
    __tablename__ = "backup_job_logs"
    __table_args__ = (
        Index('idx_log_job_id', 'job_id'),
        Index('idx_log_created_at', 'created_at'),
    )

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    job_id = Column(UUID(as_uuid=True), ForeignKey("backup_jobs.id"), nullable=False)
    level = Column(String(10), default="INFO", nullable=False)  # "INFO", "WARNING", "ERROR"
    message = Column(Text, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    # Relationships
    job = relationship("BackupJob", back_populates="logs")

    def __repr__(self):
        return f"<BackupJobLog(id={self.id}, job_id={self.job_id}, level={self.level})>"


class RestoreJob(Base):
    __tablename__ = "restore_jobs"
    __table_args__ = (
        Index('idx_restore_backup_job_id', 'backup_job_id'),
        Index('idx_restore_target_database_id', 'target_database_id'),
        Index('idx_restore_status', 'status'),
    )

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    backup_job_id = Column(UUID(as_uuid=True), ForeignKey("backup_jobs.id"), nullable=False)
    target_database_id = Column(UUID(as_uuid=True), ForeignKey("registered_databases.id"), nullable=False)
    status = Column(String(20), default="PENDING", nullable=False)  # PENDING, RUNNING, SUCCEEDED, FAILED
    verified = Column(Boolean, default=False, nullable=False)  # True if post-restore verification passed
    error_message = Column(Text)
    started_at = Column(DateTime)
    completed_at = Column(DateTime)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    def __repr__(self):
        return f"<RestoreJob(id={self.id}, backup_job_id={self.backup_job_id}, status={self.status})>"


class BackupSchedule(Base):
    __tablename__ = "backup_schedules"
    __table_args__ = (
        Index('idx_schedule_database_id', 'database_id'),
        Index('idx_schedule_next_run_at', 'next_run_at'),
    )

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    database_id = Column(UUID(as_uuid=True), ForeignKey("registered_databases.id"), unique=True, nullable=False)
    cron_expression = Column(String(100), nullable=False)  # e.g., "0 2 * * *"
    is_active = Column(Boolean, default=True, nullable=False)
    last_run_at = Column(DateTime)
    next_run_at = Column(DateTime)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    def __repr__(self):
        return f"<BackupSchedule(id={self.id}, database_id={self.database_id}, cron={self.cron_expression})>"

from pydantic import BaseModel, Field, ConfigDict
from uuid import UUID
from datetime import datetime
from typing import Optional, Literal


class DatabaseCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=100, description="Alias for the database")
    db_type: Literal["postgresql", "mongodb"] = Field(..., description="Database type")
    host: str = Field(..., description="Database host/IP")
    port: int = Field(..., ge=1, le=65535, description="Database port")
    database_name: str = Field(..., description="Name of database to backup")
    username: str = Field(..., description="Database username")
    password: str = Field(..., description="Database password")


class DatabaseResponse(BaseModel):
    id: UUID
    name: str
    db_type: str
    host: str
    port: int
    database_name: str
    username: str
    is_active: bool
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class ScheduleCreate(BaseModel):
    database_id: UUID = Field(..., description="Database to schedule backups for")
    cron_expression: str = Field(..., description="Cron expression (e.g., '0 2 * * *')")


class ScheduleResponse(BaseModel):
    id: UUID
    database_id: UUID
    cron_expression: str
    is_active: bool
    next_run_at: Optional[datetime] = None
    last_run_at: Optional[datetime] = None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)

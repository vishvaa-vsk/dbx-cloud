from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    metadata_db_url: str
    redis_url: str
    storage_backend: str = "local"
    local_storage_path: str = "./backups"
    s3_bucket_name: str = ""
    aws_access_key_id: str = ""
    aws_secret_access_key: str = ""
    aws_region: str = "us-east-1"
    max_retry_attempts: int = 3
    retry_delay_seconds: int = 30
    fernet_key: str = ""

    class Config:
        env_file = ".env"
        case_sensitive = False


@lru_cache()
def get_settings():
    return Settings()

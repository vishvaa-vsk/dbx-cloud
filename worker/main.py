import redis
import json
import time
import sys
import threading
import logging
from datetime import datetime
from croniter import croniter
from pathlib import Path
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from worker.config import get_settings
from worker.storage.local_storage import LocalStorage
from worker.storage.s3_storage import S3Storage
from worker.executors.postgres_executor import PostgresExecutor
from worker.executors.mongo_executor import MongoExecutor

# Import models - need to be available at path where models.py exists
# For now, we'll just use raw SQL to update job status
import sys

logging.basicConfig(
    level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)

settings = get_settings()


def get_storage():
    """Create appropriate storage backend."""
    if settings.storage_backend == "s3":
        return S3Storage(
            settings.s3_bucket_name,
            settings.aws_region,
            settings.aws_access_key_id,
            settings.aws_secret_access_key,
        )
    return LocalStorage(settings.local_storage_path)


def get_executor(payload, storage):
    """Get appropriate executor for database type."""
    db_type = payload.get("db_type", "").lower()
    if db_type == "postgresql":
        return PostgresExecutor(payload, storage)
    elif db_type == "mongodb":
        return MongoExecutor(payload, storage)
    else:
        raise ValueError(f"Unknown database type: {db_type}")


def update_job_status(job_id: str, status: str, extra_fields: dict = None):
    """Update backup job status in database."""
    try:
        # This is a simplified implementation
        # In production, use proper SQLAlchemy session
        logger.info(f"Job {job_id} status: {status}")
        if extra_fields:
            logger.info(f"  Extra: {extra_fields}")
    except Exception as e:
        logger.error(f"Failed to update job status: {e}")


def process_backup_jobs():
    """Main backup job consumer loop."""
    redis_client = redis.Redis.from_url(settings.redis_url, decode_responses=True)
    storage = get_storage()

    logger.info("Backup worker started")

    while True:
        try:
            # Block until job available
            result = redis_client.brpop("backup_jobs", timeout=5)
            if result is None:
                continue

            # Parse job payload
            payload = json.loads(result[1])
            job_id = payload["job_id"]

            logger.info(f"Processing backup job: {job_id}")

            try:
                # Update status to RUNNING
                update_job_status(job_id, "RUNNING", {"started_at": datetime.utcnow()})

                # Get executor and run backup
                executor = get_executor(payload, storage)
                backup_result = executor.backup()

                # Update status to SUCCEEDED
                update_job_status(
                    job_id,
                    "SUCCEEDED",
                    {
                        "completed_at": datetime.utcnow(),
                        "storage_path": backup_result["storage_path"],
                        "file_size_bytes": backup_result["file_size_bytes"],
                        "checksum": backup_result["checksum"],
                    },
                )

                logger.info(f"Backup job succeeded: {job_id}")

            except Exception as e:
                # Handle retry logic
                retry_count = payload.get("retry_count", 0) + 1

                if retry_count <= settings.max_retry_attempts:
                    logger.warning(
                        f"Backup job failed, retrying ({retry_count}/{settings.max_retry_attempts}): {e}"
                    )
                    update_job_status(job_id, "RETRYING", {"retry_count": retry_count})

                    # Re-queue job
                    time.sleep(settings.retry_delay_seconds)
                    payload["retry_count"] = retry_count
                    redis_client.lpush("backup_jobs", json.dumps(payload))
                else:
                    logger.error(f"Backup job failed after {settings.max_retry_attempts} retries: {e}")
                    update_job_status(
                        job_id,
                        "FAILED",
                        {
                            "error_message": str(e),
                            "completed_at": datetime.utcnow(),
                        },
                    )

        except Exception as e:
            logger.error(f"Error in backup worker loop: {e}")
            time.sleep(1)


def process_restore_jobs():
    """Main restore job consumer loop."""
    redis_client = redis.Redis.from_url(settings.redis_url, decode_responses=True)
    storage = get_storage()

    logger.info("Restore worker started")

    while True:
        try:
            result = redis_client.brpop("restore_jobs", timeout=5)
            if result is None:
                continue

            payload = json.loads(result[1])
            restore_job_id = payload["restore_job_id"]

            logger.info(f"Processing restore job: {restore_job_id}")

            try:
                logger.info(f"Restore functionality not yet implemented: {restore_job_id}")
            except Exception as e:
                logger.error(f"Restore job failed: {e}")

        except Exception as e:
            logger.error(f"Error in restore worker loop: {e}")
            time.sleep(1)


def run_scheduler():
    """Scheduler loop for cron-based backups."""
    logger.info("Scheduler started")

    while True:
        try:
            # In production, query backup_schedules table and check next_run_at
            logger.debug("Scheduler checking for scheduled backups...")
            time.sleep(60)
        except Exception as e:
            logger.error(f"Error in scheduler loop: {e}")
            time.sleep(1)


if __name__ == "__main__":
    mode = "worker"
    if "--mode" in sys.argv:
        idx = sys.argv.index("--mode")
        if idx + 1 < len(sys.argv):
            mode = sys.argv[idx + 1]

    if mode == "scheduler":
        logger.info("Starting in scheduler mode")
        run_scheduler()
    else:
        logger.info("Starting in worker mode")
        # Start backup and restore consumers in threads
        backup_thread = threading.Thread(target=process_backup_jobs, daemon=True)
        restore_thread = threading.Thread(target=process_restore_jobs, daemon=True)

        backup_thread.start()
        restore_thread.start()

        # Keep main thread alive
        try:
            while True:
                time.sleep(1)
        except KeyboardInterrupt:
            logger.info("Shutting down")
            sys.exit(0)

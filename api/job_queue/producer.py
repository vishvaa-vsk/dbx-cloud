from redis import Redis
from api.config import get_settings
import json
import logging

logger = logging.getLogger(__name__)

settings = get_settings()

try:
    redis_client = Redis.from_url(settings.redis_url, decode_responses=True)
    redis_client.ping()
except Exception as e:
    logger.warning(f"Redis connection warning: {e}")
    redis_client = None


def publish_backup_job(payload: dict):
    """Publish a backup job to Redis queue."""
    if not redis_client:
        raise Exception("Redis client not available")
    try:
        redis_client.lpush("backup_jobs", json.dumps(payload))
        logger.info(f"Published backup job: {payload.get('job_id')}")
    except Exception as e:
        logger.error(f"Failed to publish backup job: {e}")
        raise


def publish_restore_job(payload: dict):
    """Publish a restore job to Redis queue."""
    if not redis_client:
        raise Exception("Redis client not available")
    try:
        redis_client.lpush("restore_jobs", json.dumps(payload))
        logger.info(f"Published restore job: {payload.get('restore_job_id')}")
    except Exception as e:
        logger.error(f"Failed to publish restore job: {e}")
        raise

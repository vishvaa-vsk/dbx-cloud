from abc import ABC, abstractmethod


class BaseExecutor(ABC):
    """Abstract base class for backup/restore executors."""

    def __init__(self, job_payload: dict, storage):
        self.job = job_payload
        self.storage = storage

    @abstractmethod
    def backup(self) -> dict:
        """
        Execute backup.
        Returns dict with: storage_path, file_size_bytes, checksum
        """
        pass

    @abstractmethod
    def restore(self) -> bool:
        """Execute restore. Returns True on success."""
        pass

    def log(self, message: str, level: str = "INFO"):
        """Log a message for this job."""
        print(
            f"[{level}] [{self.job.get('job_id', 'unknown')}] {message}",
            flush=True,
        )

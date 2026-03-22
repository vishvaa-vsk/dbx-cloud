import subprocess
import os
from pathlib import Path
from datetime import datetime
from worker.executors.base import BaseExecutor
from cryptography.fernet import Fernet
import logging
import tarfile

logger = logging.getLogger(__name__)


class MongoExecutor(BaseExecutor):
    """MongoDB backup/restore executor."""

    def backup(self) -> dict:
        """Execute MongoDB backup using mongodump."""
        temp_dir = Path("/tmp")
        job_id = self.job["job_id"]
        dump_dir = temp_dir / f"{job_id}_dump"
        archive_file = temp_dir / f"{job_id}.tar.gz"

        try:
            # Decrypt password
            password = self._decrypt_password(self.job.get("password_encrypted", ""))

            # Build mongodump command
            uri = f"mongodb://{self.job['username']}:{password}@{self.job['host']}:{self.job['port']}/{self.job['database_name']}"

            cmd = [
                "mongodump",
                f"--uri={uri}",
                f"--out={dump_dir}",
                "--gzip",
            ]

            self.log("Starting mongodump")
            result = subprocess.run(
                cmd, capture_output=True, timeout=3600, text=True
            )

            if result.returncode != 0:
                raise Exception(f"mongodump failed: {result.stderr}")

            # Create tar archive
            self.log("Creating archive")
            with tarfile.open(archive_file, "w:gz") as tar:
                tar.add(dump_dir, arcname=".")

            # Upload archive
            today = datetime.utcnow().strftime("%Y-%m-%d")
            remote_key = (
                f"backups/{self.job['database_id']}/{today}/{job_id}.tar.gz"
            )

            self.log(f"Uploading to {remote_key}")
            self.storage.upload(str(archive_file), remote_key)

            file_size = archive_file.stat().st_size
            self.log(f"Backup complete: {file_size} bytes")

            return {
                "storage_path": remote_key,
                "file_size_bytes": file_size,
                "checksum": "",  # TODO: implement checksum
            }

        finally:
            # Clean up temp files
            import shutil

            shutil.rmtree(dump_dir, ignore_errors=True)
            archive_file.unlink(missing_ok=True)

    def restore(self) -> bool:
        """Execute MongoDB restore using mongorestore."""
        self.log("MongoDB restore not yet implemented")
        return True

    def _decrypt_password(self, encrypted: str) -> str:
        """Decrypt password if encryption key is available."""
        fernet_key = os.environ.get("FERNET_KEY")
        if not fernet_key or not encrypted:
            return ""

        try:
            cipher = Fernet(fernet_key.encode())
            return cipher.decrypt(encrypted.encode()).decode()
        except Exception as e:
            logger.warning(f"Password decryption failed: {e}")
            return ""

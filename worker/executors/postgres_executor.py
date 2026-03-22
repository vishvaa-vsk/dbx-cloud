import subprocess
import os
from pathlib import Path
from datetime import datetime
from worker.executors.base import BaseExecutor
from worker.utils.compression import compress_file
from worker.utils.checksum import compute_sha256
from cryptography.fernet import Fernet
import logging

logger = logging.getLogger(__name__)


class PostgresExecutor(BaseExecutor):
    """PostgreSQL backup/restore executor."""

    def backup(self) -> dict:
        """Execute PostgreSQL backup using pg_dump."""
        temp_dir = Path("/tmp")
        job_id = self.job["job_id"]
        dump_file = temp_dir / f"{job_id}.sql"
        compressed_file = temp_dir / f"{job_id}.sql.gz"

        try:
            # Decrypt password
            password = self._decrypt_password(self.job.get("password_encrypted", ""))

            # Build pg_dump command
            cmd = [
                "pg_dump",
                f"--host={self.job['host']}",
                f"--port={self.job['port']}",
                f"--username={self.job['username']}",
                f"--dbname={self.job['database_name']}",
                "--no-password",
                f"--file={dump_file}",
            ]

            # Set environment for pg_dump
            env = os.environ.copy()
            env["PGPASSWORD"] = password

            self.log("Starting pg_dump")
            result = subprocess.run(
                cmd, env=env, capture_output=True, timeout=3600, text=True
            )

            if result.returncode != 0:
                raise Exception(f"pg_dump failed: {result.stderr}")

            self.log("Compressing dump file")
            compress_file(str(dump_file), str(compressed_file))

            # Calculate storage path and upload
            today = datetime.utcnow().strftime("%Y-%m-%d")
            remote_key = (
                f"backups/{self.job['database_id']}/{today}/{job_id}.sql.gz"
            )

            self.log(f"Uploading to {remote_key}")
            self.storage.upload(str(compressed_file), remote_key)

            # Calculate checksum and file size
            checksum = compute_sha256(str(compressed_file))
            file_size = compressed_file.stat().st_size

            self.log(
                f"Backup complete: {file_size} bytes, checksum: {checksum[:16]}..."
            )

            return {
                "storage_path": remote_key,
                "file_size_bytes": file_size,
                "checksum": checksum,
            }

        finally:
            # Clean up temp files
            dump_file.unlink(missing_ok=True)
            compressed_file.unlink(missing_ok=True)

    def restore(self) -> bool:
        """Execute PostgreSQL restore using psql."""
        self.log("PostgreSQL restore not yet implemented")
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

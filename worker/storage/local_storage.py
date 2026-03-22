from pathlib import Path
import shutil
from worker.storage.base import BaseStorage


class LocalStorage(BaseStorage):
    """Local filesystem storage backend."""

    def __init__(self, base_path: str):
        self.base_path = Path(base_path)
        self.base_path.mkdir(parents=True, exist_ok=True)

    def upload(self, local_path: str, remote_key: str) -> str:
        """Upload file to local storage."""
        dest = self.base_path / remote_key
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(local_path, dest)
        return remote_key

    def download(self, remote_key: str, local_path: str) -> str:
        """Download file from local storage."""
        src = self.base_path / remote_key
        if not src.exists():
            raise FileNotFoundError(f"File not found: {remote_key}")
        shutil.copy2(src, local_path)
        return local_path

    def exists(self, remote_key: str) -> bool:
        """Check if file exists in local storage."""
        return (self.base_path / remote_key).exists()

    def get_url(self, remote_key: str) -> str:
        """Get local path reference."""
        return str(self.base_path / remote_key)

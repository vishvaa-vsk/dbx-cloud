from abc import ABC, abstractmethod


class BaseStorage(ABC):
    """Abstract base class for storage backends."""

    @abstractmethod
    def upload(self, local_path: str, remote_key: str) -> str:
        """Upload a file to storage. Returns the remote key."""
        pass

    @abstractmethod
    def download(self, remote_key: str, local_path: str) -> str:
        """Download a file from storage. Returns the local path."""
        pass

    @abstractmethod
    def exists(self, remote_key: str) -> bool:
        """Check if a file exists in storage."""
        pass

    @abstractmethod
    def get_url(self, remote_key: str) -> str:
        """Get a URL or path reference for the file."""
        pass

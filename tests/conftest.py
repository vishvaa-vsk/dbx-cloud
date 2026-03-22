import pytest
from pathlib import Path
from uuid import uuid4
from worker.storage.local_storage import LocalStorage


@pytest.fixture
def temp_dir(tmp_path):
    """Create a temporary directory."""
    return tmp_path


@pytest.fixture
def local_storage(tmp_path):
    """Create a local storage instance with temporary path."""
    return LocalStorage(str(tmp_path / "backups"))


@pytest.fixture
def sample_backup_payload():
    """Create a sample backup job payload."""
    return {
        "job_id": str(uuid4()),
        "database_id": str(uuid4()),
        "db_type": "postgresql",
        "host": "localhost",
        "port": 5432,
        "database_name": "test_db",
        "username": "test_user",
        "password_encrypted": "test_encrypted_password",
        "retry_count": 0,
    }


@pytest.fixture
def sample_text_file(tmp_path):
    """Create a temporary text file for compression tests."""
    file_path = tmp_path / "sample.txt"
    file_path.write_text("This is a test file with some content.\n" * 100)
    return str(file_path)

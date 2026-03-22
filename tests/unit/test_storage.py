import pytest
from pathlib import Path
from worker.storage.local_storage import LocalStorage


def test_upload_creates_file(local_storage, sample_text_file):
    """Verify that upload creates a file in storage."""
    remote_key = "backups/test_db/2024-01-01/backup.sql.gz"

    result = local_storage.upload(sample_text_file, remote_key)

    assert result == remote_key
    assert local_storage.exists(remote_key)


def test_download_retrieves_correct_content(local_storage, sample_text_file):
    """Verify that downloaded file has same content as original."""
    from pathlib import Path
    import tempfile

    remote_key = "test_file.txt"
    local_storage.upload(sample_text_file, remote_key)

    # Download to temp location
    with tempfile.NamedTemporaryFile(delete=False) as tmp:
        local_download_path = tmp.name

    local_storage.download(remote_key, local_download_path)

    # Compare content
    original = Path(sample_text_file).read_text()
    downloaded = Path(local_download_path).read_text()

    assert original == downloaded

    # Cleanup
    Path(local_download_path).unlink()


def test_exists_returns_true_for_uploaded_file(local_storage, sample_text_file):
    """Verify that exists() returns True for uploaded file."""
    remote_key = "test_file.txt"
    local_storage.upload(sample_text_file, remote_key)

    assert local_storage.exists(remote_key) is True


def test_exists_returns_false_for_missing_file(local_storage):
    """Verify that exists() returns False for missing file."""
    assert local_storage.exists("nonexistent_file.txt") is False


def test_upload_creates_subdirectories(local_storage, sample_text_file):
    """Verify that upload creates nested subdirectories."""
    remote_key = "deep/nested/path/to/backup.sql.gz"

    local_storage.upload(sample_text_file, remote_key)

    assert local_storage.exists(remote_key)


def test_get_url_returns_valid_path(local_storage, sample_text_file):
    """Verify that get_url returns a valid path."""
    remote_key = "test_file.txt"
    local_storage.upload(sample_text_file, remote_key)

    url = local_storage.get_url(remote_key)
    assert Path(url).exists()


def test_upload_overwrites_existing_file(local_storage, tmp_path):
    """Verify that uploading same key overwrites previous file."""
    remote_key = "test_file.txt"

    file1 = tmp_path / "file1.txt"
    file1.write_text("Content 1")
    local_storage.upload(str(file1), remote_key)

    file2 = tmp_path / "file2.txt"
    file2.write_text("Content 2 - Different")
    local_storage.upload(str(file2), remote_key)

    # Download and verify content
    import tempfile

    with tempfile.NamedTemporaryFile(delete=False) as tmp:
        download_path = tmp.name

    local_storage.download(remote_key, download_path)
    content = Path(download_path).read_text()

    assert content == "Content 2 - Different"

    # Cleanup
    Path(download_path).unlink()

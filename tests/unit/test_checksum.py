import pytest
from worker.utils.checksum import compute_sha256, verify_checksum


def test_compute_returns_64_char_hex(sample_text_file):
    """Verify that checksum is 64-character hex string."""
    checksum = compute_sha256(sample_text_file)

    assert len(checksum) == 64
    assert all(c in "0123456789abcdef" for c in checksum)


def test_same_file_same_checksum(sample_text_file):
    """Verify that same file always produces same checksum."""
    checksum1 = compute_sha256(sample_text_file)
    checksum2 = compute_sha256(sample_text_file)

    assert checksum1 == checksum2


def test_different_files_different_checksum(sample_text_file, tmp_path):
    """Verify that different files produce different checksums."""
    other_file = tmp_path / "other.txt"
    other_file.write_text("Different content")

    checksum1 = compute_sha256(sample_text_file)
    checksum2 = compute_sha256(str(other_file))

    assert checksum1 != checksum2


def test_verify_correct_checksum_passes(sample_text_file):
    """Verify that correct checksum passes verification."""
    checksum = compute_sha256(sample_text_file)
    assert verify_checksum(sample_text_file, checksum) is True


def test_verify_correct_checksum_case_insensitive(sample_text_file):
    """Verify that checksum verification is case-insensitive."""
    checksum = compute_sha256(sample_text_file)
    checksum_upper = checksum.upper()

    assert verify_checksum(sample_text_file, checksum_upper) is True


def test_verify_wrong_checksum_raises(sample_text_file):
    """Verify that incorrect checksum raises ValueError."""
    wrong_checksum = "0" * 64

    with pytest.raises(ValueError) as exc_info:
        verify_checksum(sample_text_file, wrong_checksum)

    assert "Checksum mismatch" in str(exc_info.value)


def test_verify_nonexistent_file_raises(tmp_path):
    """Verify that checking non-existent file raises error."""
    with pytest.raises(FileNotFoundError):
        compute_sha256("/nonexistent/file.txt")

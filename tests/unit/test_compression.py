import pytest
from pathlib import Path
from worker.utils.compression import compress_file, decompress_file


def test_compress_creates_gz_file(sample_text_file, tmp_path):
    """Verify that compress_file creates a .gz file."""
    compressed = tmp_path / "sample.txt.gz"
    result = compress_file(sample_text_file, str(compressed))

    assert Path(result).exists()
    assert str(compressed) == result
    assert compressed.suffix == ".gz"


def test_compressed_file_is_smaller(sample_text_file, tmp_path):
    """Verify that compressed file is significantly smaller."""
    original_size = Path(sample_text_file).stat().st_size
    compressed = tmp_path / "sample.txt.gz"

    compress_file(sample_text_file, str(compressed))
    compressed_size = compressed.stat().st_size

    # Compression should reduce size significantly for text
    assert compressed_size < original_size
    assert compressed_size < original_size * 0.5  # At least 50% compression


def test_decompress_recovers_original(sample_text_file, tmp_path):
    """Verify that decompress recovers the original file content."""
    compressed = tmp_path / "sample.txt.gz"
    decompressed = tmp_path / "recovered.txt"

    # Compress
    compress_file(sample_text_file, str(compressed))

    # Decompress
    decompress_file(str(compressed), str(decompressed))

    # Compare content
    original_content = Path(sample_text_file).read_text()
    recovered_content = decompressed.read_text()

    assert original_content == recovered_content


def test_compress_nonexistent_file_raises(tmp_path):
    """Verify that compressing non-existent file raises error."""
    with pytest.raises(FileNotFoundError):
        compress_file("/nonexistent/file.txt", str(tmp_path / "output.gz"))


def test_decompress_nonexistent_file_raises(tmp_path):
    """Verify that decompressing non-existent file raises error."""
    with pytest.raises(FileNotFoundError):
        decompress_file("/nonexistent/file.gz", str(tmp_path / "output.txt"))

import hashlib
from pathlib import Path


def compute_sha256(file_path: str) -> str:
    """Compute SHA-256 checksum of a file."""
    file_path = Path(file_path)
    sha256_hash = hashlib.sha256()

    with open(file_path, "rb") as f:
        for chunk in iter(lambda: f.read(8192), b""):
            sha256_hash.update(chunk)

    return sha256_hash.hexdigest()


def verify_checksum(file_path: str, expected: str) -> bool:
    """Verify a file's checksum against expected value."""
    actual = compute_sha256(file_path)
    if actual.lower() != expected.lower():
        raise ValueError(
            f"Checksum mismatch: expected {expected}, got {actual}"
        )
    return True

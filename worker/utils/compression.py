import gzip
import shutil
from pathlib import Path


def compress_file(source_path: str, dest_path: str) -> str:
    """Compress a file using gzip."""
    source = Path(source_path)
    dest = Path(dest_path)

    with open(source, "rb") as f_in:
        with gzip.open(dest, "wb") as f_out:
            shutil.copyfileobj(f_in, f_out)

    return str(dest)


def decompress_file(source_path: str, dest_path: str) -> str:
    """Decompress a gzip file."""
    source = Path(source_path)
    dest = Path(dest_path)

    with gzip.open(source, "rb") as f_in:
        with open(dest, "wb") as f_out:
            shutil.copyfileobj(f_in, f_out)

    return str(dest)

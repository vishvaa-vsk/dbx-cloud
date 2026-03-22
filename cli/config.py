import os
from dotenv import load_dotenv

load_dotenv()


def get_api_url() -> str:
    """Get API base URL from environment or default."""
    return os.getenv("DBX_API_URL", "http://localhost:8000")

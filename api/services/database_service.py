from cryptography.fernet import Fernet
from api.config import get_settings
import logging

logger = logging.getLogger(__name__)


def encrypt_password(password: str) -> str:
    """Encrypt a password using Fernet symmetric encryption."""
    settings = get_settings()
    if not settings.fernet_key:
        logger.warning("FERNET_KEY not set, password will not be encrypted")
        return password

    try:
        cipher = Fernet(settings.fernet_key.encode())
        encrypted = cipher.encrypt(password.encode()).decode()
        return encrypted
    except Exception as e:
        logger.error(f"Password encryption failed: {e}")
        raise


def decrypt_password(encrypted: str) -> str:
    """Decrypt a password using Fernet symmetric encryption."""
    settings = get_settings()
    if not settings.fernet_key:
        logger.warning("FERNET_KEY not set, returning encrypted value as-is")
        return encrypted

    try:
        cipher = Fernet(settings.fernet_key.encode())
        decrypted = cipher.decrypt(encrypted.encode()).decode()
        return decrypted
    except Exception as e:
        logger.error(f"Password decryption failed: {e}")
        raise

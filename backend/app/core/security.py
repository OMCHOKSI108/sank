from cryptography.fernet import Fernet
from passlib.context import CryptContext

from app.core.config import settings

password_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def _fernet() -> Fernet:
    key = settings.integration_encryption_key.strip()
    if not key:
        raise RuntimeError("INTEGRATION_ENCRYPTION_KEY is not configured.")
    return Fernet(key.encode("utf-8"))


def encrypt_secret(value: str) -> str:
    """Encrypt an OAuth token/secret using Fernet symmetric encryption."""
    return _fernet().encrypt(value.encode("utf-8")).decode("utf-8")


def decrypt_secret(token: str) -> str:
    """Decrypt a Fernet-encrypted OAuth token/secret."""
    return _fernet().decrypt(token.encode("utf-8")).decode("utf-8")

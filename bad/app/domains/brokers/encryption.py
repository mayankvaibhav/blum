import base64
import hashlib

from cryptography.fernet import Fernet, InvalidToken
from fastapi import status

from app.core.config import get_settings
from app.core.exceptions import AppException


def _get_fernet() -> Fernet:
    """Derive a 32-byte Fernet key from application SECRET_KEY."""
    secret = get_settings().SECRET_KEY.get_secret_value().encode("utf-8")
    digest = hashlib.sha256(secret).digest()
    return Fernet(base64.urlsafe_b64encode(digest))


def encrypt_secret(plaintext: str) -> str:
    """Encrypt sensitive broker credentials at rest."""
    return _get_fernet().encrypt(plaintext.encode("utf-8")).decode("utf-8")


def decrypt_secret(ciphertext: str) -> str:
    """Decrypt stored broker credentials for runtime execution only."""
    try:
        return _get_fernet().decrypt(ciphertext.encode("utf-8")).decode("utf-8")
    except InvalidToken as exc:
        raise AppException(
            code="CREDENTIAL_DECRYPTION_FAILED",
            message="Unable to decrypt broker credentials",
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        ) from exc

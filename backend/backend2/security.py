import base64
import hashlib
import os

from cryptography.fernet import Fernet, InvalidToken
from werkzeug.security import check_password_hash, generate_password_hash


def hash_password(plain_password: str) -> str:
    if not plain_password or len(plain_password) < 4:
        raise ValueError("Password must be at least 4 characters long.")
    return generate_password_hash(plain_password)


def verify_password(plain_password: str, password_hash: str) -> bool:
    if not plain_password or not password_hash:
        return False
    return check_password_hash(password_hash, plain_password)


def _get_fernet() -> Fernet:
    raw_secret = (
        os.getenv("FIN_ENCRYPTION_KEY")
        or os.getenv("FLASK_SECRET_KEY")
        or os.getenv("DATABASE_URL")
        or "fin-local-dev-encryption-seed"
    )
    digest = hashlib.sha256(raw_secret.encode("utf-8")).digest()
    fernet_key = base64.urlsafe_b64encode(digest)
    return Fernet(fernet_key)


def encrypt_text(plaintext: str) -> str:
    cleaned = (plaintext or "").strip()
    if not cleaned:
        return ""
    token = _get_fernet().encrypt(cleaned.encode("utf-8"))
    return token.decode("utf-8")


def decrypt_text(ciphertext: str) -> str:
    cleaned = (ciphertext or "").strip()
    if not cleaned:
        return ""
    try:
        raw = _get_fernet().decrypt(cleaned.encode("utf-8"))
        return raw.decode("utf-8")
    except (InvalidToken, ValueError):
        return ""


def mask_account_number(account_number: str) -> str:
    digits = "".join(ch for ch in (account_number or "") if ch.isalnum())
    if not digits:
        return ""
    if len(digits) <= 4:
        return f"•••• {digits}"
    return f"•••• {digits[-4:]}"
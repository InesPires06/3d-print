import base64
import hashlib
import hmac
import json
import os
import time
from typing import Optional

# Em ambiente local/desktop pode vir de variável de ambiente; tem fallback para desenvolvimento
SECRET_KEY = os.getenv("PRINTFORGE_SECRET_KEY", "dev-only-change-in-production-key")
TOKEN_TTL_SECONDS = 60 * 60 * 12  # 12 horas


def hash_password(password: str) -> str:
    """Gera um hash seguro com salt aleatório usando PBKDF2-HMAC-SHA256."""
    salt = os.urandom(16)
    dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, 120_000)
    return f"{base64.urlsafe_b64encode(salt).decode()}${base64.urlsafe_b64encode(dk).decode()}"


def verify_password(password: str, stored_hash: str) -> bool:
    """Compara a password em texto simples com o hash guardado de forma segura."""
    try:
        salt_b64, dk_b64 = stored_hash.split("$", 1)
        salt = base64.urlsafe_b64decode(salt_b64.encode())
        expected_dk = base64.urlsafe_b64decode(dk_b64.encode())
    except ValueError:
        return False

    actual_dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, 120_000)
    return hmac.compare_digest(actual_dk, expected_dk)


def create_access_token(user_id: int, role: str) -> str:
    """Cria um token codificado em base64url e assinado com HMAC-SHA256."""
    payload = {
        "sub": user_id,
        "role": role,
        "exp": int(time.time()) + TOKEN_TTL_SECONDS,
    }
    payload_bytes = json.dumps(payload, separators=(",", ":")).encode("utf-8")
    payload_b64 = base64.urlsafe_b64encode(payload_bytes).decode("ascii")
    signature = hmac.new(
        SECRET_KEY.encode("utf-8"),
        payload_b64.encode("ascii"),
        hashlib.sha256,
    ).digest()
    sig_b64 = base64.urlsafe_b64encode(signature).decode("ascii")
    return f"{payload_b64}.{sig_b64}"


def decode_access_token(token: str) -> Optional[dict]:
    """Valida a assinatura e a validade temporal do token."""
    try:
        payload_b64, sig_b64 = token.split(".", 1)
        expected_sig = hmac.new(
            SECRET_KEY.encode("utf-8"),
            payload_b64.encode("ascii"),
            hashlib.sha256,
        ).digest()
        actual_sig = base64.urlsafe_b64decode(sig_b64.encode("ascii"))
        if not hmac.compare_digest(actual_sig, expected_sig):
            return None

        payload_bytes = base64.urlsafe_b64decode(payload_b64.encode("ascii"))
        payload = json.loads(payload_bytes.decode("utf-8"))
        if int(payload.get("exp", 0)) < int(time.time()):
            return None
        return payload
    except Exception:
        return None
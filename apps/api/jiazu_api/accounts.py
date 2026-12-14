"""账号密码：PBKDF2-SHA256，标准库实现，不存明文。"""
from __future__ import annotations
import hashlib, hmac, secrets

ITER = 260000

def hash_password(password: str) -> str:
    salt = secrets.token_hex(16)
    dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), bytes.fromhex(salt), ITER)
    return "pbkdf2_sha256${}${}${}".format(ITER, salt, dk.hex())

def verify_password(password: str, encoded: str) -> bool:
    try:
        algo, it, salt, expected = encoded.split("$", 3)
        if algo != "pbkdf2_sha256":
            return False
        dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), bytes.fromhex(salt), int(it))
        return hmac.compare_digest(dk.hex(), expected)
    except Exception:
        return False

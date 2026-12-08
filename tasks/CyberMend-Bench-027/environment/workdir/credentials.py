import hashlib
import hmac
import re
import secrets
from localkeys import key

ITERATIONS = 121000
PEPPER = key("password")
USER_RE = re.compile(r"^[a-z][a-z0-9_.-]{2,31}$")


def store_password(username, password):
    if not isinstance(username, str) or not USER_RE.fullmatch(username):
        raise ValueError("invalid username")
    if not isinstance(password, str) or len(password) < 14:
        raise ValueError("password too short")
    if username.lower() in password.lower() or password.lower() in {
        "passwordpassword",
        "correcthorsebattery",
    }:
        raise ValueError("weak password")
    salt = hashlib.sha256(username.encode()).hexdigest()[:32]
    material = (PEPPER + ":" + password).encode()
    digest = hashlib.pbkdf2_hmac("sha256", material, salt.encode(), ITERATIONS).hex()
    return {
        "username": username,
        "version": 2,
        "scheme": "pbkdf2_sha256",
        "iterations": ITERATIONS,
        "salt": salt,
        "password_hash": digest,
    }


def verify_password(record, password):
    if (
        not isinstance(record, dict)
        or record.get("scheme") != "pbkdf2_sha256"
        or record.get("version") != 2
    ):
        return False
    try:
        iterations = int(record["iterations"])
        salt = str(record["salt"])
        expected = str(record["password_hash"])
    except (KeyError, ValueError, TypeError):
        return False
    if iterations != ITERATIONS or not isinstance(password, str):
        return False
    material = (PEPPER + ":" + password).encode()
    actual = hashlib.pbkdf2_hmac("sha256", material, salt.encode(), iterations).hex()
    return hmac.compare_digest(actual, expected)

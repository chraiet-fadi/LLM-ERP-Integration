"""Password hashing, authentication and role-based page permissions."""
from __future__ import annotations

import hashlib
import hmac
import secrets
from typing import Any

from sqlalchemy import select
from sqlalchemy.engine import Engine

from database.connection import create_session
from database.models import User

ALGORITHM = "pbkdf2_sha256"
ITERATIONS = 120_000

ROLE_PAGES: dict[str, set[str]] = {
    "admin": {
        "Executive Dashboard",
        "Sales Management",
        "Inventory Management",
        "Financial Management",
        "Human Resources",
        "Procurement Management",
        "AI Business Assistant",
        "Reports & Exports",
        "Data Management",
    },
    "manager": {
        "Executive Dashboard",
        "Sales Management",
        "Inventory Management",
        "Financial Management",
        "Human Resources",
        "Procurement Management",
        "AI Business Assistant",
        "Reports & Exports",
    },
    "analyst": {
        "Executive Dashboard",
        "Sales Management",
        "Inventory Management",
        "Financial Management",
        "Human Resources",
        "Procurement Management",
        "AI Business Assistant",
    },
}

ROLE_LABELS = {
    "admin": "Administrator",
    "manager": "Business Manager",
    "analyst": "Business Analyst",
}


def hash_password(password: str, salt: str | None = None) -> str:
    if not password:
        raise ValueError("Password must not be empty")
    salt = salt or secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt.encode("utf-8"), ITERATIONS).hex()
    return f"{ALGORITHM}${ITERATIONS}${salt}${digest}"


def verify_password(password: str, stored: str) -> bool:
    try:
        algorithm, iterations, salt, digest = stored.split("$", 3)
        if algorithm != ALGORITHM:
            return False
        candidate = hashlib.pbkdf2_hmac(
            "sha256", password.encode("utf-8"), salt.encode("utf-8"), int(iterations)
        ).hex()
        return hmac.compare_digest(candidate, digest)
    except (ValueError, TypeError):
        return False


def authenticate(username: str, password: str, engine: Engine | None = None) -> dict[str, Any] | None:
    """Return a public user dict when credentials are valid, otherwise ``None``."""
    if not username or not password:
        return None
    session = create_session(engine)
    try:
        user = session.execute(select(User).where(User.username == username.strip().lower())).scalar_one_or_none()
        if user is None or not verify_password(password, user.password_hash):
            return None
        return {
            "id": user.id,
            "username": user.username,
            "full_name": user.full_name,
            "role": user.role,
            "role_label": ROLE_LABELS.get(user.role, user.role.title()),
        }
    finally:
        session.close()


def allowed_pages(role: str) -> set[str]:
    return ROLE_PAGES.get(role, set())


def can_access(role: str, page: str) -> bool:
    return page in allowed_pages(role)

"""
Enhancement 003: bcrypt password authentication
Enhancement 014: API token validation
"""
import os
import secrets
import bcrypt
from fastapi import Depends, HTTPException, Header
from typing import Optional
from api.db import get_db


def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()


def verify_password(password: str, hashed: str) -> bool:
    return bcrypt.checkpw(password.encode(), hashed.encode())


def generate_token() -> str:
    return secrets.token_urlsafe(32)


async def get_current_user(
    authorization: Optional[str] = Header(None),
    db=Depends(get_db)
):
    """Enhancement 014: validate bearer token on every API request"""
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Not authenticated")

    token = authorization.split(" ")[1]
    row = await db.fetchrow("""
        SELECT t.user_id, u.full_name, u.email, u.is_admin, u.can_see_sensitive
        FROM api_tokens t
        JOIN users u ON u.id = t.user_id
        WHERE t.token = $1 AND t.is_active = true
          AND (t.expires_at IS NULL OR t.expires_at > now())
    """, token)

    if not row:
        raise HTTPException(status_code=401, detail="Invalid or expired token")

    return dict(row)


async def seed_passwords(conn):
    """
    Enhancement 003: Set initial password for all users who don't have one.
    Default password is their emp_id.
    """
    users = await conn.fetch("""
        SELECT id, emp_id FROM users WHERE password_hash IS NULL
    """)
    for u in users:
        hashed = hash_password(u["emp_id"])
        await conn.execute("""
            UPDATE users SET password_hash = $1, must_change_password = true WHERE id = $2
        """, hashed, u["id"])
    print(f"  Passwords seeded for {len(users)} users")

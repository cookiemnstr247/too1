"""
Enhancement 003: Login, logout, password change endpoints
Enhancement 014: Token issuance
"""
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from api.db import get_db
from api.auth import verify_password, hash_password, generate_token

router = APIRouter()


class LoginRequest(BaseModel):
    email: str
    password: str


class PasswordChange(BaseModel):
    user_id: int
    current_password: str
    new_password: str


class AdminPasswordReset(BaseModel):
    target_user_id: int
    admin_user_id: int


@router.post("/login")
async def login(payload: LoginRequest, db=Depends(get_db)):
    user = await db.fetchrow("""
        SELECT id, emp_id, full_name, email, team, org_area,
               is_admin, can_see_sensitive, password_hash, must_change_password
        FROM users WHERE email = $1 AND is_active = true
    """, payload.email.lower())

    if not user:
        raise HTTPException(status_code=401, detail="Invalid email or password")

    # If no password set yet, seed it first
    if not user["password_hash"]:
        from api.auth import hash_password
        hashed = hash_password(user["emp_id"])
        await db.execute("""
            UPDATE users SET password_hash = $1, must_change_password = true WHERE id = $2
        """, hashed, user["id"])
        stored_hash = hashed
    else:
        stored_hash = user["password_hash"]

    if not verify_password(payload.password, stored_hash):
        raise HTTPException(status_code=401, detail="Invalid email or password")

    # Issue token
    token = generate_token()
    await db.execute("""
        INSERT INTO api_tokens (user_id, token) VALUES ($1, $2)
    """, user["id"], token)

    return {
        "token": token,
        "user": {
            "id": user["id"],
            "full_name": user["full_name"],
            "email": user["email"],
            "team": user["team"],
            "org_area": user["org_area"],
            "is_admin": user["is_admin"],
            "can_see_sensitive": user["can_see_sensitive"],
            "must_change_password": user["must_change_password"],
        }
    }


@router.post("/logout")
async def logout(token: str, db=Depends(get_db)):
    await db.execute("""
        UPDATE api_tokens SET is_active = false WHERE token = $1
    """, token)
    return {"logged_out": True}


@router.post("/change-password")
async def change_password(payload: PasswordChange, db=Depends(get_db)):
    user = await db.fetchrow("""
        SELECT id, password_hash FROM users WHERE id = $1
    """, payload.user_id)

    if not user or not verify_password(payload.current_password, user["password_hash"]):
        raise HTTPException(status_code=401, detail="Current password incorrect")

    new_hash = hash_password(payload.new_password)
    await db.execute("""
        UPDATE users SET password_hash = $1, must_change_password = false WHERE id = $2
    """, new_hash, payload.user_id)

    return {"changed": True}


@router.post("/admin/reset-password")
async def admin_reset_password(payload: AdminPasswordReset, db=Depends(get_db)):
    # Verify requester is admin
    admin = await db.fetchrow("""
        SELECT id FROM users WHERE id = $1 AND is_admin = true
    """, payload.admin_user_id)

    if not admin:
        raise HTTPException(status_code=403, detail="Admin access required")

    # Get target user emp_id for default password
    target = await db.fetchrow("""
        SELECT emp_id FROM users WHERE id = $1
    """, payload.target_user_id)

    if not target:
        raise HTTPException(status_code=404, detail="User not found")

    new_hash = hash_password(target["emp_id"])
    await db.execute("""
        UPDATE users SET password_hash = $1, must_change_password = true WHERE id = $2
    """, new_hash, payload.target_user_id)

    return {"reset": True, "message": "Password reset to employee ID"}

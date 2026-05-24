from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from typing import Optional
from api.db import get_db

router = APIRouter()


class AssignmentCreate(BaseModel):
    stakeholder_id: int
    auditor_id: int
    assignment_reason: Optional[str] = None


class BulkAssignment(BaseModel):
    manager_emp_id: str
    auditor_id: int
    include_subtree: bool = False
    assignment_reason: Optional[str] = None


class UserUpdate(BaseModel):
    target_user_id: int
    admin_user_id: int
    is_admin: Optional[bool] = None
    can_see_sensitive: Optional[bool] = None


@router.get("/auditors")
async def list_auditors(db=Depends(get_db)):
    rows = await db.fetch("""
        SELECT id, full_name, email, team, is_admin, can_see_sensitive
        FROM users WHERE is_active = true ORDER BY full_name
    """)
    return [dict(r) for r in rows]


@router.get("/auditor/lookup")
async def lookup_auditor(email: str, db=Depends(get_db)):
    row = await db.fetchrow("""
        SELECT id, emp_id, full_name, email, team, org_area,
               is_admin, can_see_sensitive
        FROM users WHERE email = $1 AND is_active = true
    """, email)
    if not row:
        raise HTTPException(status_code=404, detail="User not found")
    return dict(row)


@router.post("/")
async def create_assignment(payload: AssignmentCreate, db=Depends(get_db)):
    await db.execute("""
        UPDATE assignments SET is_active = false, ended_at = now()
        WHERE stakeholder_id = $1 AND is_active = true
    """, payload.stakeholder_id)

    assignment_id = await db.fetchval("""
        INSERT INTO assignments (stakeholder_id, auditor_id, assignment_reason)
        VALUES ($1, $2, $3) RETURNING id
    """, payload.stakeholder_id, payload.auditor_id, payload.assignment_reason)

    # Enhancement 008: audit log
    await db.execute("""
        INSERT INTO audit_log (table_name, record_id, action, changed_by, new_value)
        VALUES ('assignments', $1, 'insert', $2, $3::jsonb)
    """, assignment_id, payload.auditor_id,
        f'{{"stakeholder_id": {payload.stakeholder_id}, "auditor_id": {payload.auditor_id}}}')

    return {"id": assignment_id}


@router.post("/bulk")
async def bulk_assign(payload: BulkAssignment, db=Depends(get_db)):
    """Enhancement 004: bulk hierarchical assignment"""
    if payload.include_subtree:
        stakeholders = await db.fetch("""
            WITH RECURSIVE subtree AS (
                SELECT id, emp_id FROM stakeholders
                WHERE emp_id = $1 AND is_active = true
                UNION ALL
                SELECT s.id, s.emp_id FROM stakeholders s
                JOIN subtree t ON s.manager_emp_id = t.emp_id
                WHERE s.is_active = true
            )
            SELECT id FROM subtree
        """, payload.manager_emp_id)
    else:
        stakeholders = await db.fetch("""
            SELECT id FROM stakeholders
            WHERE manager_emp_id = $1 AND is_active = true
        """, payload.manager_emp_id)
        manager = await db.fetchrow("""
            SELECT id FROM stakeholders WHERE emp_id = $1 AND is_active = true
        """, payload.manager_emp_id)
        if manager:
            stakeholders = list(stakeholders) + [manager]

    count = 0
    for s in stakeholders:
        await db.execute("""
            UPDATE assignments SET is_active = false, ended_at = now()
            WHERE stakeholder_id = $1 AND is_active = true
        """, s["id"])
        await db.execute("""
            INSERT INTO assignments (stakeholder_id, auditor_id, assignment_reason)
            VALUES ($1, $2, $3)
        """, s["id"], payload.auditor_id, payload.assignment_reason)
        count += 1

    return {"assigned": count}


@router.put("/user-flags")
async def update_user_flags(payload: UserUpdate, db=Depends(get_db)):
    """Enhancement 010: admin sets user flags"""
    admin = await db.fetchrow("""
        SELECT id FROM users WHERE id = $1 AND is_admin = true
    """, payload.admin_user_id)
    if not admin:
        raise HTTPException(status_code=403, detail="Admin access required")

    if payload.is_admin is not None:
        await db.execute("""
            UPDATE users SET is_admin = $1 WHERE id = $2
        """, payload.is_admin, payload.target_user_id)

    if payload.can_see_sensitive is not None:
        await db.execute("""
            UPDATE users SET can_see_sensitive = $1 WHERE id = $2
        """, payload.can_see_sensitive, payload.target_user_id)

    # Enhancement 008: audit log
    await db.execute("""
        INSERT INTO audit_log (table_name, record_id, action, changed_by, new_value)
        VALUES ('users', $1, 'update', $2, $3::jsonb)
    """, payload.target_user_id, payload.admin_user_id,
        f'{{"is_admin": {str(payload.is_admin).lower()}, "can_see_sensitive": {str(payload.can_see_sensitive).lower()}}}')

    return {"updated": True}


@router.get("/auditor/{auditor_id}")
async def get_auditor_assignments(auditor_id: int, db=Depends(get_db)):
    rows = await db.fetch("""
        SELECT s.id, s.full_name, s.email, s.department, s.org_level, a.assigned_at
        FROM assignments a
        JOIN stakeholders s ON s.id = a.stakeholder_id
        WHERE a.auditor_id = $1 AND a.is_active = true
        ORDER BY s.org_level, s.full_name
    """, auditor_id)
    return [dict(r) for r in rows]

from fastapi import APIRouter, Depends
from api.db import get_db

router = APIRouter()


@router.get("/")
async def list_org_changes(reviewed: bool = False, db=Depends(get_db)):
    rows = await db.fetch("""
        SELECT oc.id, oc.emp_id, oc.change_type, oc.field_changed,
               oc.old_value, oc.new_value, oc.reviewed, oc.created_at,
               s.full_name
        FROM org_changes oc
        LEFT JOIN stakeholders s ON s.emp_id = oc.emp_id
        WHERE oc.reviewed = $1
        ORDER BY oc.created_at DESC
        LIMIT 200
    """, reviewed)
    return [dict(r) for r in rows]


@router.post("/{change_id}/review")
async def mark_reviewed(change_id: int, reviewed_by: int, db=Depends(get_db)):
    await db.execute("""
        UPDATE org_changes
        SET reviewed = true, reviewed_by = $1, reviewed_at = now()
        WHERE id = $2
    """, reviewed_by, change_id)
    return {"reviewed": change_id}

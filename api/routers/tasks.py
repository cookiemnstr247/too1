from fastapi import APIRouter, Depends
from api.db import get_db

router = APIRouter()


@router.get("/{auditor_id}")
async def get_my_tasks(auditor_id: int, db=Depends(get_db)):
    rows = await db.fetch("""
        SELECT t.id, t.description, t.status, t.due_date, t.source_type, t.created_at,
               s.full_name AS stakeholder_name
        FROM tasks t
        LEFT JOIN stakeholders s ON s.id = t.stakeholder_id
        WHERE t.assigned_to = $1 AND t.status = 'open'
        ORDER BY t.created_at DESC
    """, auditor_id)
    return [dict(r) for r in rows]


@router.post("/{task_id}/done")
async def complete_task(task_id: int, db=Depends(get_db)):
    await db.execute("""
        UPDATE tasks SET status = 'done', updated_at = now() WHERE id = $1
    """, task_id)
    return {"done": task_id}


@router.post("/{task_id}/dismiss")
async def dismiss_task(task_id: int, db=Depends(get_db)):
    await db.execute("""
        UPDATE tasks SET status = 'dismissed', updated_at = now() WHERE id = $1
    """, task_id)
    return {"dismissed": task_id}

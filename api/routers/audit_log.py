from fastapi import APIRouter, Depends
from api.db import get_db

router = APIRouter()


@router.get("/")
async def get_audit_log(
    table_name: str = None,
    action: str = None,
    limit: int = 200,
    db=Depends(get_db)
):
    query = """
        SELECT al.id, al.table_name, al.record_id, al.action,
               u.full_name AS changed_by, al.old_value, al.new_value,
               al.changed_at
        FROM audit_log al
        LEFT JOIN users u ON u.id = al.changed_by
        WHERE 1=1
    """
    params = []

    if table_name:
        params.append(table_name)
        query += f" AND al.table_name = ${len(params)}"
    if action:
        params.append(action)
        query += f" AND al.action = ${len(params)}"

    params.append(limit)
    query += f" ORDER BY al.changed_at DESC LIMIT ${len(params)}"

    rows = await db.fetch(query, *params)
    return [dict(r) for r in rows]

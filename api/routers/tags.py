from fastapi import APIRouter, Depends
from pydantic import BaseModel
from api.db import get_db

router = APIRouter()


class TagAdd(BaseModel):
    stakeholder_id: int
    label: str
    added_by: int


@router.get("/")
async def list_tags(db=Depends(get_db)):
    rows = await db.fetch("SELECT id, label FROM tags ORDER BY label")
    return [dict(r) for r in rows]


@router.post("/")
async def add_tag(payload: TagAdd, db=Depends(get_db)):
    tag_id = await db.fetchval("""
        INSERT INTO tags (label, created_by) VALUES ($1, $2)
        ON CONFLICT (label) DO UPDATE SET label = EXCLUDED.label
        RETURNING id
    """, payload.label, payload.added_by)

    await db.execute("""
        INSERT INTO stakeholder_tags (stakeholder_id, tag_id, added_by)
        VALUES ($1, $2, $3) ON CONFLICT DO NOTHING
    """, payload.stakeholder_id, tag_id, payload.added_by)

    return {"tag_id": tag_id}


@router.delete("/{stakeholder_id}/{tag_id}")
async def remove_tag(stakeholder_id: int, tag_id: int, db=Depends(get_db)):
    await db.execute("""
        DELETE FROM stakeholder_tags WHERE stakeholder_id = $1 AND tag_id = $2
    """, stakeholder_id, tag_id)
    return {"removed": True}

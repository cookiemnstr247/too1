from fastapi import FastAPI
from api.routers import (stakeholders, interactions, assignments, tags,
                          org_changes, coverage, tasks)
from api.routers import auth as auth_router
from api.routers import audit_log
from api.db import create_pool, close_pool

app = FastAPI(title="Audit CRM API")


@app.on_event("startup")
async def startup():
    await create_pool()


@app.on_event("shutdown")
async def shutdown():
    await close_pool()


app.include_router(auth_router.router, prefix="/auth", tags=["auth"])
app.include_router(stakeholders.router, prefix="/stakeholders", tags=["stakeholders"])
app.include_router(interactions.router, prefix="/interactions", tags=["interactions"])
app.include_router(assignments.router, prefix="/assignments", tags=["assignments"])
app.include_router(tags.router, prefix="/tags", tags=["tags"])
app.include_router(org_changes.router, prefix="/org-changes", tags=["org_changes"])
app.include_router(coverage.router, prefix="/coverage", tags=["coverage"])
app.include_router(tasks.router, prefix="/tasks", tags=["tasks"])
app.include_router(audit_log.router, prefix="/audit-log", tags=["audit_log"])


@app.get("/health")
async def health():
    return {"status": "ok"}

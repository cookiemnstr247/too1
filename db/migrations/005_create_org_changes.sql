CREATE TABLE IF NOT EXISTS org_changes (
    id              SERIAL PRIMARY KEY,
    snapshot_id     INTEGER REFERENCES org_snapshots(id),
    emp_id          TEXT NOT NULL,
    change_type     TEXT NOT NULL, -- 'new_hire', 'departure', 'role_change', 'manager_change', 'dept_change'
    field_changed   TEXT,
    old_value       TEXT,
    new_value       TEXT,
    reviewed        BOOLEAN DEFAULT false,
    reviewed_by     INTEGER REFERENCES users(id),
    reviewed_at     TIMESTAMPTZ,
    created_at      TIMESTAMPTZ DEFAULT now()
);

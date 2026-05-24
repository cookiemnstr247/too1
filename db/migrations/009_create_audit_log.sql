CREATE TABLE IF NOT EXISTS audit_log (
    id              SERIAL PRIMARY KEY,
    table_name      TEXT NOT NULL,
    record_id       INTEGER,
    action          TEXT NOT NULL, -- 'insert', 'update', 'delete'
    changed_by      INTEGER REFERENCES users(id),
    old_value       JSONB,
    new_value       JSONB,
    changed_at      TIMESTAMPTZ DEFAULT now()
);

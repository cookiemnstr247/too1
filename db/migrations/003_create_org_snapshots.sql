CREATE TABLE IF NOT EXISTS org_snapshots (
    id              SERIAL PRIMARY KEY,
    snapshot_date   DATE NOT NULL UNIQUE,
    filename        TEXT NOT NULL,
    total_records   INTEGER,
    status          TEXT DEFAULT 'complete',
    loaded_at       TIMESTAMPTZ DEFAULT now()
);

CREATE TABLE IF NOT EXISTS org_snapshot_records (
    id              SERIAL PRIMARY KEY,
    snapshot_id     INTEGER REFERENCES org_snapshots(id),
    emp_id          TEXT NOT NULL,
    full_name       TEXT,
    email           TEXT,
    department      TEXT,
    team            TEXT,
    org_area        TEXT,
    org_level       INTEGER,
    manager_emp_id  TEXT
);

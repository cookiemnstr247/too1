CREATE TABLE IF NOT EXISTS stakeholders (
    id              SERIAL PRIMARY KEY,
    emp_id          TEXT UNIQUE NOT NULL,
    full_name       TEXT NOT NULL,
    email           TEXT UNIQUE NOT NULL,
    department      TEXT,
    team            TEXT,
    org_area        TEXT,
    org_level       INTEGER,
    manager_emp_id  TEXT,
    is_active       BOOLEAN DEFAULT true,
    created_at      TIMESTAMPTZ DEFAULT now(),
    updated_at      TIMESTAMPTZ DEFAULT now()
);

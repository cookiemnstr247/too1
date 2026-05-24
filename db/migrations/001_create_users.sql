CREATE TABLE IF NOT EXISTS users (
    id              SERIAL PRIMARY KEY,
    emp_id          TEXT UNIQUE NOT NULL,
    full_name       TEXT NOT NULL,
    email           TEXT UNIQUE NOT NULL,
    department      TEXT,
    team            TEXT,
    org_area        TEXT,
    is_active       BOOLEAN DEFAULT true,
    is_admin        BOOLEAN DEFAULT false,
    created_at      TIMESTAMPTZ DEFAULT now(),
    updated_at      TIMESTAMPTZ DEFAULT now()
);

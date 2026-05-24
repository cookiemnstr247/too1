# Setup Guide — Mac + VSCode

## What you need installed first

1. **Python 3.11+** — check with `python3 --version` in terminal
   - If not installed: https://www.python.org/downloads/
2. **PostgreSQL** — easiest way on Mac is Postgres.app
   - Download from https://postgresapp.com
   - Open it, click Start, leave it running in your menu bar
3. **VSCode** — https://code.visualstudio.com
   - Install the Python extension inside VSCode

---

## Step 1 — Open the project in VSCode

```bash
# In terminal, navigate to where you unzipped the project
cd path/to/audit-crm

# Open in VSCode
code .
```

---

## Step 2 — Create a virtual environment

A virtual environment keeps this project's Python packages separate from everything else on your Mac.

```bash
# In the VSCode terminal (Terminal > New Terminal)
python3 -m venv venv

# Activate it
source venv/bin/activate

# You should see (venv) at the start of your terminal prompt
# Install all dependencies
pip install -r requirements.txt
```

---

## Step 3 — Create your database

Open the Postgres.app, make sure it's running, then in your terminal:

```bash
psql -U postgres -c "CREATE DATABASE audit_db;"
```

If that gives a user error try:
```bash
psql -c "CREATE DATABASE audit_db;"
```

---

## Step 4 — Set up your environment variables

```bash
# Copy the example env file
cp .env.example .env

# Open .env in VSCode and update the DATABASE_URL line:
# DATABASE_URL=postgresql://YOUR_MAC_USERNAME@localhost:5432/audit_db
# Replace YOUR_MAC_USERNAME with your Mac username (type `whoami` in terminal to find it)
```

---

## Step 5 — Run database migrations

This creates all your tables. Safe to run again any time — it skips tables that already exist.

```bash
python db/migrate.py
```

You should see each migration logged and then "Migrations up to date."

---

## Step 6 — Load the sample Workday data

```bash
python ingestion/run.py data/workday_2025-05-01.csv
```

You should see a summary of what was loaded — users, stakeholders, reporting lines, org snapshot.

---

## Step 7 — Start the API

Open a new terminal in VSCode (click the + button in the terminal panel):

```bash
source venv/bin/activate
uvicorn api.main:app --reload --port 8000
```

Leave this running. You should see:
```
INFO:     Uvicorn running on http://127.0.0.1:8000
```

You can also open http://127.0.0.1:8000/docs in your browser to see all API endpoints.

---

## Step 8 — Start the Streamlit app

Open another new terminal in VSCode:

```bash
source venv/bin/activate
streamlit run app/main.py --server.port 8501
```

Then open http://localhost:8501 in your browser.

---

## Every time you come back to the project

You need three things running:
1. Postgres.app running (check your Mac menu bar)
2. Terminal 1: `source venv/bin/activate` then `uvicorn api.main:app --reload --port 8000`
3. Terminal 2: `source venv/bin/activate` then `streamlit run app/main.py --server.port 8501`

VSCode lets you have multiple terminals open at once — use the + button in the terminal panel.

---

## Troubleshooting

**"command not found: psql"**
Add Postgres to your PATH: `export PATH="/Applications/Postgres.app/Contents/Versions/latest/bin:$PATH"`
Add that line to your `~/.zshrc` to make it permanent.

**"connection refused" on DATABASE_URL**
Make sure Postgres.app is running (check menu bar icon).

**Port already in use**
Something else is on that port. Kill it: `lsof -ti:8000 | xargs kill -9` (swap 8000 for whichever port)

**Module not found errors**
Make sure your venv is activated — you should see `(venv)` in your terminal prompt.

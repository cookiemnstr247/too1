import os
import asyncio
import asyncpg
from dotenv import load_dotenv

load_dotenv()

MIGRATIONS_DIR = os.path.join(os.path.dirname(__file__), "migrations")


async def run_migrations():
    db_url = os.getenv("DATABASE_URL")
    conn = await asyncpg.connect(db_url)

    try:
        await conn.execute("""
            CREATE TABLE IF NOT EXISTS schema_migrations (
                version TEXT PRIMARY KEY,
                applied_at TIMESTAMPTZ DEFAULT now()
            )
        """)

        applied = {
            r["version"]
            for r in await conn.fetch("SELECT version FROM schema_migrations")
        }

        files = sorted(f for f in os.listdir(MIGRATIONS_DIR) if f.endswith(".sql"))

        for filename in files:
            version = filename.replace(".sql", "")
            if version in applied:
                print(f"  skipped : {filename}")
                continue

            filepath = os.path.join(MIGRATIONS_DIR, filename)
            with open(filepath) as f:
                sql = f.read()

            await conn.execute(sql)
            await conn.execute(
                "INSERT INTO schema_migrations (version) VALUES ($1)", version
            )
            print(f"  applied : {filename}")

        print("\nMigrations up to date.")

    finally:
        await conn.close()


if __name__ == "__main__":
    asyncio.run(run_migrations())

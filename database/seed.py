from pathlib import Path

from database.db import get_connection, init_db

SEED_PATH = Path(__file__).resolve().parent / "seed.sql"


def seed_db():
    init_db()
    seed_sql = SEED_PATH.read_text(encoding="utf-8")
    with get_connection() as connection:
        connection.executescript(seed_sql)


if __name__ == "__main__":
    seed_db()
    print("Demo data inserted successfully.")

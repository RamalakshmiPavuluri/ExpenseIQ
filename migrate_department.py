
import sqlite3
from pathlib import Path

db_path = Path(__file__).resolve().parent / "database" / "expenseiq.db"

conn = sqlite3.connect(db_path)
cursor = conn.cursor()

try:
    # Check existing user columns
    cursor.execute('PRAGMA table_info("user")')
    columns = [row[1] for row in cursor.fetchall()]

    print("Existing columns:", columns)

    if "department_id" not in columns:
        cursor.execute(
            'ALTER TABLE "user" ADD COLUMN department_id INTEGER'
        )
        print("SUCCESS: department_id added!")

    else:
        print("department_id already exists.")

    # Verify receipt table
    cursor.execute(
        "SELECT name FROM sqlite_master "
        "WHERE type='table' AND name='receipts'"
    )

    if not cursor.fetchone():
        cursor.execute("""
            CREATE TABLE receipts (
                id INTEGER PRIMARY KEY,
                user_id INTEGER NOT NULL,
                filename VARCHAR(255) NOT NULL,
                original_filename VARCHAR(255) NOT NULL,
                status VARCHAR(50),
                created_at DATETIME,
                FOREIGN KEY(user_id) REFERENCES user(id)
            )
        """)
        print("SUCCESS: receipts table created!")
    else:
        print("Receipts table already exists.")

    conn.commit()
    print("Database migration completed!")

except Exception as e:
    conn.rollback()
    print("Migration error:", e)

finally:
    conn.close()


import sqlite3
from pathlib import Path

# migrate_receipts.py is inside backend,
# so go one folder up to reach ExpenseIQ.
project_root = Path(__file__).resolve().parent.parent

db_path = project_root / "database" / "expenseiq.db"

print("Database path:", db_path)

if not db_path.exists():
    raise FileNotFoundError(
        f"Database not found: {db_path}"
    )

conn = sqlite3.connect(db_path)
cursor = conn.cursor()

try:
    cursor.execute("""
        SELECT name FROM sqlite_master
        WHERE type='table' AND name='receipts'
    """)

    if not cursor.fetchone():
        cursor.execute("""
            CREATE TABLE receipts (
                id INTEGER PRIMARY KEY,
                user_id INTEGER NOT NULL,
                filename VARCHAR(255) NOT NULL,
                original_filename VARCHAR(255) NOT NULL,
                merchant VARCHAR(255),
                receipt_date VARCHAR(50),
                total_amount FLOAT,
                tax_amount FLOAT,
                ocr_text TEXT,
                status VARCHAR(50) DEFAULT 'Uploaded',
                created_at DATETIME,
                FOREIGN KEY(user_id) REFERENCES user(id)
            )
        """)
        print("Receipts table created!")

    else:
        cursor.execute('PRAGMA table_info("receipts")')
        existing_columns = {
            row[1] for row in cursor.fetchall()
        }

        new_columns = {
            "merchant": "VARCHAR(255)",
            "receipt_date": "VARCHAR(50)",
            "total_amount": "FLOAT",
            "tax_amount": "FLOAT",
            "ocr_text": "TEXT"
        }

        for column, data_type in new_columns.items():
            if column not in existing_columns:
                cursor.execute(
                    f'ALTER TABLE receipts ADD COLUMN "{column}" {data_type}'
                )
                print(f"Added column: {column}")
            else:
                print(f"Already exists: {column}")

    cursor.execute('PRAGMA table_info("user")')
    user_columns = {
        row[1] for row in cursor.fetchall()
    }

    if "department_id" not in user_columns:
        cursor.execute(
            'ALTER TABLE "user" ADD COLUMN department_id INTEGER'
        )
        print("Added user.department_id")
    else:
        print("user.department_id already exists")

    conn.commit()
    print("\nExpenseIQ database migration completed!")

except Exception as error:
    conn.rollback()
    print("Migration failed:", error)

finally:
    conn.close()

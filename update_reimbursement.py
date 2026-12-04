
import sqlite3

conn = sqlite3.connect("database/expenseiq.db")
cursor = conn.cursor()

columns = [
    ("reimbursement_status", "VARCHAR(50) DEFAULT 'Not Paid'"),
    ("payment_date", "DATETIME")
]

for name, definition in columns:
    try:
        cursor.execute(
            f"ALTER TABLE expense ADD COLUMN {name} {definition}"
        )
        print(name, "added successfully")
    except sqlite3.OperationalError:
        print(name, "already exists")

conn.commit()
conn.close()
print("Database updated!")

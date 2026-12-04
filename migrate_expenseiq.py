
from sqlalchemy import inspect, text

from backend import create_app
from backend.database import db
from backend.models import Expense

app = create_app()

with app.app_context():

    engine = db.engine

    if engine.dialect.name != "sqlite":
        raise RuntimeError("This migration is designed for SQLite.")

    # Create any missing tables, including approval_history.
    db.create_all()

    table_name = Expense.__table__.name

    inspector = inspect(engine)

    if not inspector.has_table(table_name):
        raise RuntimeError(
            f"Expense table '{table_name}' was not found."
        )

    existing_columns = {
        column["name"]
        for column in inspector.get_columns(table_name)
    }

    new_columns = {
        "validation_status": "VARCHAR(50) DEFAULT 'Not Checked'",
        "is_duplicate": "BOOLEAN NOT NULL DEFAULT 0",
        "is_suspicious": "BOOLEAN NOT NULL DEFAULT 0",
        "risk_level": "VARCHAR(30) DEFAULT 'Low'",
        "validation_remarks": "TEXT",
        "manager_remarks": "TEXT",
        "reviewed_by_id": "INTEGER",
        "reviewed_at": "DATETIME",
    }

    with engine.begin() as connection:

        for column_name, column_definition in new_columns.items():

            if column_name not in existing_columns:

                connection.execute(
                    text(
                        f'ALTER TABLE "{table_name}" '
                        f'ADD COLUMN "{column_name}" {column_definition}'
                    )
                )

                print(f"Added column: {column_name}")

            else:
                print(f"Already exists: {column_name}")

    # Confirm the approval history table exists.
    inspector = inspect(engine)

    if inspector.has_table("approval_history"):
        print("Approval history table is ready.")
    else:
        raise RuntimeError(
            "Approval history table was not created."
        )

    print("\nDatabase migration completed successfully!")

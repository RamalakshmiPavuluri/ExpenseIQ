
from sqlalchemy import inspect, text
from backend.database import db
from run import app


with app.app_context():

    inspector = inspect(db.engine)

    columns = [
        column["name"]
        for column in inspector.get_columns("expense")
    ]

    if "ai_explanation" not in columns:

        with db.engine.begin() as connection:

            connection.execute(
                text(
                    "ALTER TABLE expense "
                    "ADD COLUMN ai_explanation TEXT"
                )
            )

        print("Added column: ai_explanation")

    else:

        print("Column ai_explanation already exists.")

    print("Gemini AI database migration completed.")

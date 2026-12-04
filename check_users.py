
from backend import create_app
from backend.models import User

app = create_app()

with app.app_context():
    users = User.query.all()

    for user in users:
        print(
            "ID:", user.id,
            "| Username:", user.username,
            "| Email:", user.email,
            "| Role:", repr(user.role)
        )

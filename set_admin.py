
from backend import create_app
from backend.database import db
from backend.models import User

app = create_app()

with app.app_context():
    email = input("Enter admin email: ").strip().lower()

    user = User.query.filter_by(email=email).first()

    if user:
        user.role = "admin"
        db.session.commit()
        print("Admin role assigned successfully!")
    else:
        print("User not found. Register this email first.")

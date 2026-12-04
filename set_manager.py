from backend import create_app
from backend.database import db
from backend.models import User

app = create_app()

with app.app_context():
    email = input("Enter manager email: ")

    user = User.query.filter_by(email=email).first()

    if user:
        user.role = "manager"
        db.session.commit()
        print("Manager role assigned successfully!")
    else:
        print("User not found. Register this email first.")
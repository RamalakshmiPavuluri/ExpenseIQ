
from werkzeug.security import generate_password_hash
from backend import create_app, db
from backend.models import User

app = create_app()

with app.app_context():
    user = User.query.filter_by(email="manager@gmail.com").first()

    if user:
        password = input("Enter your new password: ")
        confirm = input("Confirm your new password: ")

        if password != confirm:
            print("Passwords do not match!")
        elif len(password) < 8:
            print("Password must be at least 8 characters.")
        else:
            user.password = generate_password_hash(password)
            db.session.commit()
            print("Password reset successfully!")
    else:
        print("Manager account not found!")

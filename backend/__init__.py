
from flask import Flask
from pathlib import Path
from flask_login import LoginManager

from .database import db

login_manager = LoginManager()
login_manager.login_view = "auth.login"


def create_app():
    app = Flask(
        __name__,
        template_folder="../templates"
    )

    app.config["SECRET_KEY"] = "change-this-development-secret"

    # Project directory
    project_root = Path(__file__).resolve().parent.parent

    # Receipt upload configuration
    app.config["UPLOAD_FOLDER"] = str(
        project_root / "uploads" / "receipts"
    )

    app.config["MAX_CONTENT_LENGTH"] = 5 * 1024 * 1024

    Path(app.config["UPLOAD_FOLDER"]).mkdir(
        parents=True,
        exist_ok=True
    )

    # Database configuration
    database_path = project_root / "database" / "expenseiq.db"
    database_path.parent.mkdir(parents=True, exist_ok=True)

    app.config["SQLALCHEMY_DATABASE_URI"] = (
        "sqlite:///" + database_path.as_posix()
    )

    app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

    # Initialize extensions
    db.init_app(app)
    login_manager.init_app(app)

    # Import models
    from . import models
    from .models import User

    @login_manager.user_loader
    def load_user(user_id):
        return db.session.get(User, int(user_id))

    # Register existing routes
    from .routes import main
    from .auth import auth

    app.register_blueprint(main)
    app.register_blueprint(auth)

    # Register receipt routes
    from .receipt_routes import receipt_bp

    app.register_blueprint(receipt_bp)

    

    # Create any missing database tables without deleting existing data
    with app.app_context():
        db.create_all()

    return app

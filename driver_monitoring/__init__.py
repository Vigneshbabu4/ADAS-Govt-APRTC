# driver_monitoring/__init__.py

from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import MetaData
from flask_login import LoginManager
from flask_migrate import Migrate
from flask_socketio import SocketIO
from werkzeug.security import generate_password_hash
import logging
import mediapipe as mp

# --- The Fix is Here ---
# We are creating a MetaData object that explicitly tells SQLAlchemy to
# use the 'public' schema for all tables. This is the guaranteed fix.
# The 'naming_convention' part is a best practice for Flask-Migrate.
metadata = MetaData(
    schema="public",
    naming_convention={
        "ix": "ix_%(column_0_label)s",
        "uq": "uq_%(table_name)s_%(column_0_name)s",
        "ck": "ck_%(table_name)s_%(constraint_name)s",
        "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
        "pk": "pk_%(table_name)s"
    }
)

# We pass the metadata object when initializing SQLAlchemy
db = SQLAlchemy(metadata=metadata)
# -------------------------

migrate = Migrate()
socketio = SocketIO()
login_manager = LoginManager()

# Global reference to initialized MediaPipe FaceMesh
face_mesh = None


def initialize_mediapipe():
    """Initialize MediaPipe FaceMesh once at startup"""
    global face_mesh
    try:
        logging.info("Initializing MediaPipe FaceMesh...")
        face_mesh = mp.solutions.face_mesh.FaceMesh(
            static_image_mode=False,
            max_num_faces=1,
            min_detection_confidence=0.5,
            min_tracking_confidence=0.5
        )
        logging.info("MediaPipe FaceMesh initialized successfully")
        return face_mesh
    except Exception as e:
        logging.error(f"Failed to initialize MediaPipe FaceMesh: {e}")
        logging.warning("Driver monitoring will not be available. Please check MediaPipe installation.")
        return None


def create_app():
    """Application factory function"""
    from . import app as application_module
    from .models import User

    app = Flask(__name__)

    # Configure app
    app.config['SECRET_KEY'] = 'your-secret-key-here'
    app.config['SQLALCHEMY_DATABASE_URI'] = 'postgresql://postgres:123456789@localhost:5432/ADAS'
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
    app.config['UPLOAD_FOLDER'] = 'static/screenshots'
    app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB

    # Initialize extensions with the app
    db.init_app(app)
    migrate.init_app(app, db)
    socketio.init_app(app, async_mode='threading')
    login_manager.init_app(app)
    login_manager.login_view = 'app.login'

    # Initialize MediaPipe
    initialize_mediapipe()

    with app.app_context():
        # This will now correctly create tables in the 'public' schema
        db.create_all()

        # Create admin user if none exists
        if not User.query.filter_by(user_type='admin').first():
            admin = User(
                username='admin',
                email='admin@example.com',
                password=generate_password_hash('admin123'),
                user_type='admin'
            )
            db.session.add(admin)
            db.session.commit()
            logging.info("Created default admin user.")

    # Register routes
    app.register_blueprint(application_module.bp)

    return app, socketio
# driver_monitoring/models.py

from . import db
from datetime import datetime
from flask_login import UserMixin  # <-- 1. IMPORT THIS

# 2. ADD UserMixin to the class definition
#    It will automatically add the required methods like get_id()
class User(db.Model, UserMixin):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(50), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password = db.Column(db.String(200), nullable=False)
    user_type = db.Column(db.String(20), nullable=False)  # 'admin' or 'driver'
    date_created = db.Column(db.DateTime, default=datetime.utcnow)
    is_active = db.Column(db.Boolean, default=True)

    # Relationships
    notifications = db.relationship('Notification', backref='driver', lazy=True)
    sessions = db.relationship('DriverSession', backref='driver', lazy=True)

class Notification(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    event_type = db.Column(db.String(50), nullable=False)  # drowsiness, yawn, camera_block
    timestamp = db.Column(db.DateTime, default=datetime.utcnow)
    screenshot = db.Column(db.String(200))  # Path to screenshot
    is_viewed = db.Column(db.Boolean, default=False)

    # Foreign keys
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    session_id = db.Column(db.Integer, db.ForeignKey('driver_session.id'))

class DriverSession(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    start_time = db.Column(db.DateTime, default=datetime.utcnow)
    end_time = db.Column(db.DateTime)
    alert_count = db.Column(db.Integer, default=0)

    # Foreign keys
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
# driver_monitoring/config.py
import os

# Database configuration
SQLALCHEMY_DATABASE_URI = 'postgresql://postgres:123456789@localhost:5432/ADAS'
SQLALCHEMY_TRACK_MODIFICATIONS = False

# Security
SECRET_KEY = 'your-secret-key-here'

# File uploads
UPLOAD_FOLDER = 'static/screenshots'
MAX_CONTENT_LENGTH = 16 * 1024 * 1024  # 16MB

# Detection settings
DETECTION_SETTINGS = {
    'EAR_THRESHOLD': 0.25,
    'YAWN_THRESHOLD': 25.0
}

# Email configuration for alerts
EMAIL_CONFIG = {
    "sender": "vigneshguthi3212@gmail.com",       # CHANGE THIS
    "password": "sphm oali lhyo pkik",        # CHANGE THIS (use a Google App Password)
    "receiver": "vigneshguthi3212@gmail.com", # CHANGE THIS
    "smtp_server": "smtp.gmail.com",
    "smtp_port": 587,
    "timeout": 10,  # Connection timeout in seconds
    "use_ssl": False,
}

# --- New Video Configuration Section ---
VIDEO_CONFIG = {
    "FPS": 20,  # Estimated Frames Per Second of your camera feed.
    "CLIP_DURATION_SECONDS": 10, # Duration of the video clip.
    "OUTPUT_DIR": "clips" # Folder to save clips.
}
from flask import Blueprint, render_template, redirect, url_for, flash, request, send_from_directory, current_app
from flask_login import login_user, login_required, logout_user, current_user
from werkzeug.security import generate_password_hash, check_password_hash
from flask_socketio import emit
from datetime import datetime
import os
from functools import wraps
from collections import defaultdict
import threading
from . import db, socketio, login_manager
from .models import User, Notification, DriverSession
from .detection_system import DriverMonitoringSystem
from config import UPLOAD_FOLDER
import logging

bp = Blueprint('app', __name__, template_folder='templates')

active_monitors = {}

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

def admin_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not current_user.is_authenticated or current_user.user_type != 'admin':
            flash('Admin access required', 'danger')
            return redirect(url_for('app.dashboard'))
        return f(*args, **kwargs)
    return decorated_function

# Routes
@bp.route('/')
def home():
    return render_template('home.html')

@bp.route('/register', methods=['GET', 'POST'])
def register():
    if current_user.is_authenticated:
        return redirect(url_for('app.dashboard'))

    if request.method == 'POST':
        username = request.form.get('username')
        email = request.form.get('email')
        password = request.form.get('password')
        user_type = request.form.get('user_type', 'driver')

        if not username or not email or not password:
            flash('Please fill out all fields', 'danger')
            return redirect(url_for('app.register'))

        if User.query.filter_by(username=username).first():
            flash('Username already taken', 'danger')
            return redirect(url_for('app.register'))
        if User.query.filter_by(email=email).first():
            flash('Email already registered', 'danger')
            return redirect(url_for('app.register'))

        hashed_password = generate_password_hash(password)
        new_user = User(
            username=username,
            email=email,
            password=hashed_password,
            user_type=user_type
        )
        db.session.add(new_user)
        db.session.commit()

        flash('Registration successful! Please login.', 'success')
        return redirect(url_for('app.login'))

    return render_template('register.html')


@bp.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('app.dashboard'))

    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        remember = True if request.form.get('remember') else False

        user = User.query.filter_by(username=username).first()

        if not user or not check_password_hash(user.password, password):
            flash('Invalid username or password', 'danger')
            return redirect(url_for('app.login'))

        login_user(user, remember=remember)
        flash(f'Welcome back, {username}!', 'success')
        return redirect(url_for('app.dashboard'))

    return render_template('login.html')

@bp.route('/logout')
@login_required
def logout():
    if current_user.id in active_monitors:
        monitor_data = active_monitors.pop(current_user.id, None)
        if monitor_data and 'monitor' in monitor_data:
            monitor_data['monitor'].stop()
    logout_user()
    flash('You have been logged out.', 'info')
    return redirect(url_for('app.home'))


@bp.route('/dashboard')
@login_required
def dashboard():
    if current_user.user_type == 'admin':
        return redirect(url_for('app.admin_panel'))
    else:
        notifications = Notification.query.filter_by(user_id=current_user.id)\
                                      .order_by(Notification.timestamp.desc()).limit(50).all()
        sessions = DriverSession.query.filter_by(user_id=current_user.id)\
                                  .order_by(DriverSession.start_time.desc()).limit(5).all()
    
    alert_counts = {
        'drowsiness': Notification.query.filter_by(user_id=current_user.id, event_type='drowsiness').count(),
        'yawn': Notification.query.filter_by(user_id=current_user.id, event_type='yawn').count(),
        'camera_block': Notification.query.filter_by(user_id=current_user.id, event_type='camera_block').count()
    }
    
    monitoring_active = current_user.id in active_monitors
    
    return render_template('dashboard.html',
                           notifications=notifications,
                           sessions=sessions,
                           alert_counts=alert_counts,
                           monitoring_active=monitoring_active)


@bp.route('/start-monitoring')
@login_required
def start_monitoring():
    if current_user.id not in active_monitors:
        session = DriverSession(user_id=current_user.id)
        db.session.add(session)
        db.session.commit()
        
        monitor = DriverMonitoringSystem(
            driver_id=current_user.id,
            socketio=socketio
        )
        
        if monitor.start():
            active_monitors[current_user.id] = {
                'monitor': monitor,
                'session_id': session.id
            }
            flash('Driver monitoring started', 'success')
        else:
            flash('Failed to start monitoring', 'danger')
    else:
        flash('Monitoring already active', 'info')
    
    return redirect(url_for('app.dashboard'))


@bp.route('/stop-monitoring')
@login_required
def stop_monitoring():
    if current_user.id in active_monitors:
        monitor_data = active_monitors.pop(current_user.id)
        monitor_data['monitor'].stop()
        
        session = DriverSession.query.get(monitor_data['session_id'])
        if session:
            session.end_time = datetime.utcnow()
            db.session.commit()
        
        flash('Driver monitoring stopped', 'success')
    else:
        flash('No active monitoring session', 'info')
    
    return redirect(url_for('app.dashboard'))


@bp.route('/screenshots/<path:filename>')
@login_required
def serve_screenshot(filename):
    """Serves the screenshot files robustly, ensuring correct permissions."""
    
    # --- FIX: Construct the absolute path to the screenshots directory ---
    # This is more reliable than using a relative path.
    directory = os.path.abspath(UPLOAD_FOLDER)
    
    # --- FIX: Clean the filename to handle old, bad database entries ---
    # This takes only the actual filename part (e.g., "1_drowsiness.jpg")
    clean_filename = os.path.basename(filename)

    # Admin users can view any screenshot.
    if current_user.user_type == 'admin':
        return send_from_directory(directory, clean_filename)
    else:
        # For regular users, we still check the database to ensure they own the file.
        notification = Notification.query.filter_by(screenshot=clean_filename).first()
        
        if notification and notification.user_id == current_user.id:
            return send_from_directory(directory, clean_filename)
        else:
            flash('You do not have permission to view this image.', 'danger')
            return redirect(url_for('app.dashboard'))


@bp.route('/admin')
@login_required
@admin_required
def admin_panel():
    notifications = Notification.query.order_by(Notification.timestamp.desc()).all()
    
    grouped_notifications = defaultdict(list)
    for n in notifications:
        if n.driver:
            grouped_notifications[n.driver.username].append(n)
        
    return render_template('admin.html', grouped_notifications=grouped_notifications)


@bp.route('/delete-notification/<int:notification_id>', methods=['POST'])
@login_required
@admin_required
def delete_notification(notification_id):
    notification = Notification.query.get_or_404(notification_id)
    
    if notification.screenshot:
        screenshot_filename = notification.screenshot
        # Use the same robust path logic for deletion
        directory = os.path.abspath(UPLOAD_FOLDER)
        screenshot_full_path = os.path.join(directory, screenshot_filename)
        
        if os.path.exists(screenshot_full_path):
            try:
                os.remove(screenshot_full_path)
                logging.info(f"Deleted screenshot file: {screenshot_full_path}")
            except Exception as e:
                logging.error(f"Error deleting screenshot file {screenshot_full_path}: {e}")
                flash('Error deleting screenshot file.', 'danger')
                return redirect(url_for('app.admin_panel'))

    db.session.delete(notification)
    db.session.commit()
    
    flash('Notification and screenshot deleted successfully.', 'success')
    return redirect(url_for('app.admin_panel'))


# SocketIO Events
@socketio.on('connect')
def handle_connect():
    if current_user.is_authenticated:
        emit('connection_response', {'status': 'authenticated'})
    else:
        emit('connection_response', {'status': 'unauthenticated'})

@socketio.on('join_driver_room')
def handle_join_driver_room(data):
    if current_user.is_authenticated:
        emit('join_response', {'status': f"Joined driver room {current_user.id}"})

# Error handlers
@bp.app_errorhandler(404)
def page_not_found(e):
    return render_template('404.html'), 404

@bp.app_errorhandler(403)
def forbidden(e):
    return render_template('403.html'), 403

@bp.app_errorhandler(500)
def internal_server_error(e):
    return render_template('500.html'), 500

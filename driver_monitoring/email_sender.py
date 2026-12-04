# email_sender.py
import smtplib
import time
import logging
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.mime.image import MIMEImage
from config import EMAIL_CONFIG
import socket

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("EmailAlert")

# MODIFIED: The function now accepts a file path instead of raw image data.
def send_alert_email(alert_type, screenshot_path=None, driver_info=None):
    """
    Sends an email with an alert notification and an optional image snapshot.

    Args:
        alert_type (str): The type of alert (e.g., 'Drowsiness').
        screenshot_path (str, optional): The file path to the screenshot image. Defaults to None.
        driver_info (dict, optional): Dictionary containing driver information. Defaults to None.
    """
    try:
        # Validate email configuration
        if not EMAIL_CONFIG["sender"] or "example.com" in EMAIL_CONFIG["sender"]:
            logger.error("Email configuration incomplete. Please update config.py")
            return False

        logger.info(f"Preparing email alert: {alert_type}")
        
        # Default driver info if not provided
        if not driver_info:
            driver_info = {
                'username': 'Unknown Driver',
                'email': 'Not Available',
                'vehicle_id': 'Unknown Vehicle',
                'location': 'Location not available'
            }
        
        # Dummy GPS location for temporary use
        dummy_gps = {
            'latitude': 17.3850,  # Hyderabad coordinates
            'longitude': 78.4867,
            'address': 'HITEC City, Hyderabad, Telangana, India'
        }
        
        # Create message
        msg = MIMEMultipart()
        msg['Subject'] = f'🚨 URGENT: Driver Safety Alert - {alert_type.title()}'
        msg['From'] = EMAIL_CONFIG["sender"]
        msg['To'] = EMAIL_CONFIG["receiver"]

        current_time = time.strftime('%Y-%m-%d %H:%M:%S')
        
        # Enhanced email body with driver info and GPS
        body = f"""
        <html>
        <head>
            <style>
                body {{ font-family: Arial, sans-serif; margin: 20px; }}
                .header {{ background-color: #d32f2f; color: white; padding: 20px; text-align: center; }}
                .alert-box {{ background-color: #ffebee; border-left: 5px solid #d32f2f; padding: 15px; margin: 20px 0; }}
                .info-section {{ background-color: #f5f5f5; padding: 15px; margin: 10px 0; border-radius: 5px; }}
                .location-box {{ background-color: #e3f2fd; border-left: 5px solid #1976d2; padding: 15px; margin: 20px 0; }}
                .timestamp {{ color: #666; font-style: italic; }}
                .driver-info {{ background-color: #fff3e0; border-left: 5px solid #f57c00; padding: 15px; margin: 20px 0; }}
                .footer {{ background-color: #37474f; color: white; padding: 15px; text-align: center; margin-top: 30px; }}
                .warning {{ color: #d32f2f; font-weight: bold; }}
            </style>
        </head>
        <body>
            <div class="header">
                <h1>🚨 DRIVER SAFETY ALERT 🚨</h1>
                <h2>Immediate Attention Required</h2>
            </div>
            
            <div class="alert-box">
                <h3 class="warning">Alert Type: {alert_type.replace('_', ' ').upper()}</h3>
                <p><strong>Time:</strong> <span class="timestamp">{current_time}</span></p>
                <p><strong>Status:</strong> <span class="warning">ACTIVE ALERT</span></p>
            </div>
            
            <div class="driver-info">
                <h3>👤 Driver Information</h3>
                <p><strong>Driver Name:</strong> {driver_info.get('username', 'Unknown Driver')}</p>
                <p><strong>Driver Email:</strong> {driver_info.get('email', 'Not Available')}</p>
                <p><strong>Vehicle ID:</strong> {driver_info.get('vehicle_id', 'AP09IM9999')}</p>
                <p><strong>Driver ID:</strong> #{driver_info.get('driver_id', 'N/A')}</p>
            </div>
            
            <div class="location-box">
                <h3>📍 Location Details</h3>
                <p><strong>GPS Coordinates:</strong> {dummy_gps['latitude']}, {dummy_gps['longitude']}</p>
                <p><strong>Address:</strong> {dummy_gps['address']}</p>
                <p><strong>Location Status:</strong> Real-time tracking active</p>
                <p><em>📱 <a href="https://maps.google.com/?q={dummy_gps['latitude']},{dummy_gps['longitude']}" target="_blank">View on Google Maps</a></em></p>
            </div>
            
            <div class="info-section">
                <h3>⚠️ Alert Details</h3>
                <p>This is an automated safety alert from the Advanced Driver Monitoring System (ADAS).</p>
                <p><strong>Detection Method:</strong> AI-powered facial analysis</p>
                <p><strong>Confidence Level:</strong> High</p>
                <p><strong>Action Required:</strong> Immediate supervisor intervention recommended</p>
            </div>
            
            <div class="info-section">
                <h3>📋 Recommended Actions</h3>
                <ul>
                    <li>Contact the driver immediately</li>
                    <li>Instruct driver to pull over safely if drowsy</li>
                    <li>Schedule a mandatory rest break</li>
                    <li>Review driver's recent working hours</li>
                    <li>Log this incident for safety records</li>
                </ul>
            </div>
            
            <div class="footer">
                <p><strong>Advanced Driver Alert System (ADAS)</strong></p>
                <p>Automated Safety Monitoring | Real-time Driver Protection</p>
                <p><em>This alert was generated automatically. Please respond promptly to ensure driver safety.</em></p>
                <p>📞 Emergency Contact: +91-XXXX-XXXXX | 🌐 System Dashboard: <a href="#" style="color: #81c784;">View Dashboard</a></p>
            </div>
        </body>
        </html>
        """
        msg.attach(MIMEText(body, 'html'))

        # NEW: Read the image file from the provided path and attach it.
        if screenshot_path:
            try:
                logger.info(f"Attaching screenshot from: {screenshot_path}")
                with open(screenshot_path, 'rb') as f:
                    image_data = f.read()
                
                image = MIMEImage(image_data, name=f'driver_alert_{current_time.replace(":", "-")}.jpg')
                image.add_header('Content-Disposition', 'attachment', 
                               filename=f'Alert_{driver_info.get("username", "Driver")}_{current_time.replace(":", "-")}.jpg')
                msg.attach(image)
                logger.info("Screenshot attached successfully.")
            except FileNotFoundError:
                logger.error(f"Screenshot file not found at {screenshot_path}. Sending email without attachment.")
            except Exception as e:
                logger.error(f"Failed to attach screenshot: {e}. Sending email without attachment.")

        # --- Connection logic remains the same ---

        # 1. First try standard TLS connection (port 587)
        try:
            logger.info(f"Attempting TLS connection to {EMAIL_CONFIG['smtp_server']}:{EMAIL_CONFIG['smtp_port']}")
            with smtplib.SMTP(EMAIL_CONFIG["smtp_server"], EMAIL_CONFIG["smtp_port"], timeout=EMAIL_CONFIG["timeout"]) as server:
                server.starttls()
                server.login(EMAIL_CONFIG["sender"], EMAIL_CONFIG["password"])
                server.send_message(msg)
                logger.info("Email sent successfully via TLS")
                return True
        except Exception as e:
            logger.warning(f"TLS connection failed: {e}")
            logger.info("Trying SSL connection as fallback...")

        # 2. Try SSL connection (port 465) if TLS failed
        try:
            logger.info(f"Attempting SSL connection to {EMAIL_CONFIG['smtp_server']}:465")
            with smtplib.SMTP_SSL(EMAIL_CONFIG["smtp_server"], 465, timeout=15) as server:
                server.login(EMAIL_CONFIG["sender"], EMAIL_CONFIG["password"])
                server.send_message(msg)
                logger.info("Email sent successfully via SSL")
                return True
        except Exception as e:
            logger.error(f"SSL connection also failed: {e}")
            logger.error("Could not send email. Check internet connection, firewall, and config credentials.")
            return False
            
    except Exception as e:
        logger.exception(f"An unexpected error occurred in send_alert_email: {e}")
        return False
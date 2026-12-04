import cv2
import mediapipe as mp
import numpy as np
from scipy.spatial import distance as dist
import threading
import time
import pyttsx3
import logging
import os
import datetime
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, scoped_session
import base64

# CHANGED: Import specific configurations from the central config file
from config import SQLALCHEMY_DATABASE_URI, UPLOAD_FOLDER, DETECTION_SETTINGS
from .email_sender import send_alert_email
from .models import Notification, User
from . import face_mesh as global_face_mesh

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('driver_safety.log'),
        logging.StreamHandler()
    ]
)

# REMOVED: The large, redundant CONFIG dictionary is no longer needed here.

class DriverMonitoringSystem:
    def __init__(self, driver_id, socketio=None):
        self.driver_id = driver_id
        self.socketio = socketio
        self.running = False
        self.cap = None
        
        # Use the globally initialized MediaPipe FaceMesh
        self.face_mesh = global_face_mesh
        
        if self.face_mesh is None:
            raise RuntimeError("MediaPipe FaceMesh is not initialized. Please check the application logs.")
        
        self.L_EYE_INDICES = [362, 385, 387, 263, 373, 380]
        self.R_EYE_INDICES = [33, 160, 158, 133, 153, 144]
        self.MOUTH_INDICES = [13, 14]
        
        self.eye_closed_frames = 0
        self.face_missing_frames = 0
        
        # UPDATED: Use the imported database URI
        self.engine = create_engine(SQLALCHEMY_DATABASE_URI)
        self.Session = scoped_session(sessionmaker(bind=self.engine))
        
        # UPDATED: Use the imported upload folder path
        os.makedirs(UPLOAD_FOLDER, exist_ok=True)
    
    def start(self):
        if self.running:
            logging.warning("Detection already running")
            return False
            
        self.running = True
        self.cap = cv2.VideoCapture(0)
        
        if not self.cap.isOpened():
            logging.error("Cannot open camera")
            return False
        
        self.thread = threading.Thread(target=self._run_detection)
        self.thread.daemon = True
        self.thread.start()
        return True
    
    def stop(self):
        self.running = False
        if hasattr(self, 'thread') and self.thread.is_alive():
            self.thread.join(timeout=2)
        self._cleanup()
    
    def _run_detection(self):
        try:
            # Set counters for alerts to avoid spamming
            yawn_alert_cooldown = 0
            drowsy_alert_cooldown = 0
            
            while self.running:
                if not self.cap or not self.cap.isOpened():
                    logging.error("Camera is not available.")
                    break
                ret, frame = self.cap.read()
                if not ret:
                    logging.error("Failed to capture frame")
                    break
                
                frame = cv2.flip(frame, 1)
                rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                results = self.face_mesh.process(rgb_frame)
                
                if self.socketio:
                    self._send_frame(frame)
                
                if results.multi_face_landmarks:
                    self.face_missing_frames = 0
                    landmarks = results.multi_face_landmarks[0]
                    
                    ear = self._calculate_ear(landmarks, frame.shape)
                    mar = self._calculate_mar(landmarks, frame.shape)
                    
                    if self.socketio:
                        self.socketio.emit('driver_metrics', {
                            'driver_id': self.driver_id, 'ear': ear, 'mar': mar,
                            'timestamp': datetime.datetime.now().isoformat()
                        })
                    
                    # UPDATED: Use the imported DETECTION_SETTINGS
                    if ear < DETECTION_SETTINGS['EAR_THRESHOLD']:
                        self.eye_closed_frames += 1
                        if self.eye_closed_frames >= 15 and time.time() > drowsy_alert_cooldown:
                            self._handle_alert('drowsiness', frame)
                            drowsy_alert_cooldown = time.time() + 10 # 10-second cooldown
                    else:
                        self.eye_closed_frames = 0
                    
                    if mar > DETECTION_SETTINGS['YAWN_THRESHOLD'] and time.time() > yawn_alert_cooldown:
                        self._handle_alert('yawn', frame)
                        yawn_alert_cooldown = time.time() + 10 # 10-second cooldown
                
                else:
                    self.face_missing_frames += 1
                    if self.face_missing_frames > 50:
                        self._handle_alert('camera_block', frame)
                        self.face_missing_frames = 0 # Reset after alert
                
                time.sleep(0.01)

        except Exception as e:
            logging.error(f"Detection loop error: {e}")
        finally:
            self._cleanup()
    
    def _handle_alert(self, alert_type, frame):
        try:
            logging.info(f"--- ALERT TRIGGERED: {alert_type} ---")
            full_path, filename_for_db = self._save_screenshot(alert_type, frame)
            
            if filename_for_db:
                self._save_alert_to_db(alert_type, filename_for_db)
            
                if self.socketio:
                    self.socketio.emit('driver_alert', {
                        'driver_id': self.driver_id, 'alert_type': alert_type,
                        'message': f"{alert_type.replace('_', ' ').title()} detected",
                        'timestamp': datetime.datetime.now().isoformat(),
                        'screenshot': filename_for_db
                    })
                
                self._play_alert_sound(alert_type)
                
                email_thread = threading.Thread(
                    target=self._send_email_alert,
                    args=(alert_type, full_path)
                )
                email_thread.start()
                
                logging.info(f"--- ALERT PROCESSING COMPLETE for {alert_type} ---")
        
        except Exception as e:
            logging.error(f"Alert handling error: {e}")
    
    # --- Helper methods (_calculate_ear, _calculate_mar, etc.) remain the same ---

    def _calculate_ear(self, landmarks, image_shape):
        left_eye = self._get_landmark_coords(landmarks, self.L_EYE_INDICES, image_shape)
        right_eye = self._get_landmark_coords(landmarks, self.R_EYE_INDICES, image_shape)
        left_ear = self._get_ear(left_eye)
        right_ear = self._get_ear(right_eye)
        return (left_ear + right_ear) / 2.0
    
    def _calculate_mar(self, landmarks, image_shape):
        mouth = self._get_landmark_coords(landmarks, self.MOUTH_INDICES, image_shape)
        return dist.euclidean(mouth[0], mouth[1])
    
    def _get_landmark_coords(self, landmarks, indices, image_shape):
        return np.array([(landmarks.landmark[i].x * image_shape[1], 
                          landmarks.landmark[i].y * image_shape[0]) for i in indices])
    
    def _get_ear(self, eye_points):
        vertical1 = dist.euclidean(eye_points[1], eye_points[5])
        vertical2 = dist.euclidean(eye_points[2], eye_points[4])
        horizontal = dist.euclidean(eye_points[0], eye_points[3])
        if horizontal == 0: return 0.0
        return (vertical1 + vertical2) / (2.0 * horizontal)

    def _save_screenshot(self, alert_type, frame):
        timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"{self.driver_id}_{alert_type}_{timestamp}.jpg"
        
        # UPDATED: Use the imported upload folder path
        full_path = os.path.abspath(os.path.join(UPLOAD_FOLDER, filename))

        try:
            os.makedirs(os.path.dirname(full_path), exist_ok=True)
            cv2.imwrite(full_path, frame)
            logging.info(f"Screenshot saved to {full_path}")
            return full_path, filename
        except Exception as e:
            logging.error(f"Failed to save screenshot: {e}")
            return None, None

    def _save_alert_to_db(self, alert_type, screenshot_filename):
        session = self.Session()
        try:
            alert = Notification(
                event_type=alert_type, user_id=self.driver_id,
                screenshot=screenshot_filename,
                timestamp=datetime.datetime.now()
            )
            session.add(alert)
            session.commit()
        except Exception as e:
            session.rollback()
            logging.error(f"Database error: {e}")
        finally:
            session.close()
    
    def _send_frame(self, frame):
        try:
            _, buffer = cv2.imencode('.jpg', frame)
            frame_data = base64.b64encode(buffer).decode('utf-8')
            self.socketio.emit('video_feed', {
                'driver_id': self.driver_id, 'image': frame_data
            })
        except Exception as e:
            logging.error(f"Frame sending error: {e}")
    
    def _play_alert_sound(self, alert_type):
        try:
            engine = pyttsx3.init()
            engine.say(f"{alert_type.replace('_', ' ')} detected")
            engine.runAndWait()
        except Exception as e:
            logging.error(f"TTS error: {e}")
    
    # CORRECTED: This now calls send_alert_email with the correct arguments including driver info
    def _send_email_alert(self, alert_type, full_screenshot_path):
        logging.info("--- ENTERING EMAIL THREAD ---")
        logging.info(f"Calling send_alert_email for {alert_type}...")
        
        # Get driver information from database
        try:
            driver = self.db_session.query(User).filter_by(id=self.driver_id).first()
            if driver:
                driver_info = {
                    'name': driver.username,
                    'email': driver.email,
                    'driver_id': driver.id,
                    'vehicle_id': f"VH-{driver.id:04d}"  # Generate vehicle ID based on driver ID
                }
                logging.info(f"Retrieved driver info for {driver.username}")
            else:
                # Fallback if driver not found
                driver_info = {
                    'name': f"Driver {self.driver_id}",
                    'email': "unknown@example.com",
                    'driver_id': self.driver_id,
                    'vehicle_id': f"VH-{self.driver_id:04d}"
                }
                logging.warning(f"Driver not found for ID {self.driver_id}, using fallback info")
        except Exception as e:
            logging.error(f"Error retrieving driver info: {e}")
            # Fallback driver info
            driver_info = {
                'name': f"Driver {self.driver_id}",
                'email': "unknown@example.com",
                'driver_id': self.driver_id,
                'vehicle_id': f"VH-{self.driver_id:04d}"
            }
        
        # The call now includes driver information
        try:
            send_alert_email(
                alert_type=alert_type,
                screenshot_path=full_screenshot_path,
                driver_info=driver_info
            )
            logging.info("✅ Email alert sent successfully")
            
            # Emit socket event for successful email send
            if self.socketio:
                self.socketio.emit('email_sent', {
                    'driver_id': self.driver_id,
                    'alert_type': alert_type,
                    'driver_name': driver_info['name'],
                    'timestamp': datetime.datetime.now().isoformat(),
                    'status': 'success'
                })
                logging.info("Socket event 'email_sent' emitted successfully")
                
        except Exception as e:
            logging.error(f"❌ Failed to send email alert: {e}")
            
            # Emit socket event for email error
            if self.socketio:
                self.socketio.emit('email_error', {
                    'driver_id': self.driver_id,
                    'alert_type': alert_type,
                    'error': str(e),
                    'timestamp': datetime.datetime.now().isoformat(),
                    'status': 'error'
                })
                logging.info("Socket event 'email_error' emitted")
        
        logging.info("--- LEAVING EMAIL THREAD ---")
    
    def _cleanup(self):
        logging.info("Cleaning up resources...")
        if self.cap:
            self.cap.release()
            self.cap = None
        
        # This check is important to prevent errors if already closed
        if hasattr(self, 'face_mesh') and self.face_mesh:
             self.face_mesh.close()
             self.face_mesh = None
        
        cv2.destroyAllWindows()
        
        self.Session.remove()
        logging.info("Cleanup complete.")
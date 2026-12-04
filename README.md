# ADAS – Advanced Driver Assistance System for APRTC

### AI-Powered Driver Monitoring and Road Safety Management System

## 1. Project Overview

The **Advanced Driver Assistance System (ADAS)** is an AI-powered driver safety monitoring application designed to improve road safety by continuously monitoring driver behaviour and identifying potential safety risks.

The system uses computer vision and facial landmark detection to monitor driver alertness, identify signs of drowsiness, detect yawning, and identify situations where the driver's face is not visible to the camera.

When a potential safety risk is detected, the system automatically generates an alert, captures a screenshot, records the incident in the database, and sends an email notification with relevant driver information.

This project aims to support safer public transportation operations, particularly in the context of Andhra Pradesh Road Transport Corporation (APRTC).

## 2. Key Features

### AI-Based Driver Monitoring
- Real-time driver face monitoring using a webcam.
- Facial landmark detection using MediaPipe Face Mesh.
- Eye Aspect Ratio (EAR) calculation to identify eye closure.
- Mouth Aspect Ratio (MAR) calculation to identify yawning.
- Detection of prolonged eye closure and possible drowsiness.
- Camera obstruction or missing-face detection.

### Automated Safety Alerts
- Automatic detection of potential driver safety incidents.
- Voice-based alerts using text-to-speech.
- Automatic screenshot capture when an alert occurs.
- Alert cooldown mechanism to reduce repeated notifications.
- Incident history and monitoring records.

### Driver and Admin Management
- Driver registration and login.
- Secure password hashing.
- Separate driver and administrator access.
- Driver monitoring dashboard.
- Admin panel for viewing driver safety notifications.
- Driver monitoring session management.

### Email Notification System
- Automated email notifications for detected incidents.
- Professional HTML email templates.
- Driver information and vehicle identification.
- Incident timestamps and alert descriptions.
- Screenshot attachments.
- SMTP-based email delivery with TLS and SSL fallback.

### Real-Time Dashboard
- Live camera frame streaming using Flask-SocketIO.
- Real-time driver monitoring metrics.
- Instant safety alert notifications.
- Email delivery success and failure notifications.
- Driver safety history and session information.

## 3. Technology Stack

| Category | Technologies |
|---|---|
| Programming Language | Python |
| Backend Framework | Flask |
| Computer Vision | OpenCV |
| Facial Landmark Detection | MediaPipe Face Mesh |
| Numerical Processing | NumPy |
| Mathematical Processing | SciPy |
| Real-Time Communication | Flask-SocketIO |
| Database | PostgreSQL |
| ORM | Flask-SQLAlchemy |
| Authentication | Flask-Login |
| Password Security | Werkzeug |
| Voice Alerts | pyttsx3 |
| Email Notifications | SMTP, smtplib |
| Frontend | HTML, CSS, JavaScript |
| Image Storage | OpenCV, JPG |

## 4. System Workflow

1. **User Authentication:** Drivers and administrators access the application through their respective login credentials.
2. **Start Monitoring:** The driver starts the monitoring system from the dashboard.
3. **Camera Activation:** The application accesses the webcam and captures live video frames.
4. **Facial Analysis:** MediaPipe identifies facial landmarks, and OpenCV processes the captured frames.
5. **Behaviour Analysis:** The system calculates EAR and MAR to identify possible drowsiness and yawning.
6. **Safety Event Detection:** The system identifies potential safety events, including prolonged eye closure and missing facial visibility.
7. **Alert Generation:** A voice alert is generated, and a screenshot is captured.
8. **Database Storage:** Incident information is stored in PostgreSQL.
9. **Email Notification:** An automated email containing driver and incident details is sent to the configured recipient.
10. **Dashboard Updates:** The dashboard displays monitoring information, incident history, and notification status.

## 5. Detection Mechanisms

| Detection | Technique | Purpose |
|---|---|---|
| Drowsiness | Eye Aspect Ratio (EAR) | Identifies prolonged eye closure |
| Yawning | Mouth Aspect Ratio (MAR) | Identifies possible yawning |
| Face Missing | Facial landmark tracking | Identifies missing or obstructed facial visibility |

## 6. Project Structure

```text
ADAS-Govt-APRTC/
│
├── driver_monitoring/
│   ├── __init__.py
│   ├── app.py
│   ├── detection_system.py
│   ├── email_sender.py
│   ├── models.py
│   ├── routes.py
│   │
│   ├── templates/
│   └── static/
│
├── static/
│   └── screenshots/
│
├── instance/
│
├── config.py
├── run.py
├── test_email_integration.py
│
├── EMAIL_ENHANCEMENT_SUMMARY.md
├── EMAIL_NOTIFICATION_SUMMARY.md
├── beep.wav
│
└── README.md
```

## 7. Installation and Setup

### Prerequisites

- Python 3.10 or compatible version.
- PostgreSQL.
- Webcam or camera device.
- Gmail account with an App Password for email notifications.

### Step 1: Clone the Repository

```bash
git clone https://github.com/Vigneshbabu4/ADAS-Govt-APRTC.git
```

### Step 2: Navigate to the Project

```bash
cd ADAS-Govt-APRTC
```

### Step 3: Create a Virtual Environment

```bash
python -m venv venv
```

Activate the environment:

**Windows:**
```bash
venv\Scripts\activate
```

**Linux / macOS:**
```bash
source venv/bin/activate
```

### Step 4: Install Dependencies

```bash
pip install flask flask-sqlalchemy flask-login flask-migrate flask-socketio
pip install opencv-python mediapipe numpy scipy
pip install pyttsx3 psycopg2-binary
```

### Step 5: Configure PostgreSQL

Create a PostgreSQL database named:

```sql
CREATE DATABASE ADAS;
```

Configure your database connection and application settings in `config.py`.

### Step 6: Configure Email Notifications

Configure the Gmail SMTP credentials using environment variables or a secure configuration file.

Do not upload email passwords or secret keys to GitHub.

### Step 7: Run the Application

```bash
python run.py
```

Open your browser and access:

```text
http://127.0.0.1:5000
```

## 8. Testing

Run the email integration test:

```bash
python test_email_integration.py
```

This script checks the integration of the email notification functionality using sample driver information.

## 9. Future Enhancements

- Integration with real-time GPS hardware.
- Live vehicle location tracking.
- Vehicle registration and fleet management.
- SMS and WhatsApp safety notifications.
- Advanced driver behaviour analytics.
- Multi-camera monitoring support.
- Cloud-based monitoring and centralized administration.
- AI-based accident risk prediction.
- Advanced reporting and analytics for transport authorities.

## 10. Project Objective

The primary objective of this project is to develop an intelligent driver monitoring solution that helps identify potential driver fatigue and safety risks through computer vision.

By combining AI-based facial analysis, automated alerts, database management, and real-time notifications, ADAS aims to contribute to safer and more reliable public transportation.

---

**Project Name:** Advanced Driver Assistance System (ADAS)

**Domain:** Artificial Intelligence | Computer Vision | Road Safety | Intelligent Transportation Systems

**Target Application:** Andhra Pradesh Road Transport Corporation (APRTC)

**Repository:** https://github.com/Vigneshbabu4/ADAS-Govt-APRTC

**Developed by:** Vignesh Babu Guthi

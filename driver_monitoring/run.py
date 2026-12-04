"""Entry point for running the Flask application"""
import sys
import os

# Add the parent directory (adaswebapp) to the path
parent_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, parent_dir)

from driver_monitoring import create_app

if __name__ == '__main__':
    app, socketio = create_app()
    # Run with socketio support
    socketio.run(app, debug=True, host='0.0.0.0', port=5000)

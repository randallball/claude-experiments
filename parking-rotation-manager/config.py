import os
from dotenv import load_dotenv

load_dotenv()

class Config:
    SECRET_KEY = os.environ.get('FLASK_SECRET_KEY') or 'dev-secret-key-change-in-production'
    DATABASE = 'parking_rotation.db'
    GOOGLE_CLIENT_ID = os.environ.get('GOOGLE_CLIENT_ID')
    GOOGLE_CLIENT_SECRET = os.environ.get('GOOGLE_CLIENT_SECRET')
    GOOGLE_REDIRECT_URI = 'http://localhost:5000/oauth2callback'
    SCOPES = ['https://www.googleapis.com/auth/calendar']

    # Default reminder times (hours before parking restriction starts)
    DEFAULT_REMINDER_HOURS = [24, 2]  # 24 hours and 2 hours before

    # Parking rotation preferences
    MAX_DAYS_SAME_SPOT = 3  # Maximum days to stay in same spot
    MIN_WALK_DISTANCE = 0.1  # Minimum walk distance in miles
    MAX_WALK_DISTANCE = 0.5  # Maximum walk distance in miles

import os
from dotenv import load_dotenv

load_dotenv()

class Config:
    SECRET_KEY = os.environ.get('FLASK_SECRET_KEY') or 'dev-secret-key-change-in-production'
    DATABASE = 'parking_rotation.db'

    # Google OAuth Configuration
    GOOGLE_CLIENT_ID = os.environ.get('GOOGLE_CLIENT_ID')
    GOOGLE_CLIENT_SECRET = os.environ.get('GOOGLE_CLIENT_SECRET')

    # GOOGLE_REDIRECT_URI: OAuth callback URL
    #
    # IMPORTANT FOR PRODUCTION DEPLOYMENT:
    # 1. Set GOOGLE_REDIRECT_URI in your .env file to your production URL
    #    Example: GOOGLE_REDIRECT_URI=https://yourdomain.com/oauth2callback
    #
    # 2. Add BOTH URIs to Google Cloud Console (console.cloud.google.com):
    #    - Go to APIs & Services → Credentials
    #    - Click your OAuth 2.0 Client ID
    #    - Under "Authorized redirect URIs", add:
    #      • http://localhost:5000/oauth2callback (for local development)
    #      • https://yourdomain.com/oauth2callback (for production)
    #    - Click Save
    #
    # Development: Defaults to localhost if not set in .env
    GOOGLE_REDIRECT_URI = os.environ.get('GOOGLE_REDIRECT_URI', 'http://localhost:5000/oauth2callback')

    SCOPES = ['https://www.googleapis.com/auth/calendar']

    # Default reminder times (hours before parking restriction starts)
    DEFAULT_REMINDER_HOURS = [24, 2]  # 24 hours and 2 hours before

    # Parking rotation preferences
    MAX_DAYS_SAME_SPOT = 3  # Maximum days to stay in same spot
    MIN_WALK_DISTANCE = 0.1  # Minimum walk distance in miles
    MAX_WALK_DISTANCE = 0.5  # Maximum walk distance in miles

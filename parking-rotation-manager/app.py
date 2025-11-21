from flask import Flask, request, jsonify, session, redirect, url_for, render_template, send_from_directory
from flask_cors import CORS
from datetime import datetime, timedelta, date
import json
import os
from geopy.geocoders import Nominatim
from geopy.distance import geodesic
from zoneinfo import ZoneInfo

from config import Config
from database import Database
from rotation_engine import ParkingRotationEngine
from calendar_sync import GoogleCalendarSync

app = Flask(__name__, static_folder='static', template_folder='templates')
app.config.from_object(Config)
CORS(app)

# Initialize database
db = Database(app.config['DATABASE'])

# Initialize Google Calendar sync
calendar_sync = GoogleCalendarSync(
    client_id=app.config['GOOGLE_CLIENT_ID'],
    client_secret=app.config['GOOGLE_CLIENT_SECRET'],
    redirect_uri=app.config['GOOGLE_REDIRECT_URI'],
    scopes=app.config['SCOPES']
)

# Initialize geocoder
geolocator = Nominatim(user_agent="parking-rotation-manager")


@app.route('/')
def index():
    """Serve the main application page"""
    return render_template('index.html')


@app.route('/api/health')
def health():
    """Health check endpoint"""
    return jsonify({'status': 'ok', 'timestamp': datetime.now().isoformat()})


@app.route('/api/geocode', methods=['POST'])
def geocode_address():
    """Geocode an address to lat/lon"""
    data = request.json
    address = data.get('address')

    if not address:
        return jsonify({'error': 'Address is required'}), 400

    try:
        # Try different address variations for better results
        address_variations = [
            address,  # Original address
            f"{address}, Boston, MA" if 'Boston' not in address and 'Cambridge' not in address else address,
            address.replace(', MA,', ', MA'),  # Fix common formatting issues
        ]

        location = None
        for addr_variant in address_variations:
            try:
                print(f"Trying to geocode: {addr_variant}")
                location = geolocator.geocode(addr_variant, timeout=10)
                if location:
                    print(f"Successfully geocoded to: {location.address}")
                    break
            except Exception as e:
                print(f"Geocoding attempt failed for '{addr_variant}': {str(e)}")
                continue

        if location:
            return jsonify({
                'address': location.address,
                'latitude': location.latitude,
                'longitude': location.longitude
            })
        else:
            print(f"Could not geocode any variation of: {address}")
            return jsonify({'error': 'Address not found. Please try a more specific address (e.g., "123 Main St, Boston, MA")'}), 404

    except Exception as e:
        print(f"Geocoding error: {str(e)}")
        return jsonify({'error': f'Geocoding service error: {str(e)}'}), 500


@app.route('/api/streets/nearby', methods=['POST'])
def get_nearby_streets():
    """Get streets near a location with parking rules"""
    data = request.json
    latitude = data.get('latitude')
    longitude = data.get('longitude')
    radius = data.get('radius', 0.5)  # miles

    if not latitude or not longitude:
        return jsonify({'error': 'Latitude and longitude are required'}), 400

    try:
        streets = db.get_streets_near_location(latitude, longitude, radius)

        # Calculate distances
        user_location = (latitude, longitude)
        for street in streets:
            if street.get('latitude') and street.get('longitude'):
                street_location = (street['latitude'], street['longitude'])
                distance = geodesic(user_location, street_location).miles
                street['distance_miles'] = round(distance, 2)

        # Get rules for each street
        for street in streets:
            street['rules'] = db.get_parking_rules_for_street(street['id'])

        return jsonify({'streets': streets})

    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/streets', methods=['GET'])
def get_all_streets():
    """Get all streets with parking rules"""
    try:
        streets = db.get_all_streets_with_rules()
        return jsonify({'streets': streets})
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/rotation/generate', methods=['POST'])
def generate_rotation():
    """Generate a parking rotation schedule"""
    data = request.json

    address = data.get('address')
    latitude = data.get('latitude')
    longitude = data.get('longitude')
    days = data.get('days', 30)
    current_street = data.get('current_street')

    if not latitude or not longitude:
        return jsonify({'error': 'Location is required'}), 400

    try:
        # Get nearby streets with rules
        streets = db.get_streets_near_location(latitude, longitude, radius=0.5)

        # Filter streets that have rules
        streets_with_rules = []
        for street in streets:
            rules = db.get_parking_rules_for_street(street['id'])
            if rules:
                street['rules'] = rules
                streets_with_rules.append(street)

        if not streets_with_rules:
            return jsonify({'error': 'No streets with parking rules found in this area'}), 404

        # Get recurring events
        recurring_events = db.get_recurring_events()

        # Generate rotation
        engine = ParkingRotationEngine(
            streets_data=streets_with_rules,
            recurring_events=recurring_events,
            preferences={
                'max_days_same_spot': 14,  # 2 weeks
                'home_latitude': latitude,
                'home_longitude': longitude
            }
        )

        # Use timezone-aware current time for rotation generation
        start_time = datetime.now(ZoneInfo('America/New_York'))
        rotation = engine.generate_rotation(start_time, days=days)

        # Debug: Print rotation data
        print(f"\n=== GENERATED ROTATION ({len(rotation)} entries) ===")
        for i, entry in enumerate(rotation):
            print(f"Entry {i+1}: {entry['street_name']}")
            print(f"  date: {entry['date']}")
            print(f"  park_until: {entry['park_until']}")
        print("=== END ROTATION ===\n")

        # Save rotation to database
        rotation_id = db.save_rotation(
            user_id='default',
            current_street=current_street or 'Unknown',
            rotation_data=rotation,
            status='pending'
        )

        # Convert dates to strings for JSON serialization
        def serialize_dates(obj):
            if isinstance(obj, (datetime, date)):
                return obj.isoformat()
            return obj

        # Recursively process rotation data
        def process_rotation(data):
            if isinstance(data, dict):
                return {k: process_rotation(v) for k, v in data.items()}
            elif isinstance(data, list):
                return [process_rotation(item) for item in data]
            elif isinstance(data, (datetime, date)):
                return data.isoformat()
            return data

        serialized_rotation = process_rotation(rotation)

        return jsonify({
            'rotation_id': rotation_id,
            'rotation': serialized_rotation,
            'streets_analyzed': len(streets_with_rules)
        })

    except Exception as e:
        import traceback
        traceback.print_exc()
        return jsonify({'error': str(e)}), 500


@app.route('/api/rotation/<int:rotation_id>', methods=['GET'])
def get_rotation(rotation_id):
    """Get a specific rotation"""
    try:
        rotation = db.get_rotation(rotation_id)
        if rotation:
            return jsonify(rotation)
        else:
            return jsonify({'error': 'Rotation not found'}), 404
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/rotation/<int:rotation_id>/approve', methods=['POST'])
def approve_rotation(rotation_id):
    """Approve a rotation and sync to calendar"""
    try:
        print(f"\n{'='*60}")
        print(f"APPROVE ROTATION CALLED - ID: {rotation_id}")
        print(f"{'='*60}\n")

        rotation = db.get_rotation(rotation_id)
        if not rotation:
            print("[ERROR] Rotation not found")
            return jsonify({'error': 'Rotation not found'}), 404

        print(f"[OK] Found rotation with {len(rotation['rotation_data'])} entries")

        # Check if user has Google Calendar connected
        prefs = db.get_user_preferences('default')
        if not prefs or not prefs.get('google_credentials'):
            print("[ERROR] No Google Calendar credentials")
            return jsonify({'error': 'Google Calendar not connected. Please connect your calendar first.'}), 400

        print("[OK] Google Calendar credentials found")

        # Parse credentials
        credentials = json.loads(prefs['google_credentials'])

        print(f"[INFO] Creating calendar events...")
        # Create calendar events
        created_events, updated_creds = calendar_sync.create_parking_events(
            rotation_data=rotation['rotation_data'],
            credentials_dict=credentials,
            calendar_id=prefs.get('calendar_id', 'primary')
        )

        print(f"[RESULT] Created {len(created_events)} events")

        # Update stored credentials if refreshed
        db.save_user_preferences(
            user_id='default',
            google_credentials=json.dumps(updated_creds)
        )

        # Update rotation status
        db.update_rotation_status(rotation_id, 'approved', synced_to_calendar=1)

        # Serialize dates in events
        def process_events(data):
            if isinstance(data, dict):
                return {k: process_events(v) for k, v in data.items()}
            elif isinstance(data, list):
                return [process_events(item) for item in data]
            elif isinstance(data, (datetime, date)):
                return data.isoformat()
            return data

        return jsonify({
            'success': True,
            'events_created': len(created_events),
            'events': process_events(created_events)
        })

    except Exception as e:
        import traceback
        traceback.print_exc()
        return jsonify({'error': str(e)}), 500


@app.route('/api/auth/google')
def google_auth():
    """Initiate Google OAuth flow"""
    try:
        auth_url, flow = calendar_sync.get_auth_url(state='random_state_string')

        # Store flow in session (in production, use a more secure method)
        session['oauth_state'] = 'random_state_string'

        return jsonify({'auth_url': auth_url})

    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/oauth2callback')
def oauth2callback():
    """Handle OAuth callback"""
    try:
        code = request.args.get('code')
        error = request.args.get('error')

        if error:
            return f"Error: {error}", 400

        if not code:
            return "No authorization code received", 400

        # Exchange code for credentials
        auth_url, flow = calendar_sync.get_auth_url()
        credentials = calendar_sync.get_credentials_from_code(code, flow)

        # Save credentials
        db.save_user_preferences(
            user_id='default',
            google_credentials=json.dumps(credentials)
        )

        # Redirect back to main app
        return redirect('/?calendar_connected=true')

    except Exception as e:
        import traceback
        traceback.print_exc()
        return f"Error: {str(e)}", 500


@app.route('/api/auth/status')
def auth_status():
    """Check if user has connected Google Calendar"""
    try:
        prefs = db.get_user_preferences('default')
        connected = bool(prefs and prefs.get('google_credentials'))

        return jsonify({
            'calendar_connected': connected,
            'user_preferences': prefs
        })

    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/preferences', methods=['GET', 'POST'])
def preferences():
    """Get or update user preferences"""
    if request.method == 'GET':
        try:
            prefs = db.get_user_preferences('default')
            return jsonify(prefs or {})
        except Exception as e:
            return jsonify({'error': str(e)}), 500

    elif request.method == 'POST':
        try:
            data = request.json
            db.save_user_preferences('default', **data)
            return jsonify({'success': True})
        except Exception as e:
            return jsonify({'error': str(e)}), 500


if __name__ == '__main__':
    # Initialize database on startup
    print("Initializing database...")
    db.init_db()

    print("Starting Parking Rotation Manager...")
    print("Visit http://localhost:5000 to use the application")

    app.run(debug=True, host='0.0.0.0', port=5000)

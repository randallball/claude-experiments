# 🚗 Parking Rotation Manager

A smart web application that helps you manage parking in Boston/Cambridge by automatically generating optimal parking rotation schedules based on street cleaning rules and syncing them to your Google Calendar with reminders.

## Features

- **Smart Address Input**: Enter your home address near HBS campus area
- **Intelligent Rotation Generation**: Analyzes street cleaning schedules for nearby streets
- **Google Calendar Integration**: Automatically creates calendar events with reminders
- **Clear Instructions**: Each event includes exactly where to park and when to move
- **Recurring Events Support**: Accounts for farmers markets, street fairs, and other events
- **Mobile-Friendly**: Responsive design works on all devices

## Quick Start

### Prerequisites

- Python 3.11+
- Google Cloud Project with Calendar API enabled
- Docker & Docker Compose (optional, for containerized deployment)

### Setup Instructions

#### 1. Clone the Repository

```bash
cd parking-rotation-manager
```

#### 2. Set Up Google Calendar API

1. Go to [Google Cloud Console](https://console.cloud.google.com/)
2. Create a new project (or use existing one)
3. Enable the Google Calendar API:
   - Go to "APIs & Services" > "Library"
   - Search for "Google Calendar API"
   - Click "Enable"
4. Create OAuth 2.0 credentials:
   - Go to "APIs & Services" > "Credentials"
   - Click "Create Credentials" > "OAuth client ID"
   - Choose "Web application"
   - Add authorized redirect URI: `http://localhost:5000/oauth2callback`
   - Save your Client ID and Client Secret

#### 3. Configure Environment Variables

```bash
cp .env.example .env
```

Edit `.env` and add your Google credentials:

```
FLASK_SECRET_KEY=your-random-secret-key-here
GOOGLE_CLIENT_ID=your-client-id.apps.googleusercontent.com
GOOGLE_CLIENT_SECRET=your-client-secret
FLASK_ENV=development
```

#### 4. Install Dependencies

**Option A: Local Python Environment**

```bash
# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

**Option B: Docker (Recommended)**

```bash
docker-compose build
```

#### 5. Initialize Database with Sample Data

```bash
# If using local Python
python seed_data.py

# If using Docker
docker-compose run web python seed_data.py
```

This will populate the database with parking rules for streets near HBS campus including:
- Brighton Ave
- Western Ave
- N Harvard St
- Cambridge St
- Harvard Ave
- And more!

#### 6. Run the Application

**Option A: Local Python**

```bash
python app.py
```

**Option B: Docker**

```bash
docker-compose up
```

The application will be available at: **http://localhost:5000**

## Usage Guide

### Step 1: Connect Google Calendar

1. Click "Connect Google Calendar" button
2. Sign in with your Google account
3. Authorize the application to access your calendar

### Step 2: Enter Your Address

1. Enter your home address or typical parking location
   - Example: "117 Western Ave, Boston, MA"
   - Example: "Harvard Business School, Boston"
2. Optionally specify your current parking location
3. Choose how far ahead to generate the schedule (default: 30 days)

### Step 3: Review Generated Rotation

The app will:
- Analyze nearby streets with parking rules
- Generate an optimal rotation schedule
- Show you a timeline of where to park and when to move
- Display clear instructions for each move

### Step 4: Approve & Sync to Calendar

1. Review the rotation schedule
2. Click "Approve & Add to Calendar"
3. Calendar events will be created with:
   - Event titles showing the parking location
   - Detailed instructions in the description
   - Reminders 24 hours and 2 hours before each move
   - Links to Google Maps for easy navigation

## Project Structure

```
parking-rotation-manager/
├── app.py                  # Main Flask application
├── config.py              # Configuration settings
├── database.py            # Database models and queries
├── rotation_engine.py     # Parking rotation algorithm
├── calendar_sync.py       # Google Calendar integration
├── seed_data.py          # Database seeding script
├── requirements.txt      # Python dependencies
├── Dockerfile           # Docker configuration
├── docker-compose.yml   # Docker Compose configuration
├── templates/
│   └── index.html       # Main HTML template
├── static/
│   ├── style.css        # Styles
│   └── app.js          # Frontend JavaScript
└── README.md           # This file
```

## API Endpoints

### Core Endpoints

- `GET /` - Main application interface
- `GET /api/health` - Health check
- `POST /api/geocode` - Geocode an address
- `GET /api/streets` - Get all streets with parking rules
- `POST /api/streets/nearby` - Get streets near a location
- `POST /api/rotation/generate` - Generate parking rotation
- `GET /api/rotation/<id>` - Get specific rotation
- `POST /api/rotation/<id>/approve` - Approve and sync to calendar

### Auth Endpoints

- `GET /api/auth/google` - Initiate Google OAuth flow
- `GET /oauth2callback` - OAuth callback handler
- `GET /api/auth/status` - Check calendar connection status
- `GET/POST /api/preferences` - User preferences

## Data Sources

The application includes street cleaning data for:

### Boston/Allston Area
- Street cleaning schedules (typically bi-weekly)
- Parking restrictions near Harvard Stadium
- Commercial district rules (Brighton Ave, Harvard Ave)

### Cambridge Area
- Street cleaning schedules
- HBS campus area (Western Ave)
- Residential parking rules

### Recurring Events
- Cambridge Farmers Market (Sundays)
- Harvard Stadium events (Saturdays during season)

## Customization

### Adding New Streets

You can add more streets by editing `seed_data.py` or using the database directly:

```python
from database import Database
db = Database()

# Add a street
street_id = db.add_street(
    name='New Street',
    city='Boston',
    side='North',
    latitude=42.3551,
    longitude=-71.0656
)

# Add a parking rule
db.add_parking_rule(
    street_id=street_id,
    rule_type='street_cleaning',
    description='No parking 8am-11am',
    day_of_week=1,  # 0=Monday, 1=Tuesday, etc.
    start_time='08:00',
    end_time='11:00',
    week_of_month=2  # 2nd week of month
)
```

### Modifying Rotation Preferences

Edit `config.py` to change default settings:

```python
DEFAULT_REMINDER_HOURS = [24, 2]  # Hours before move time
MAX_DAYS_SAME_SPOT = 3           # Days before rotating
MAX_WALK_DISTANCE = 0.5          # Maximum walk distance in miles
```

## Troubleshooting

### "Address not found" Error

- Make sure to include city (Boston or Cambridge) in the address
- Try a more specific address (include street number)
- Use a landmark: "Harvard Business School" or "Harvard Stadium"

### Calendar Events Not Creating

- Verify Google Calendar API is enabled in Google Cloud Console
- Check that OAuth redirect URI matches exactly: `http://localhost:5000/oauth2callback`
- Reconnect your Google Calendar from the app
- Check browser console for errors

### No Streets Found in Area

- The database currently covers HBS/Allston/Cambridge area
- Run `python seed_data.py` to populate sample data
- Add streets for your specific area using the database functions

### Database Issues

```bash
# Reset database
rm parking_rotation.db
python seed_data.py
```

## Future Enhancements

- [ ] SMS/Email reminders in addition to calendar
- [ ] "Where's my car?" lookup feature
- [ ] Crowd-sourced parking rule updates
- [ ] Mobile app (iOS/Android)
- [ ] Weather-based recommendations
- [ ] Parking availability predictions
- [ ] Integration with parking apps
- [ ] Support for more cities

## Development

### Running Tests

```bash
# Install dev dependencies
pip install pytest pytest-cov

# Run tests
pytest

# With coverage
pytest --cov=. --cov-report=html
```

### Database Schema

The application uses SQLite with the following main tables:

- `streets` - Street information with coordinates
- `parking_rules` - Parking restrictions and cleaning schedules
- `recurring_events` - Special events that affect parking
- `parking_rotations` - Generated rotation schedules
- `user_preferences` - User settings and credentials

## Contributing

Contributions are welcome! Please feel free to submit a Pull Request.

## License

MIT License - feel free to use this for your own parking management needs!

## Support

For issues, questions, or suggestions:
- Open an issue on GitHub
- Check existing issues for solutions

## Acknowledgments

- Boston Public Works for street cleaning schedule data
- Cambridge DPW for parking information
- Google Calendar API for calendar integration

---

**Note**: This is an MVP focused on the HBS/Allston/Cambridge area. Parking rules are based on typical schedules but should be verified with official city sources. Always check posted signs before parking.

## Screenshots

### Main Interface
Enter your address and generate a personalized parking rotation schedule.

### Rotation Timeline
Review your parking schedule with clear, actionable instructions for each move.

### Google Calendar Integration
Events automatically appear in your calendar with reminders before each required move.

---

Happy parking! 🚗 Never get another parking ticket again!

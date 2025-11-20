# Quick Start Guide - Parking Rotation Manager

Get up and running in 5 minutes!

## Prerequisites

- Python 3.11+ installed
- Google account for calendar integration

## Setup Steps

### 1. Get Google Calendar API Credentials (5 minutes)

1. Visit: https://console.cloud.google.com/
2. Create a new project: "Parking Rotation Manager"
3. Enable Google Calendar API:
   - Click "Enable APIs and Services"
   - Search "Google Calendar API"
   - Click "Enable"
4. Create credentials:
   - Go to "Credentials" tab
   - Click "Create Credentials" → "OAuth client ID"
   - Application type: "Web application"
   - Name: "Parking Rotation Manager"
   - Authorized redirect URIs: `http://localhost:5000/oauth2callback`
   - Click "Create"
   - **Copy your Client ID and Client Secret**

### 2. Configure the Application

```bash
cd parking-rotation-manager

# Copy environment template
cp .env.example .env

# Edit .env and add your credentials
# Replace the following lines with your values:
GOOGLE_CLIENT_ID=your-client-id-here.apps.googleusercontent.com
GOOGLE_CLIENT_SECRET=your-client-secret-here
FLASK_SECRET_KEY=any-random-string-here
```

### 3. Install and Run

**Option A: Quick Start Script (Recommended)**

```bash
# Make script executable
chmod +x run.sh

# Run the application
./run.sh
```

**Option B: Manual Steps**

```bash
# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Initialize database with sample data
python seed_data.py

# Start the application
python app.py
```

**Option C: Docker**

```bash
# Build and run
docker-compose up
```

### 4. Open the Application

Visit: **http://localhost:5000**

## First Use

1. **Connect Calendar**
   - Click "Connect Google Calendar"
   - Sign in and authorize

2. **Enter Address**
   - Example: "117 Western Ave, Boston, MA"
   - Or: "Harvard Business School"

3. **Generate Rotation**
   - Choose duration (30 days recommended)
   - Click "Generate Parking Rotation"

4. **Review & Approve**
   - Review the schedule
   - Click "Approve & Add to Calendar"

5. **Done!**
   - Check your Google Calendar
   - You'll see parking events with reminders

## Test Addresses

Try these addresses near HBS campus:

- `117 Western Ave, Boston, MA` - Near HBS campus
- `350 N Harvard St, Boston, MA` - Near Harvard Stadium
- `175 Brighton Ave, Boston, MA` - Allston area
- `Harvard Business School, Boston` - HBS main campus

## Sample Streets Included

The database includes parking rules for:

- Brighton Ave (North & South sides)
- Western Ave (North & South sides)
- N Harvard St (East & West sides)
- Cambridge St (North & South sides)
- Harvard Ave (East & West sides)
- And more nearby streets!

## Troubleshooting

### Can't connect to Google Calendar?
- Double-check your Client ID and Client Secret in `.env`
- Verify redirect URI is exactly: `http://localhost:5000/oauth2callback`
- Make sure Google Calendar API is enabled

### No streets found?
- Run `python seed_data.py` to populate sample data
- Use addresses near HBS/Allston/Cambridge area

### Database errors?
```bash
# Reset database
rm parking_rotation.db
python seed_data.py
```

### Port already in use?
```bash
# Kill any process on port 5000
lsof -ti:5000 | xargs kill -9
```

## What's Next?

- Add your own street data (see README.md)
- Customize rotation preferences (see config.py)
- Deploy to a server for remote access
- Share with friends who park in the area!

## Need Help?

- Check the full [README.md](README.md) for detailed documentation
- Review the [API endpoints](#api-endpoints) in README
- Check the console logs for errors

---

**You're all set!** The app will help you never miss street cleaning day again. 🚗✨

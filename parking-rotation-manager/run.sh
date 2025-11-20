#!/bin/bash

# Parking Rotation Manager - Startup Script

echo "🚗 Parking Rotation Manager - Starting up..."
echo ""

# Check if .env exists
if [ ! -f .env ]; then
    echo "⚠️  .env file not found. Creating from template..."
    cp .env.example .env
    echo "✓ Created .env file"
    echo ""
    echo "⚠️  IMPORTANT: Please edit .env and add your Google Calendar credentials:"
    echo "   - GOOGLE_CLIENT_ID"
    echo "   - GOOGLE_CLIENT_SECRET"
    echo ""
    echo "Press Enter to continue or Ctrl+C to exit and configure .env first..."
    read
fi

# Check if database exists
if [ ! -f parking_rotation.db ]; then
    echo "📦 Database not found. Initializing with sample data..."
    python seed_data.py
    echo ""
fi

# Start the application
echo "🚀 Starting Parking Rotation Manager..."
echo "📍 Application will be available at: http://localhost:5000"
echo ""
echo "Press Ctrl+C to stop the server"
echo ""

python app.py

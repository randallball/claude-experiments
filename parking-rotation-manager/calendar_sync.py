from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import Flow
from google.auth.transport.requests import Request
from googleapiclient.discovery import build
from datetime import datetime, timedelta
import json
import os

class GoogleCalendarSync:
    """
    Handles Google Calendar OAuth and event synchronization
    """

    def __init__(self, client_id, client_secret, redirect_uri, scopes):
        self.client_id = client_id
        self.client_secret = client_secret
        self.redirect_uri = redirect_uri
        self.scopes = scopes

    def get_auth_url(self, state=None):
        """
        Get the Google OAuth authorization URL
        """
        flow = Flow.from_client_config(
            {
                "web": {
                    "client_id": self.client_id,
                    "client_secret": self.client_secret,
                    "auth_uri": "https://accounts.google.com/o/oauth2/auth",
                    "token_uri": "https://oauth2.googleapis.com/token",
                    "redirect_uris": [self.redirect_uri]
                }
            },
            scopes=self.scopes,
            redirect_uri=self.redirect_uri
        )

        auth_url, _ = flow.authorization_url(
            access_type='offline',
            include_granted_scopes='true',
            state=state,
            prompt='consent'
        )

        return auth_url, flow

    def get_credentials_from_code(self, code, flow):
        """
        Exchange authorization code for credentials
        """
        flow.fetch_token(code=code)
        credentials = flow.credentials

        return {
            'token': credentials.token,
            'refresh_token': credentials.refresh_token,
            'token_uri': credentials.token_uri,
            'client_id': credentials.client_id,
            'client_secret': credentials.client_secret,
            'scopes': credentials.scopes
        }

    def get_service(self, credentials_dict):
        """
        Get Google Calendar service
        """
        credentials = Credentials(
            token=credentials_dict.get('token'),
            refresh_token=credentials_dict.get('refresh_token'),
            token_uri=credentials_dict.get('token_uri'),
            client_id=credentials_dict.get('client_id'),
            client_secret=credentials_dict.get('client_secret'),
            scopes=credentials_dict.get('scopes')
        )

        # Refresh if needed
        if credentials.expired and credentials.refresh_token:
            credentials.refresh(Request())
            # Update stored credentials
            credentials_dict['token'] = credentials.token

        service = build('calendar', 'v3', credentials=credentials)
        return service, credentials_dict

    def create_parking_events(self, rotation_data, credentials_dict, calendar_id='primary'):
        """
        Create Google Calendar events for parking rotation

        Args:
            rotation_data: List of parking rotation entries
            credentials_dict: Google OAuth credentials
            calendar_id: Calendar ID to create events in

        Returns:
            List of created event IDs
        """
        service, updated_creds = self.get_service(credentials_dict)

        created_events = []

        for i, entry in enumerate(rotation_data):
            # Create an event for each parking move
            event = self._build_calendar_event(entry, i, rotation_data)

            try:
                created_event = service.events().insert(
                    calendarId=calendar_id,
                    body=event
                ).execute()

                created_events.append({
                    'rotation_entry': entry,
                    'event_id': created_event['id'],
                    'event_link': created_event.get('htmlLink')
                })

            except Exception as e:
                print(f"Error creating event: {e}")
                continue

        return created_events, updated_creds

    def _build_calendar_event(self, entry, index, all_entries):
        """
        Build a Google Calendar event from a rotation entry
        """
        # Parse dates
        park_date = datetime.fromisoformat(entry['date'])
        park_until = datetime.fromisoformat(entry['park_until']) if isinstance(entry['park_until'], str) else entry['park_until']

        # Event title
        title = f"🚗 Move Car: {entry['street_name']}"

        # Event description with clear instructions
        description = self._build_event_description(entry, index, all_entries)

        # Event time - set reminder for when you need to move
        # Create an all-day event starting on park date
        event = {
            'summary': title,
            'description': description,
            'start': {
                'date': park_date.strftime('%Y-%m-%d'),
                'timeZone': 'America/New_York',
            },
            'end': {
                'date': park_date.strftime('%Y-%m-%d'),
                'timeZone': 'America/New_York',
            },
            'reminders': {
                'useDefault': False,
                'overrides': [
                    {'method': 'popup', 'minutes': 120},  # 2 hours before move time
                    {'method': 'popup', 'minutes': 24 * 60},  # 24 hours before
                ],
            },
            'colorId': '11',  # Red color for parking events
        }

        # If we have a specific move time, create a timed event instead
        if isinstance(park_until, datetime):
            # Create event for the move time
            move_event_start = park_until - timedelta(hours=1)  # 1 hour before deadline

            event['start'] = {
                'dateTime': move_event_start.isoformat(),
                'timeZone': 'America/New_York',
            }
            event['end'] = {
                'dateTime': park_until.isoformat(),
                'timeZone': 'America/New_York',
            }

        return event

    def _build_event_description(self, entry, index, all_entries):
        """Build detailed event description"""
        lines = []

        lines.append("🚗 PARKING ROTATION REMINDER")
        lines.append("")
        lines.append(f"📍 Current Location: {entry.get('move_from', 'Unknown')}")
        lines.append(f"📍 Move To: {entry['street_name']}")

        if entry.get('side'):
            lines.append(f"   Side: {entry['side']}")

        lines.append("")
        lines.append(f"⏰ Action Required By: {entry['park_until']}")
        lines.append("")

        if entry.get('reason'):
            lines.append(f"ℹ️ Reason: {entry['reason']}")
            lines.append("")

        lines.append("📝 Instructions:")
        lines.append(entry['instructions'])
        lines.append("")

        # Add map links if we have coordinates
        if entry.get('latitude') and entry.get('longitude'):
            maps_url = f"https://www.google.com/maps/search/?api=1&query={entry['latitude']},{entry['longitude']}"
            lines.append(f"🗺️ Map: {maps_url}")
            lines.append("")

        # Add context about next move
        if index + 1 < len(all_entries):
            next_entry = all_entries[index + 1]
            lines.append(f"Next Move: {next_entry['street_name']} on {next_entry['date']}")

        return "\n".join(lines)

    def delete_parking_events(self, event_ids, credentials_dict, calendar_id='primary'):
        """Delete parking events from calendar"""
        service, updated_creds = self.get_service(credentials_dict)

        deleted = []
        for event_id in event_ids:
            try:
                service.events().delete(
                    calendarId=calendar_id,
                    eventId=event_id
                ).execute()
                deleted.append(event_id)
            except Exception as e:
                print(f"Error deleting event {event_id}: {e}")

        return deleted, updated_creds

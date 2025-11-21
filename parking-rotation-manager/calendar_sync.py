from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import Flow
from google.auth.transport.requests import Request
from googleapiclient.discovery import build
from datetime import datetime, timedelta
import json
import os
from zoneinfo import ZoneInfo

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
        print(f"Getting calendar service...")
        print(f"Calendar ID: {calendar_id}")
        service, updated_creds = self.get_service(credentials_dict)

        created_events = []

        print(f"Creating events for {len(rotation_data)} parking moves...")

        for i, entry in enumerate(rotation_data):
            try:
                # Create an event for each parking move
                street_name = entry.get('street_name', 'Unknown')
                print(f"Building event {i+1}/{len(rotation_data)} for {street_name}")
                event = self._build_calendar_event(entry, i, rotation_data)

                # Debug calendar ID
                print(f"Calendar ID type: {type(calendar_id)}")
                print(f"Calendar ID value: {repr(calendar_id)}")
                print(f"Calendar ID is None: {calendar_id is None}")
                print(f"Event keys: {list(event.keys())}")

                # Use explicit calendar ID
                cal_id = str(calendar_id) if calendar_id else 'primary'
                print(f"Using calendar_id: '{cal_id}'")

                created_event = service.events().insert(
                    calendarId=cal_id,
                    body=event
                ).execute()

                print(f"[OK] Event created: {created_event['id']}")
                created_events.append({
                    'rotation_entry': entry,
                    'event_id': created_event['id'],
                    'event_link': created_event.get('htmlLink')
                })

            except Exception as e:
                print(f"[ERROR] Failed to create event for {entry.get('street_name', 'Unknown')}: {e}")
                import traceback
                traceback.print_exc()
                continue

        print(f"Finished: Created {len(created_events)} events successfully")

        return created_events, updated_creds

    def _build_calendar_event(self, entry, index, all_entries):
        """
        Build a Google Calendar event from a rotation entry

        The entry describes where you're parking NOW and when you need to LEAVE.
        The calendar event should remind you to LEAVE this spot and move to the NEXT spot.
        """
        # Parse dates and ensure they're timezone-aware
        park_date_str = entry['date']
        park_until_str = entry['park_until'] if isinstance(entry['park_until'], str) else entry['park_until'].isoformat()

        # Parse park_date (might be just a date string like "2025-12-03")
        if 'T' in park_date_str:
            park_date = datetime.fromisoformat(park_date_str)
        else:
            # Just a date, convert to datetime at midnight Eastern
            park_date = datetime.fromisoformat(park_date_str + 'T00:00:00').replace(tzinfo=ZoneInfo('America/New_York'))

        # Ensure park_date is timezone-aware
        if park_date.tzinfo is None:
            park_date = park_date.replace(tzinfo=ZoneInfo('America/New_York'))

        # Parse park_until
        if isinstance(park_until_str, str):
            park_until = datetime.fromisoformat(park_until_str)
        else:
            park_until = park_until_str

        # Ensure park_until is timezone-aware
        if park_until.tzinfo is None:
            park_until = park_until.replace(tzinfo=ZoneInfo('America/New_York'))
        else:
            # If it has a timezone, convert to America/New_York to ensure consistency
            park_until = park_until.astimezone(ZoneInfo('America/New_York'))

        print(f"\n=== DEBUG: Building event {index + 1} for {entry['street_name']} ===")
        print(f"  Entry data: {entry}")
        print(f"  park_date (when parked): {park_date}")
        print(f"  park_until (when to move): {park_until}")
        print(f"  park_until ISO with TZ: {park_until.isoformat()}")
        print(f"  park_until date only: {park_until.date()}")
        print(f"  park_until time: {park_until.time()}")

        # Event title - show where you need to move TO (next location)
        if index + 1 < len(all_entries):
            next_entry = all_entries[index + 1]
            title = f"Move Car to {next_entry['street_name']}"
        else:
            title = f"Move Car from {entry['street_name']}"

        # Event description with clear instructions
        description = self._build_event_description(entry, index, all_entries)

        # Event time - set reminder for when you need to move
        # Use park_until date for the event (when you need to move)
        if isinstance(park_until, datetime):
            # Create a timed event for the move time
            move_event_start = park_until - timedelta(hours=1)  # 1 hour before deadline

            print(f"  move_event_start: {move_event_start}")
            print(f"  move_event_start ISO: {move_event_start.isoformat()}")
            print(f"  Event will appear on calendar date: {move_event_start.date()}")

            event = {
                'summary': title,
                'description': description,
                'start': {
                    'dateTime': move_event_start.isoformat(),
                    'timeZone': 'America/New_York'  # Explicitly specify timezone
                },
                'end': {
                    'dateTime': park_until.isoformat(),
                    'timeZone': 'America/New_York'  # Explicitly specify timezone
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
            print(f"  Final event summary: {event['summary']}")
            print(f"  Final event start: {event['start']}")
            print(f"=== END DEBUG ===\n")
        else:
            # Fall back to all-day event on park_until date if we can't parse it
            event = {
                'summary': title,
                'description': description,
                'start': {
                    'date': park_until if isinstance(park_until, str) else park_date.strftime('%Y-%m-%d'),
                    'timeZone': 'America/New_York',
                },
                'end': {
                    'date': park_until if isinstance(park_until, str) else park_date.strftime('%Y-%m-%d'),
                    'timeZone': 'America/New_York',
                },
                'reminders': {
                    'useDefault': False,
                    'overrides': [
                        {'method': 'popup', 'minutes': 120},
                        {'method': 'popup', 'minutes': 24 * 60},
                    ],
                },
                'colorId': '11',  # Red color for parking events
            }

        return event

    def _build_event_description(self, entry, index, all_entries):
        """Build detailed event description

        The entry describes where you're currently parked and when you need to leave.
        The event description should tell you where to move FROM and where to move TO.
        """
        lines = []

        lines.append("🚗 PARKING ROTATION REMINDER")
        lines.append("")
        lines.append(f"📍 Current Location: {entry['street_name']}")
        if entry.get('side'):
            lines.append(f"   Side: {entry['side']}")

        # Show where to move TO (next entry)
        if index + 1 < len(all_entries):
            next_entry = all_entries[index + 1]
            lines.append(f"📍 Move To: {next_entry['street_name']}")
            if next_entry.get('side'):
                lines.append(f"   Side: {next_entry['side']}")

            # Add map link for the destination
            if next_entry.get('latitude') and next_entry.get('longitude'):
                maps_url = f"https://www.google.com/maps/search/?api=1&query={next_entry['latitude']},{next_entry['longitude']}"
                lines.append(f"   🗺️ Map: {maps_url}")

        lines.append("")
        lines.append(f"⏰ Action Required By: {entry['park_until']}")
        lines.append("")

        # Show why you need to move (reason for current spot ending)
        if entry.get('reason'):
            lines.append(f"ℹ️ Reason: {entry['reason']}")
            lines.append("")

        lines.append("📝 Instructions:")
        if index + 1 < len(all_entries):
            next_entry = all_entries[index + 1]
            lines.append(f"Move from {entry['street_name']} to {next_entry['street_name']}")
        else:
            lines.append(f"Move from {entry['street_name']}")
        lines.append("")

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

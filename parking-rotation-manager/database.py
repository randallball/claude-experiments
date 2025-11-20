import sqlite3
from datetime import datetime, time, date
import json

class Database:
    def __init__(self, db_path='parking_rotation.db'):
        self.db_path = db_path
        self.init_db()

    @staticmethod
    def json_serial(obj):
        """JSON serializer for objects not serializable by default json code"""
        if isinstance(obj, (datetime, date)):
            return obj.isoformat()
        raise TypeError(f"Type {type(obj)} not serializable")

    def get_connection(self):
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def init_db(self):
        """Initialize the database with required tables"""
        conn = self.get_connection()
        cursor = conn.cursor()

        # Streets table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS streets (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                city TEXT NOT NULL,
                side TEXT,
                latitude REAL,
                longitude REAL,
                notes TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')

        # Parking rules table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS parking_rules (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                street_id INTEGER NOT NULL,
                rule_type TEXT NOT NULL,
                day_of_week INTEGER,
                start_time TEXT,
                end_time TEXT,
                frequency TEXT,
                week_of_month INTEGER,
                description TEXT NOT NULL,
                active INTEGER DEFAULT 1,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (street_id) REFERENCES streets(id)
            )
        ''')

        # Recurring events table (farmers markets, street fairs, etc.)
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS recurring_events (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                location TEXT NOT NULL,
                latitude REAL,
                longitude REAL,
                day_of_week INTEGER,
                start_time TEXT,
                end_time TEXT,
                start_date TEXT,
                end_date TEXT,
                description TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')

        # User preferences table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS user_preferences (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id TEXT DEFAULT 'default',
                home_address TEXT,
                home_latitude REAL,
                home_longitude REAL,
                calendar_id TEXT,
                google_credentials TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')

        # Parking rotations table (generated schedules)
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS parking_rotations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id TEXT DEFAULT 'default',
                current_street TEXT,
                rotation_data TEXT,
                status TEXT DEFAULT 'pending',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                approved_at TIMESTAMP,
                synced_to_calendar INTEGER DEFAULT 0
            )
        ''')

        conn.commit()
        conn.close()

    def add_street(self, name, city, side=None, latitude=None, longitude=None, notes=None):
        """Add a street to the database"""
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('''
            INSERT INTO streets (name, city, side, latitude, longitude, notes)
            VALUES (?, ?, ?, ?, ?, ?)
        ''', (name, city, side, latitude, longitude, notes))
        conn.commit()
        street_id = cursor.lastrowid
        conn.close()
        return street_id

    def add_parking_rule(self, street_id, rule_type, description, day_of_week=None,
                        start_time=None, end_time=None, frequency=None, week_of_month=None):
        """Add a parking rule for a street"""
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('''
            INSERT INTO parking_rules
            (street_id, rule_type, day_of_week, start_time, end_time, frequency, week_of_month, description)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        ''', (street_id, rule_type, day_of_week, start_time, end_time, frequency, week_of_month, description))
        conn.commit()
        rule_id = cursor.lastrowid
        conn.close()
        return rule_id

    def get_streets_near_location(self, latitude, longitude, radius=0.5):
        """Get streets within a certain radius of a location"""
        conn = self.get_connection()
        cursor = conn.cursor()

        # Simple distance calculation (approximate)
        # For more accuracy, you'd use a proper geospatial query
        cursor.execute('''
            SELECT s.*,
                   (SELECT COUNT(*) FROM parking_rules WHERE street_id = s.id AND active = 1) as rule_count
            FROM streets s
            WHERE s.latitude IS NOT NULL AND s.longitude IS NOT NULL
            ORDER BY
                ((s.latitude - ?) * (s.latitude - ?) +
                 (s.longitude - ?) * (s.longitude - ?))
            LIMIT 50
        ''', (latitude, latitude, longitude, longitude))

        streets = [dict(row) for row in cursor.fetchall()]
        conn.close()
        return streets

    def get_parking_rules_for_street(self, street_id):
        """Get all parking rules for a specific street"""
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('''
            SELECT * FROM parking_rules
            WHERE street_id = ? AND active = 1
            ORDER BY day_of_week, start_time
        ''', (street_id,))
        rules = [dict(row) for row in cursor.fetchall()]
        conn.close()
        return rules

    def get_all_streets_with_rules(self):
        """Get all streets with their parking rules"""
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('''
            SELECT s.*, COUNT(pr.id) as rule_count
            FROM streets s
            LEFT JOIN parking_rules pr ON s.id = pr.street_id AND pr.active = 1
            GROUP BY s.id
            HAVING rule_count > 0
            ORDER BY s.city, s.name
        ''')
        streets = [dict(row) for row in cursor.fetchall()]
        conn.close()

        # Get rules for each street
        for street in streets:
            street['rules'] = self.get_parking_rules_for_street(street['id'])

        return streets

    def add_recurring_event(self, name, location, day_of_week, start_time, end_time,
                          latitude=None, longitude=None, start_date=None, end_date=None, description=None):
        """Add a recurring event that affects parking"""
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('''
            INSERT INTO recurring_events
            (name, location, latitude, longitude, day_of_week, start_time, end_time, start_date, end_date, description)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (name, location, latitude, longitude, day_of_week, start_time, end_time, start_date, end_date, description))
        conn.commit()
        event_id = cursor.lastrowid
        conn.close()
        return event_id

    def get_recurring_events(self):
        """Get all recurring events"""
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM recurring_events ORDER BY day_of_week, start_time')
        events = [dict(row) for row in cursor.fetchall()]
        conn.close()
        return events

    def save_user_preferences(self, user_id='default', **kwargs):
        """Save or update user preferences"""
        conn = self.get_connection()
        cursor = conn.cursor()

        # Check if preferences exist
        cursor.execute('SELECT id FROM user_preferences WHERE user_id = ?', (user_id,))
        existing = cursor.fetchone()

        if existing:
            # Update
            set_clause = ', '.join([f'{key} = ?' for key in kwargs.keys()])
            values = list(kwargs.values()) + [user_id]
            cursor.execute(f'''
                UPDATE user_preferences
                SET {set_clause}, updated_at = CURRENT_TIMESTAMP
                WHERE user_id = ?
            ''', values)
        else:
            # Insert
            columns = ', '.join(['user_id'] + list(kwargs.keys()))
            placeholders = ', '.join(['?'] * (len(kwargs) + 1))
            values = [user_id] + list(kwargs.values())
            cursor.execute(f'''
                INSERT INTO user_preferences ({columns})
                VALUES ({placeholders})
            ''', values)

        conn.commit()
        conn.close()

    def get_user_preferences(self, user_id='default'):
        """Get user preferences"""
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM user_preferences WHERE user_id = ?', (user_id,))
        prefs = cursor.fetchone()
        conn.close()
        return dict(prefs) if prefs else None

    def save_rotation(self, user_id, current_street, rotation_data, status='pending'):
        """Save a parking rotation schedule"""
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('''
            INSERT INTO parking_rotations (user_id, current_street, rotation_data, status)
            VALUES (?, ?, ?, ?)
        ''', (user_id, current_street, json.dumps(rotation_data, default=self.json_serial), status))
        conn.commit()
        rotation_id = cursor.lastrowid
        conn.close()
        return rotation_id

    def get_rotation(self, rotation_id):
        """Get a specific rotation"""
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM parking_rotations WHERE id = ?', (rotation_id,))
        rotation = cursor.fetchone()
        conn.close()
        if rotation:
            rotation = dict(rotation)
            rotation['rotation_data'] = json.loads(rotation['rotation_data'])
        return rotation

    def update_rotation_status(self, rotation_id, status, synced_to_calendar=None):
        """Update rotation status"""
        conn = self.get_connection()
        cursor = conn.cursor()
        if synced_to_calendar is not None:
            cursor.execute('''
                UPDATE parking_rotations
                SET status = ?, synced_to_calendar = ?, approved_at = CURRENT_TIMESTAMP
                WHERE id = ?
            ''', (status, synced_to_calendar, rotation_id))
        else:
            cursor.execute('''
                UPDATE parking_rotations
                SET status = ?
                WHERE id = ?
            ''', (status, rotation_id))
        conn.commit()
        conn.close()

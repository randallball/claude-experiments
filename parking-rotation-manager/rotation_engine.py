from datetime import datetime, timedelta, time as dt_time
from typing import List, Dict, Optional
import calendar
from zoneinfo import ZoneInfo

class ParkingRotationEngine:
    """
    Engine for generating optimal parking rotation schedules
    """

    def __init__(self, streets_data, recurring_events=None, preferences=None):
        """
        Args:
            streets_data: List of streets with their parking rules
            recurring_events: List of recurring events that affect parking
            preferences: User preferences for rotation generation
        """
        self.streets_data = streets_data
        self.recurring_events = recurring_events or []
        self.preferences = preferences or {}

    def generate_rotation(self, start_date: datetime, days: int = 30) -> List[Dict]:
        """
        Generate a parking rotation schedule

        Returns a list of parking assignments:
        [
            {
                'date': '2024-01-15',
                'street_name': 'Brighton Ave',
                'side': 'North',
                'park_until': '2024-01-17 08:00',
                'move_to': 'Western Ave',
                'reason': 'Street cleaning on Brighton Ave',
                'instructions': 'Move from Brighton Ave to Western Ave by 8:00 AM'
            },
            ...
        ]
        """
        rotation = []
        current_date = start_date.date() if isinstance(start_date, datetime) else start_date
        end_date = current_date + timedelta(days=days)

        # Build a calendar of restrictions for each street
        street_restrictions = self._build_restriction_calendar(current_date, end_date)

        # Find optimal parking spots for each day
        current_street = None
        current_street_id = None
        days_at_current = 0
        max_days_same_spot = self.preferences.get('max_days_same_spot', 14)

        while current_date < end_date:
            # Check if we need to move due to restriction
            needs_move = False
            move_reason = None

            if current_street_id:
                # Check if current spot has a restriction today
                restrictions = street_restrictions.get(current_street_id, {}).get(current_date, [])
                if restrictions:
                    needs_move = True
                    move_reason = restrictions[0]['description']
                # Check if we've been here too long
                elif days_at_current >= max_days_same_spot:
                    needs_move = True
                    move_reason = f"Rotation after {max_days_same_spot} days"

            # If we need to move or don't have a spot, find a new one
            if needs_move or current_street_id is None:
                new_street = self._find_best_parking_spot(current_date, end_date, street_restrictions, current_street_id)

                if new_street:
                    # Calculate how long we can stay at the new spot
                    park_until = self._calculate_park_until(new_street['id'], current_date, street_restrictions)

                    rotation_entry = {
                        'date': current_date.isoformat(),
                        'street_id': new_street['id'],
                        'street_name': new_street['name'],
                        'city': new_street['city'],
                        'side': new_street.get('side', 'Either'),
                        'park_until': park_until.isoformat() if isinstance(park_until, datetime) else park_until,
                        'move_from': current_street,
                        'reason': move_reason or 'Initial parking',
                        'instructions': self._generate_instructions(current_street, new_street, park_until, move_reason),
                        'latitude': new_street.get('latitude'),
                        'longitude': new_street.get('longitude')
                    }

                    rotation.append(rotation_entry)

                    current_street = f"{new_street['name']} ({new_street.get('side', 'Either')} side)"
                    current_street_id = new_street['id']
                    days_at_current = 0

            days_at_current += 1
            current_date += timedelta(days=1)

        return rotation

    def _build_restriction_calendar(self, start_date, end_date) -> Dict[int, Dict]:
        """
        Build a calendar of parking restrictions for each street
        Returns: {street_id: {date: [restrictions]}}
        """
        calendar_dict = {}

        for street in self.streets_data:
            street_id = street['id']
            calendar_dict[street_id] = {}

            for rule in street.get('rules', []):
                # Generate dates for this rule
                current = start_date
                while current <= end_date:
                    if self._rule_applies_on_date(rule, current):
                        if current not in calendar_dict[street_id]:
                            calendar_dict[street_id][current] = []
                        calendar_dict[street_id][current].append(rule)
                    current += timedelta(days=1)

        return calendar_dict

    def _rule_applies_on_date(self, rule, date) -> bool:
        """Check if a parking rule applies on a specific date"""
        # Check day of week
        if rule.get('day_of_week') is not None:
            if date.weekday() != rule['day_of_week']:
                return False

        # Check week of month (e.g., 1st Tuesday, 2nd Wednesday)
        if rule.get('week_of_month') is not None:
            week_num = (date.day - 1) // 7 + 1
            if week_num != rule['week_of_month']:
                return False

        # Check frequency (weekly, monthly, etc.)
        if rule.get('frequency'):
            # For now, assume all rules with frequency apply
            # In production, you'd check against specific dates
            pass

        return True

    def _find_best_parking_spot(self, current_date, end_date, street_restrictions, avoid_street_id=None):
        """
        Find the best parking spot for a given date
        Prioritizes streets where you can park the longest without moving
        """
        best_street = None
        max_days = 0

        for street in self.streets_data:
            if street['id'] == avoid_street_id:
                continue  # Don't immediately return to same street

            # Calculate how many days we can park here
            days_available = 0
            check_date = current_date

            while check_date < end_date and days_available < 14:  # Look up to 14 days ahead (2 weeks)
                if check_date not in street_restrictions.get(street['id'], {}):
                    days_available += 1
                    check_date += timedelta(days=1)
                else:
                    break

            if days_available > max_days:
                max_days = days_available
                best_street = street

        return best_street

    def _calculate_park_until(self, street_id, start_date, street_restrictions):
        """Calculate when you need to move from a parking spot"""
        check_date = start_date + timedelta(days=1)
        max_check = start_date + timedelta(days=14)  # Look ahead 2 weeks

        while check_date < max_check:
            restrictions = street_restrictions.get(street_id, {}).get(check_date, [])
            if restrictions:
                # Found a restriction - need to move before this
                first_restriction = restrictions[0]
                restriction_time = first_restriction.get('start_time', '08:00')

                # Parse time and create timezone-aware datetime
                try:
                    hour, minute = map(int, restriction_time.split(':'))
                    naive_dt = datetime.combine(check_date, dt_time(hour, minute))
                    # Make timezone-aware for America/New_York (handles DST automatically)
                    move_by = naive_dt.replace(tzinfo=ZoneInfo('America/New_York'))
                    return move_by
                except:
                    # Fallback to 8 AM Eastern Time
                    naive_dt = datetime.combine(check_date, dt_time(8, 0))
                    return naive_dt.replace(tzinfo=ZoneInfo('America/New_York'))

            check_date += timedelta(days=1)

        # No restriction found in next 14 days (2 weeks) - return 2 weeks out at 8 AM Eastern
        naive_dt = datetime.combine(check_date, dt_time(8, 0))
        return naive_dt.replace(tzinfo=ZoneInfo('America/New_York'))

    def _generate_instructions(self, from_street, to_street, park_until, reason):
        """Generate clear, actionable instructions for the user"""
        if from_street:
            instruction = f"Move car from {from_street} to {to_street['name']}"
            if to_street.get('side'):
                instruction += f" ({to_street['side']} side)"
        else:
            instruction = f"Park on {to_street['name']}"
            if to_street.get('side'):
                instruction += f" ({to_street['side']} side)"

        if isinstance(park_until, datetime):
            instruction += f" - Move by {park_until.strftime('%A, %B %d at %I:%M %p')}"
        elif isinstance(park_until, str):
            try:
                park_dt = datetime.fromisoformat(park_until)
                instruction += f" - Move by {park_dt.strftime('%A, %B %d at %I:%M %p')}"
            except:
                instruction += f" - Move by {park_until}"

        if reason:
            instruction += f". Reason: {reason}"

        return instruction

    def optimize_rotation(self, rotation: List[Dict]) -> List[Dict]:
        """
        Optimize a rotation to minimize moves
        """
        # For MVP, return as-is
        # Future: merge consecutive days on same street, find patterns, etc.
        return rotation

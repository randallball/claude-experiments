"""
Seed database with parking rules for HBS/Allston/Cambridge area

This includes streets near Harvard Business School campus:
- Brighton Ave
- Western Ave
- N Harvard St
- Cambridge St
- And surrounding streets
"""

from database import Database
from datetime import time

def seed_hbs_area_data():
    """Seed parking data for HBS/Allston/Cambridge area"""
    db = Database()

    print("Seeding HBS area parking data...")

    # Brighton Ave (Allston)
    street_id = db.add_street(
        name='Brighton Ave',
        city='Allston',
        side='North',
        latitude=42.3534,
        longitude=-71.1364,
        notes='Main commercial street in Allston'
    )
    # Street cleaning: Tuesday 8am-11am (2nd & 4th Tuesday)
    db.add_parking_rule(
        street_id=street_id,
        rule_type='street_cleaning',
        description='Street cleaning - No parking 8am-11am',
        day_of_week=1,  # Tuesday (0=Monday)
        start_time='08:00',
        end_time='11:00',
        frequency='biweekly',
        week_of_month=2
    )
    db.add_parking_rule(
        street_id=street_id,
        rule_type='street_cleaning',
        description='Street cleaning - No parking 8am-11am',
        day_of_week=1,
        start_time='08:00',
        end_time='11:00',
        frequency='biweekly',
        week_of_month=4
    )

    # Brighton Ave South side
    street_id = db.add_street(
        name='Brighton Ave',
        city='Allston',
        side='South',
        latitude=42.3532,
        longitude=-71.1364,
        notes='Main commercial street in Allston'
    )
    # Street cleaning: Wednesday 8am-11am (2nd & 4th Wednesday)
    db.add_parking_rule(
        street_id=street_id,
        rule_type='street_cleaning',
        description='Street cleaning - No parking 8am-11am',
        day_of_week=2,  # Wednesday
        start_time='08:00',
        end_time='11:00',
        frequency='biweekly',
        week_of_month=2
    )
    db.add_parking_rule(
        street_id=street_id,
        rule_type='street_cleaning',
        description='Street cleaning - No parking 8am-11am',
        day_of_week=2,
        start_time='08:00',
        end_time='11:00',
        frequency='biweekly',
        week_of_month=4
    )

    # Western Ave (Cambridge/Allston border)
    street_id = db.add_street(
        name='Western Ave',
        city='Cambridge',
        side='North',
        latitude=42.3644,
        longitude=-71.1247,
        notes='Near HBS campus'
    )
    # Street cleaning: Thursday 8am-12pm (1st & 3rd Thursday)
    db.add_parking_rule(
        street_id=street_id,
        rule_type='street_cleaning',
        description='Street cleaning - No parking 8am-12pm',
        day_of_week=3,  # Thursday
        start_time='08:00',
        end_time='12:00',
        frequency='biweekly',
        week_of_month=1
    )
    db.add_parking_rule(
        street_id=street_id,
        rule_type='street_cleaning',
        description='Street cleaning - No parking 8am-12pm',
        day_of_week=3,
        start_time='08:00',
        end_time='12:00',
        frequency='biweekly',
        week_of_month=3
    )

    # Western Ave South side
    street_id = db.add_street(
        name='Western Ave',
        city='Cambridge',
        side='South',
        latitude=42.3642,
        longitude=-71.1247,
        notes='Near HBS campus'
    )
    # Street cleaning: Friday 8am-12pm (1st & 3rd Friday)
    db.add_parking_rule(
        street_id=street_id,
        rule_type='street_cleaning',
        description='Street cleaning - No parking 8am-12pm',
        day_of_week=4,  # Friday
        start_time='08:00',
        end_time='12:00',
        frequency='biweekly',
        week_of_month=1
    )
    db.add_parking_rule(
        street_id=street_id,
        rule_type='street_cleaning',
        description='Street cleaning - No parking 8am-12pm',
        day_of_week=4,
        start_time='08:00',
        end_time='12:00',
        frequency='biweekly',
        week_of_month=3
    )

    # N Harvard St
    street_id = db.add_street(
        name='N Harvard St',
        city='Allston',
        side='East',
        latitude=42.3551,
        longitude=-71.1289,
        notes='Near Harvard Stadium'
    )
    # Street cleaning: Monday 8am-11am (2nd & 4th Monday)
    db.add_parking_rule(
        street_id=street_id,
        rule_type='street_cleaning',
        description='Street cleaning - No parking 8am-11am',
        day_of_week=0,  # Monday
        start_time='08:00',
        end_time='11:00',
        frequency='biweekly',
        week_of_month=2
    )
    db.add_parking_rule(
        street_id=street_id,
        rule_type='street_cleaning',
        description='Street cleaning - No parking 8am-11am',
        day_of_week=0,
        start_time='08:00',
        end_time='11:00',
        frequency='biweekly',
        week_of_month=4
    )

    # N Harvard St West side
    street_id = db.add_street(
        name='N Harvard St',
        city='Allston',
        side='West',
        latitude=42.3549,
        longitude=-71.1291,
        notes='Near Harvard Stadium'
    )
    # Street cleaning: Tuesday 8am-11am (2nd & 4th Tuesday)
    db.add_parking_rule(
        street_id=street_id,
        rule_type='street_cleaning',
        description='Street cleaning - No parking 8am-11am',
        day_of_week=1,
        start_time='08:00',
        end_time='11:00',
        frequency='biweekly',
        week_of_month=2
    )
    db.add_parking_rule(
        street_id=street_id,
        rule_type='street_cleaning',
        description='Street cleaning - No parking 8am-11am',
        day_of_week=1,
        start_time='08:00',
        end_time='11:00',
        frequency='biweekly',
        week_of_month=4
    )

    # Cambridge St (Allston)
    street_id = db.add_street(
        name='Cambridge St',
        city='Allston',
        side='North',
        latitude=42.3537,
        longitude=-71.1341,
        notes='Residential street'
    )
    # Street cleaning: Wednesday 9am-12pm (1st & 3rd Wednesday)
    db.add_parking_rule(
        street_id=street_id,
        rule_type='street_cleaning',
        description='Street cleaning - No parking 9am-12pm',
        day_of_week=2,
        start_time='09:00',
        end_time='12:00',
        frequency='biweekly',
        week_of_month=1
    )
    db.add_parking_rule(
        street_id=street_id,
        rule_type='street_cleaning',
        description='Street cleaning - No parking 9am-12pm',
        day_of_week=2,
        start_time='09:00',
        end_time='12:00',
        frequency='biweekly',
        week_of_month=3
    )

    # Cambridge St South side
    street_id = db.add_street(
        name='Cambridge St',
        city='Allston',
        side='South',
        latitude=42.3535,
        longitude=-71.1341,
        notes='Residential street'
    )
    # Street cleaning: Thursday 9am-12pm (1st & 3rd Thursday)
    db.add_parking_rule(
        street_id=street_id,
        rule_type='street_cleaning',
        description='Street cleaning - No parking 9am-12pm',
        day_of_week=3,
        start_time='09:00',
        end_time='12:00',
        frequency='biweekly',
        week_of_month=1
    )
    db.add_parking_rule(
        street_id=street_id,
        rule_type='street_cleaning',
        description='Street cleaning - No parking 9am-12pm',
        day_of_week=3,
        start_time='09:00',
        end_time='12:00',
        frequency='biweekly',
        week_of_month=3
    )

    # Harvard Ave
    street_id = db.add_street(
        name='Harvard Ave',
        city='Allston',
        side='East',
        latitude=42.3509,
        longitude=-71.1312,
        notes='Main street with shops and restaurants'
    )
    db.add_parking_rule(
        street_id=street_id,
        rule_type='street_cleaning',
        description='Street cleaning - No parking 8am-11am',
        day_of_week=0,  # Monday
        start_time='08:00',
        end_time='11:00',
        frequency='biweekly',
        week_of_month=1
    )
    db.add_parking_rule(
        street_id=street_id,
        rule_type='street_cleaning',
        description='Street cleaning - No parking 8am-11am',
        day_of_week=0,
        start_time='08:00',
        end_time='11:00',
        frequency='biweekly',
        week_of_month=3
    )

    # Harvard Ave West side
    street_id = db.add_street(
        name='Harvard Ave',
        city='Allston',
        side='West',
        latitude=42.3507,
        longitude=-71.1314,
        notes='Main street with shops and restaurants'
    )
    db.add_parking_rule(
        street_id=street_id,
        rule_type='street_cleaning',
        description='Street cleaning - No parking 8am-11am',
        day_of_week=1,  # Tuesday
        start_time='08:00',
        end_time='11:00',
        frequency='biweekly',
        week_of_month=1
    )
    db.add_parking_rule(
        street_id=street_id,
        rule_type='street_cleaning',
        description='Street cleaning - No parking 8am-11am',
        day_of_week=1,
        start_time='08:00',
        end_time='11:00',
        frequency='biweekly',
        week_of_month=3
    )

    # Add some streets with no restrictions (good parking options)
    street_id = db.add_street(
        name='Soldiers Field Rd',
        city='Boston',
        side='North',
        latitude=42.3633,
        longitude=-71.1198,
        notes='Limited restrictions, good for longer-term parking'
    )

    street_id = db.add_street(
        name='Everett St',
        city='Allston',
        side='Either',
        latitude=42.3545,
        longitude=-71.1355,
        notes='Residential, minimal restrictions'
    )

    print("Seeding recurring events...")

    # Cambridge Farmers Market
    db.add_recurring_event(
        name='Cambridge Farmers Market',
        location='Western Ave & Memorial Dr',
        latitude=42.3651,
        longitude=-71.1245,
        day_of_week=6,  # Sunday
        start_time='11:00',
        end_time='16:00',
        start_date='2024-05-01',
        end_date='2024-11-30',
        description='No parking on Western Ave near Memorial Dr on Sundays during market hours'
    )

    # Harvard Stadium Events (sample)
    db.add_recurring_event(
        name='Harvard Football Home Games',
        location='Harvard Stadium',
        latitude=42.3681,
        longitude=-71.1251,
        day_of_week=5,  # Saturday
        start_time='10:00',
        end_time='17:00',
        start_date='2024-09-01',
        end_date='2024-11-30',
        description='Parking restrictions near stadium on game days'
    )

    print("✅ Database seeded successfully!")
    print(f"Total streets: {len(db.get_all_streets_with_rules())}")


if __name__ == '__main__':
    seed_hbs_area_data()

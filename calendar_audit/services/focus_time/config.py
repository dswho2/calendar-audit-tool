"""
Focus Time Configuration

Defines work hours, break times, and thresholds for focus time analysis.
"""

# Work day boundaries (24-hour format)
WORK_START_HOUR = 9   # 9:00 AM
WORK_END_HOUR = 18    # 6:00 PM

# Lunch hour (excluded from work time)
LUNCH_START_HOUR = 12  # 12:00 PM
LUNCH_END_HOUR = 13    # 1:00 PM

# Focus time threshold (in minutes)
FOCUS_TIME_THRESHOLD = 60  # >= 60 min = focus time block

# Work days (0 = Monday, 6 = Sunday)
WORK_DAYS = [0, 1, 2, 3, 4]  # Monday through Friday

# User's local timezone (for work hours calculation)
# TODO: In production, this should come from user profile
LOCAL_TIMEZONE = 'America/Los_Angeles'  # PST/PDT

"""
Configuration for meeting detection engine.

Contains constants and thresholds used by the rule engine and individual rules.
"""

# Decision threshold for classifying an event as a meeting
MEETING_THRESHOLD = 4

# Meeting link patterns to detect video conferencing platforms
MEETING_LINK_PATTERNS = [
    'zoom.us',
    'meet.google.com',
    'teams.microsoft.com',
    'webex.com',
    'gotomeeting.com',
    'whereby.com',
    'us02web.zoom.us',
    'us04web.zoom.us',
    'chime.aws',
]

# Keywords that suggest an event is a meeting
MEETING_KEYWORDS = [
    'call',
    'sync',
    'standup',
    'meeting',
    'discuss',
    'review',
    'demo',
    'presentation'
]

# Rule weights (can be adjusted for fine-tuning)
# Currently all rules have equal weight (1)
RULE_WEIGHTS = {
    'duration': 1,
    'attendees': 1,
    'meeting_link': 1,
    'keywords': 1,
    'all_day_penalty': 1,
    'meeting_type_classifier': 1,
}

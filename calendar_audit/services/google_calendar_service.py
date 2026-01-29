from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from django.conf import settings
from ..models import CalendarEvent, CalendarUser
import datetime
from django.utils import timezone
import dateutil.parser

# Meeting detection imports
from .meeting_detection.rule_engine import MeetingDetectionEngine
from .meeting_detection.rules.duration_rule import DurationRule
from .meeting_detection.rules.attendee_rule import AttendeeRule
from .meeting_detection.rules.meeting_link_rule import MeetingLinkRule
from .meeting_detection.rules.keyword_rule import KeywordRule
from .meeting_detection.rules.all_day_penalty_rule import AllDayPenaltyRule
from .meeting_detection.rules.meeting_type_rule import MeetingTypeRule
from .meeting_detection.config import MEETING_THRESHOLD, RULE_WEIGHTS

class GoogleCalendarService:
    def __init__(self, user: CalendarUser):
        self.user = user
        self.creds = Credentials(
            token=user.access_token,
            refresh_token=user.refresh_token,
            token_uri="https://oauth2.googleapis.com/token",
            client_id=settings.GOOGLE_CLIENT_ID,
            client_secret=settings.GOOGLE_CLIENT_SECRET,
            scopes=['https://www.googleapis.com/auth/calendar.readonly']
        )
        self.service = build('calendar', 'v3', credentials=self.creds)

        # Initialize meeting detection engine
        self.meeting_engine = self._build_meeting_engine()

    def _build_meeting_engine(self) -> MeetingDetectionEngine:
        """
        Factory method to construct the meeting detection engine with all rules.

        This centralizes rule configuration and makes it easy to:
        - Add/remove rules
        - Adjust rule weights
        - Modify threshold

        Returns:
            MeetingDetectionEngine configured with all rules
        """
        rules = [
            DurationRule(weight=RULE_WEIGHTS['duration']),
            AttendeeRule(weight=RULE_WEIGHTS['attendees']),
            MeetingLinkRule(weight=RULE_WEIGHTS['meeting_link']),
            KeywordRule(weight=RULE_WEIGHTS['keywords']),
            AllDayPenaltyRule(weight=RULE_WEIGHTS['all_day_penalty']),
            MeetingTypeRule(weight=RULE_WEIGHTS['meeting_type_classifier']),
        ]
        return MeetingDetectionEngine(rules, threshold=MEETING_THRESHOLD)

    def fetch_events(self, time_min=None, time_max=None, pages=1):
        """
        Fetch events from primary calendar.
        Default: 3 months back to now + 1 month future if no dates provided.
        """
        if not time_min:
            # Default to 3 months ago
            three_months_ago = timezone.now() - datetime.timedelta(days=90)
            time_min = three_months_ago.isoformat()
        
        if not time_max:
            # Default to 1 month in future
            future = timezone.now() + datetime.timedelta(days=30)
            time_max = future.isoformat()

        events_result = self.service.events().list(
            calendarId='primary',
            timeMin=time_min,
            timeMax=time_max,
            singleEvents=True,
            orderBy='startTime',
            maxResults=2500,
            showDeleted=True  # Include deleted events so we can remove them
        ).execute()
        
        return events_result.get('items', [])

    def sync_events(self):
        """
        Fetch and save events to database.
        Returns total count of events for this user.
        """
        events = self.fetch_events()

        for google_event in events:
            self._save_event(google_event)

        # Update last sync
        self.user.last_sync = timezone.now()
        self.user.save()

        # Return total count of events in database (reflects adds and deletes)
        from calendar_audit.models import CalendarEvent
        total_count = CalendarEvent.objects.filter(user=self.user).count()
        return total_count

    def _save_event(self, google_event):
        """
        Parse and save a single event. Delete if cancelled.
        """
        event_id = google_event.get('id')
        status = google_event.get('status')

        # Handle deleted/cancelled events
        if status == 'cancelled':
            CalendarEvent.objects.filter(event_id=event_id, user=self.user).delete()
            return

        summary = google_event.get('summary', 'No Title')
        description = google_event.get('description', '')

        # Handle start/end times (could be date or dateTime)
        start = google_event.get('start')
        end = google_event.get('end')
        
        start_dt = self._parse_datetime(start)
        end_dt = self._parse_datetime(end)
        
        if not start_dt or not end_dt:
            return  # Skip invalid events
            
        duration = (end_dt - start_dt).total_seconds() / 60
        
        attendees = google_event.get('attendees', [])
        attendee_list = [a.get('email') for a in attendees]
        
        # Meeting Detection Logic
        is_meeting, meeting_type, confidence_score = self._analyze_meeting(
            summary, attendees, duration, google_event
        )

        CalendarEvent.objects.update_or_create(
            event_id=event_id,
            defaults={
                'user': self.user,
                'summary': summary,
                'description': description,
                'start_time': start_dt,
                'end_time': end_dt,
                'duration_minutes': int(duration),
                'status': status,
                'attendees': attendee_list,
                'is_meeting': is_meeting,
                'meeting_type': meeting_type,
                'confidence_score': confidence_score,
            }
        )

    def _parse_datetime(self, date_obj):
        if not date_obj:
            return None
        
        dt_str = date_obj.get('dateTime') or date_obj.get('date')
        if not dt_str:
            return None
            
        dt = dateutil.parser.parse(dt_str)
        # Ensure timezone awareness
        if timezone.is_naive(dt):
            dt = timezone.make_aware(dt)
        return dt

    def _analyze_meeting(self, summary, attendees, duration, full_event):
        """
        Determine if an event is a meeting using the rule engine.

        This method now delegates to the MeetingDetectionEngine, which applies
        a set of configurable rules to make the determination. This provides:
        - Better separation of concerns
        - Easier testing (each rule can be tested independently)
        - Simple extensibility (add new rules without modifying this method)

        The scoring logic remains identical to the original implementation.

        Args:
            summary: Event title
            attendees: List of attendee dictionaries
            duration: Event duration in minutes
            full_event: Raw Google Calendar event dictionary

        Returns:
            Tuple of (is_meeting, meeting_type, confidence_score)
        """
        # Prepare event data for rule engine
        event_data = {
            'summary': summary,
            'description': full_event.get('description', ''),
            'duration': duration,
            'attendees': attendees,
            'full_event': full_event
        }

        # Delegate to rule engine
        is_meeting, meeting_type, confidence_score, debug_info = \
            self.meeting_engine.analyze(event_data)

        # Optional: Log debug info in development (disabled for cleaner console)
        # if settings.DEBUG:
        #     print(f"[Meeting Detection] {summary[:50]}... | "
        #           f"Score: {confidence_score} | Type: {meeting_type}")
        #     print(f"  Rule contributions: {debug_info['rule_contributions']}")

        return is_meeting, meeting_type, confidence_score

from ..models import CalendarEvent, CalendarUser
from django.db.models import Sum, Count, F, Avg
from django.db.models.functions import TruncMonth, TruncWeek
from django.utils import timezone
import datetime
from collections import Counter

class MetricsService:
    def __init__(self, user: CalendarUser):
        self.user = user
        
    def get_monthly_summary(self, months=3):
        """
        Get total meetings and hours per month for the last N months.
        """
        # Start date: N months ago from 1st of current month
        now = timezone.now()
        start_date = (now.replace(day=1) - datetime.timedelta(days=30*months)).replace(day=1)
        
        events = CalendarEvent.objects.filter(
            user=self.user,
            is_meeting=True,
            start_time__gte=start_date
        ).annotate(
            month=TruncMonth('start_time')
        ).values('month').annotate(
            count=Count('id'),
            total_minutes=Sum('duration_minutes')
        ).order_by('month')
        
        result = []
        for entry in events:
            result.append({
                'month': entry['month'].strftime('%B %Y'),
                'meetings': entry['count'],
                'hours': round(entry['total_minutes'] / 60, 1)
            })
            
        return result

    def get_weekly_averages(self):
        """
        Calculate average meetings and hours per week.
        """
        # Look back 3 months for a good average
        start_date = timezone.now() - datetime.timedelta(days=90)
        
        # Group by week
        weekly_stats = CalendarEvent.objects.filter(
            user=self.user,
            is_meeting=True,
            start_time__gte=start_date
        ).annotate(
            week=TruncWeek('start_time')
        ).values('week').annotate(
            count=Count('id'),
            minutes=Sum('duration_minutes')
        )
        
        if not weekly_stats:
            return {'avg_meetings': 0, 'avg_hours': 0}
            
        total_weeks = len(weekly_stats)
        total_meetings = sum(w['count'] for w in weekly_stats)
        total_minutes = sum(w['minutes'] for w in weekly_stats)
        
        return {
            'avg_meetings': round(total_meetings / total_weeks, 1),
            'avg_hours': round((total_minutes / 60) / total_weeks, 1)
        }

    def get_top_attendees(self, limit=5):
        """
        Identify top collaborators.
        Using Python because attendees is a JSONField (Postgres handles JSONB aggregation but SQLite doesn't easily).
        """
        # Fetch all attendees lists
        events = CalendarEvent.objects.filter(
            user=self.user,
            is_meeting=True
        ).values_list('attendees', flat=True)
        
        all_attendees = []
        for attendee_list in events:
            if attendee_list:
                 # Exclude self
                all_attendees.extend([
                    a for a in attendee_list 
                    if a != self.user.email and 'resource.calendar.google.com' not in a
                ])
                
        counter = Counter(all_attendees)
        top = counter.most_common(limit)
        
        return [{'email': email, 'count': count} for email, count in top]

    def get_recruiting_metrics(self):
        """
        Time spent in recruiting.
        """
        stats = CalendarEvent.objects.filter(
            user=self.user,
            meeting_type='Recruiting'
        ).aggregate(
            count=Count('id'),
            minutes=Sum('duration_minutes')
        )

        return {
            'meetings': stats['count'] or 0,
            'hours': round((stats['minutes'] or 0) / 60, 1)
        }

    def get_focus_time_metrics(self, work_days=7):
        """
        Analyze focus time for last N work days (Mon-Fri only).

        Focus time is defined as uninterrupted blocks of 60+ minutes without meetings.
        This provides insights into "deep work" opportunities vs. fragmented schedule.

        Args:
            work_days: Number of work days to look back (default 7 work days, which is ~10 calendar days)

        Returns:
            Dictionary with focus time analysis results
        """
        from .focus_time import FocusTimeAnalyzer
        import pytz
        from .focus_time.config import LOCAL_TIMEZONE, WORK_DAYS

        # Get user's local timezone
        local_tz = pytz.timezone(LOCAL_TIMEZONE)

        # Calculate date range in LOCAL timezone
        # Need to go back enough calendar days to get the desired number of work days
        # Estimate: 7 work days = ~10 calendar days (accounting for weekends)
        now_local = timezone.now().astimezone(local_tz)
        end_date_local = now_local.replace(hour=23, minute=59, second=59, microsecond=999999)

        # Go back far enough to ensure we get the desired number of work days
        # We'll fetch extra days and let the analyzer filter to work days only
        calendar_days_to_fetch = work_days * 2  # Double to account for weekends
        start_date_local = (now_local - datetime.timedelta(days=calendar_days_to_fetch)).replace(hour=0, minute=0, second=0, microsecond=0)

        # Convert back to UTC for database query (with padding to be safe)
        end_date_utc = end_date_local.astimezone(pytz.utc)
        start_date_utc = start_date_local.astimezone(pytz.utc)

        print(f"[DEBUG METRICS] Local range: {start_date_local} to {end_date_local}")
        print(f"[DEBUG METRICS] UTC query range: {start_date_utc} to {end_date_utc}")

        # Fetch all meetings in the period
        events = CalendarEvent.objects.filter(
            user=self.user,
            is_meeting=True,
            start_time__gte=start_date_utc,
            start_time__lte=end_date_utc
        ).order_by('start_time')

        print(f"[DEBUG METRICS] Found {events.count()} total meetings in date range")

        # Run analysis (analyzer will filter by local dates and limit to N work days)
        analyzer = FocusTimeAnalyzer(events)
        metrics = analyzer.analyze(start_date_local, end_date_local, max_work_days=work_days)

        return metrics.to_dict()

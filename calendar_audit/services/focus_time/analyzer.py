"""
Focus Time Analyzer

Analyzes calendar events to identify focus time blocks and fragmentation patterns.
"""

from datetime import datetime, timedelta
from typing import List, Tuple
import pytz
from .models import DayFocusMetrics, FocusTimeMetrics
from .config import (
    WORK_START_HOUR, WORK_END_HOUR,
    LUNCH_START_HOUR, LUNCH_END_HOUR,
    FOCUS_TIME_THRESHOLD, WORK_DAYS, LOCAL_TIMEZONE
)

class FocusTimeAnalyzer:
    def __init__(self, events):
        self.events = events

    def _merge_intervals(self, intervals: List[Tuple[datetime, datetime]]) -> List[Tuple[datetime, datetime]]:
        """Merges overlapping time intervals to prevent double-counting."""
        if not intervals:
            return []
        intervals.sort(key=lambda x: x[0])
        merged = [intervals[0]]
        for current_start, current_end in intervals[1:]:
            prev_start, prev_end = merged[-1]
            if current_start <= prev_end:
                merged[-1] = (prev_start, max(prev_end, current_end))
            else:
                merged.append((current_start, current_end))
        return merged

    def analyze(self, start_date: datetime, end_date: datetime, max_work_days: int = None) -> FocusTimeMetrics:
        # Get user's local timezone
        local_tz = pytz.timezone(LOCAL_TIMEZONE)

        # DEBUG: Print overall analysis info
        print(f"\n[DEBUG FOCUS TIME] Analyzing {start_date.date()} to {end_date.date()}")
        print(f"[DEBUG FOCUS TIME] Total events in analyzer: {len(list(self.events))}")

        # Force evaluation of QuerySet if needed
        events_list = list(self.events)

        daily_metrics = []
        # Ensure we cover the full range
        current_date = end_date.date()  # Start from most recent and go backwards
        while current_date >= start_date.date():
            if current_date.weekday() in WORK_DAYS:
                # Filter events by LOCAL date, not UTC date
                day_events = [e for e in events_list if e.start_time.astimezone(local_tz).date() == current_date]
                print(f"[DEBUG FOCUS TIME] {current_date} ({current_date.strftime('%A')}): Found {len(day_events)} events for this day")
                daily_metrics.append(self._analyze_day(current_date, day_events))

                # Stop if we've reached the desired number of work days
                if max_work_days and len(daily_metrics) >= max_work_days:
                    break
            current_date -= timedelta(days=1)

        # Reverse to get chronological order (oldest first)
        daily_metrics.reverse()

        total_focus = sum(d.total_focus_minutes for d in daily_metrics) / 60
        return FocusTimeMetrics(
            total_focus_hours=round(total_focus, 1),
            daily_metrics=daily_metrics
        )

    def _analyze_day(self, date_obj, events) -> DayFocusMetrics:
        # Get user's local timezone
        local_tz = pytz.timezone(LOCAL_TIMEZONE)

        # Convert date to datetime in user's local timezone
        day_dt = local_tz.localize(datetime.combine(date_obj, datetime.min.time()))

        # 1. Available Canvas (Morning and Afternoon blocks) in LOCAL time
        available_slots = [
            (day_dt.replace(hour=WORK_START_HOUR), day_dt.replace(hour=LUNCH_START_HOUR)),
            (day_dt.replace(hour=LUNCH_END_HOUR), day_dt.replace(hour=WORK_END_HOUR))
        ]

        # 2. Prepare and Merge Meetings - convert all to LOCAL timezone
        raw_intervals = []
        for e in events:
            # Convert UTC times to local timezone
            local_start = e.start_time.astimezone(local_tz)
            local_end = e.end_time.astimezone(local_tz)
            raw_intervals.append((local_start, local_end))

        # DEBUG: Print what meetings we have for this day
        print(f"\n[DEBUG] Analyzing {date_obj.strftime('%Y-%m-%d')} ({date_obj.strftime('%A')})")
        print(f"[DEBUG] Found {len(events)} events:")
        for e in events:
            local_start = e.start_time.astimezone(local_tz)
            local_end = e.end_time.astimezone(local_tz)
            print(f"  - {local_start.strftime('%H:%M %Z')} to {local_end.strftime('%H:%M %Z')}")

        merged_meetings = self._merge_intervals(raw_intervals)
        print(f"[DEBUG] After merging: {len(merged_meetings)} meeting blocks")

        meeting_minutes = 0
        final_deep_work_blocks = []

        # 3. Punch holes in the available slots
        for slot_start, slot_end in available_slots:
            current_segments = [(slot_start, slot_end)]
            
            for m_start, m_end in merged_meetings:
                next_segments = []
                for s_start, s_end in current_segments:
                    # Check for overlap
                    overlap_start = max(s_start, m_start)
                    overlap_end = min(s_end, m_end)
                    
                    if overlap_start < overlap_end:
                        # Add meeting time (clipped to this work slot)
                        meeting_minutes += (overlap_end - overlap_start).total_seconds() / 60
                        
                        # Split the slot: Part before meeting
                        if s_start < overlap_start:
                            next_segments.append((s_start, overlap_start))
                        # Part after meeting
                        if s_end > overlap_end:
                            next_segments.append((overlap_end, s_end))
                    else:
                        # No overlap, keep the segment as is
                        next_segments.append((s_start, s_end))
                current_segments = next_segments
            
            # 4. Filter for blocks that meet the 1+ hour threshold
            for start, end in current_segments:
                duration = (end - start).total_seconds() / 60
                if duration >= FOCUS_TIME_THRESHOLD:
                    final_deep_work_blocks.append(duration)

        return DayFocusMetrics(
            date=date_obj.strftime("%Y-%m-%d"),
            day_name=date_obj.strftime("%A"),
            total_meeting_minutes=int(meeting_minutes),
            total_focus_minutes=int(sum(final_deep_work_blocks)),
            num_focus_blocks=len(final_deep_work_blocks),
            longest_focus_block=int(max(final_deep_work_blocks, default=0)),
            num_meetings=len(events)
        )
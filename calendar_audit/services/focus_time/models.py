"""
Focus Time Data Models

Dataclasses for representing focus time analysis results.
"""
from dataclasses import dataclass, field
from typing import List

@dataclass
class DayFocusMetrics:
    date: str
    day_name: str
    total_meeting_minutes: int
    total_focus_minutes: int
    num_focus_blocks: int
    longest_focus_block: int
    num_meetings: int = 0

@dataclass
class FocusTimeMetrics:
    total_focus_hours: float
    daily_metrics: List[DayFocusMetrics] = field(default_factory=list)

    def to_dict(self):
        """Convert to dictionary for API response."""
        total_days = len(self.daily_metrics)
        total_work_minutes = total_days * 480  # 8 hours per day
        focus_percentage = (self.total_focus_hours / (total_work_minutes / 60) * 100) if total_work_minutes > 0 else 0

        # Calculate total meeting hours
        total_meeting_minutes = sum(d.total_meeting_minutes for d in self.daily_metrics)
        total_meeting_hours = round(total_meeting_minutes / 60, 1)

        return {
            'summary': {
                'total_days_analyzed': total_days,
                'total_focus_hours': self.total_focus_hours,
                'focus_percentage': round(focus_percentage, 1),
                'total_meeting_hours': total_meeting_hours,
                'avg_focus_block_minutes': int(sum(d.longest_focus_block for d in self.daily_metrics) / total_days) if total_days > 0 else 0,
                'longest_focus_block_minutes': max((d.longest_focus_block for d in self.daily_metrics), default=0),
            },
            'daily_breakdown': [
                {
                    'date': day.date,
                    'day_name': day.day_name,
                    'focus_minutes': day.total_focus_minutes,
                    'focus_percentage': round((day.total_focus_minutes / 480) * 100, 1),
                    'longest_block': day.longest_focus_block,
                    'num_blocks': day.num_focus_blocks,
                    'meeting_minutes': day.total_meeting_minutes,
                    'num_meetings': day.num_meetings,
                }
                for day in reversed(self.daily_metrics)  # Most recent first
            ]
        }
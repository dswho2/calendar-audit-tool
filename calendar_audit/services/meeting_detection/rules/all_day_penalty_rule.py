"""
All-Day Penalty Rule - Penalizes all-day events.

All-day events are typically holidays, PTO, or reminders, not meetings.
"""

from typing import Dict, Any
from .base_rule import BaseRule, RuleResult


class AllDayPenaltyRule(BaseRule):
    """
    Apply penalty for all-day events.

    Scoring:
    - All-day events: -5 points

    Rationale:
    - All-day events are typically holidays, out-of-office, or reminders
    - These should not be classified as meetings
    - The -5 penalty is designed to overwhelm most other positive signals
    """

    @property
    def name(self) -> str:
        return "all_day_penalty"

    def evaluate(self, event_data: Dict[str, Any]) -> RuleResult:
        """
        Check if event is all-day and apply penalty.

        Google Calendar uses different fields for all-day vs timed events:
        - All-day: start = {'date': '2024-01-01'}
        - Timed: start = {'dateTime': '2024-01-01T10:00:00Z'}

        Args:
            event_data: Must contain 'full_event' key with Google Calendar event

        Returns:
            RuleResult with score 0 or -5
        """
        full_event = event_data.get('full_event', {})
        start = full_event.get('start', {})

        # Check if event uses 'date' field instead of 'dateTime'
        is_all_day = 'date' in start

        score = -5 if is_all_day else 0

        return RuleResult(
            score=score,
            metadata={'is_all_day': is_all_day}
        )

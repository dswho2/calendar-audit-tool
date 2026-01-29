"""
Attendee Rule - Scores events based on number of attendees.

More attendees = stronger signal for meetings.
"""

from typing import Dict, Any
from .base_rule import BaseRule, RuleResult


class AttendeeRule(BaseRule):
    """
    Score events based on attendee count.

    Scoring:
    - 2+ attendees: +3 points (strongest signal)
    - 3+ attendees: +1 additional point
    - 5+ attendees: +1 additional point (total: 5)

    Rationale:
    - Solo events (0-1 attendee) are not meetings
    - 2+ attendees is the strongest indicator of a meeting
    - Larger meetings get incrementally higher scores
    """

    @property
    def name(self) -> str:
        return "attendees"

    def evaluate(self, event_data: Dict[str, Any]) -> RuleResult:
        """
        Evaluate attendee count and return score.

        Args:
            event_data: Must contain 'attendees' key (list)

        Returns:
            RuleResult with score 0-5
        """
        attendees = event_data.get('attendees', [])
        count = len(attendees)
        score = 0

        # Original logic from _analyze_meeting
        if count >= 2:
            score += 3
        if count >= 3:
            score += 1
        if count >= 5:
            score += 1

        return RuleResult(
            score=score,
            metadata={'attendee_count': count}
        )

"""
Duration Rule - Scores events based on duration.

Longer events are more likely to be meetings.
"""

from typing import Dict, Any
from .base_rule import BaseRule, RuleResult


class DurationRule(BaseRule):
    """
    Score events based on duration.

    Scoring:
    - Events >= 15 minutes: +2 points
    - Events >= 30 minutes: +1 additional point (total: 3)

    Rationale:
    - Very short events (<15 min) are unlikely to be meaningful meetings
    - 15-30 min events are common meeting lengths
    - 30+ min events are strong signals for meetings
    """

    @property
    def name(self) -> str:
        return "duration"

    def evaluate(self, event_data: Dict[str, Any]) -> RuleResult:
        """
        Evaluate duration and return score.

        Args:
            event_data: Must contain 'duration' key (float, in minutes)

        Returns:
            RuleResult with score 0-3
        """
        duration = event_data.get('duration', 0)
        score = 0

        # Original logic from _analyze_meeting
        if duration >= 15:
            score += 2
        if duration >= 30:
            score += 1

        return RuleResult(
            score=score,
            metadata={'duration_minutes': duration}
        )

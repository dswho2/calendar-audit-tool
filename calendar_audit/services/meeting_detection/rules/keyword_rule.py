"""
Keyword Rule - Detects meeting-related keywords in event title.

Keywords like "call", "sync", "meeting" suggest the event is a meeting.
"""

from typing import Dict, Any
from .base_rule import BaseRule, RuleResult
from ..config import MEETING_KEYWORDS


class KeywordRule(BaseRule):
    """
    Detect meeting-related keywords in event title.

    Scoring:
    - If any keyword found: +1 point
    - Multiple keywords: still +1 (not cumulative)

    Keywords:
    - call, sync, standup, meeting, discuss, review, demo, presentation

    Rationale:
    - Certain words are strong indicators of meetings
    - Presence of any keyword adds modest confidence
    - Not highly weighted as keywords can appear in non-meetings
    """

    @property
    def name(self) -> str:
        return "keywords"

    def evaluate(self, event_data: Dict[str, Any]) -> RuleResult:
        """
        Check for meeting keywords in event summary.

        Args:
            event_data: Must contain 'summary' key (string)

        Returns:
            RuleResult with score 0 or 1
        """
        summary = event_data.get('summary', '').lower()

        # Find all matching keywords
        found_keywords = [
            keyword for keyword in MEETING_KEYWORDS
            if keyword in summary
        ]

        # Score is 1 if any keyword found, 0 otherwise
        score = 1 if found_keywords else 0

        return RuleResult(
            score=score,
            metadata={'found_keywords': found_keywords}
        )

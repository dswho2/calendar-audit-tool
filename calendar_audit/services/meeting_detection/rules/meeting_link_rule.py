"""
Meeting Link Rule - Detects video conferencing links.

Presence of Zoom, Google Meet, Teams, etc. links strongly indicates a meeting.
"""

from typing import Dict, Any
from .base_rule import BaseRule, RuleResult
from ..config import MEETING_LINK_PATTERNS


class MeetingLinkRule(BaseRule):
    """
    Detect video conferencing platform links.

    Scoring:
    - If any meeting link found: +2 points

    Platforms Detected:
    - Zoom (zoom.us, us02web.zoom.us, etc.)
    - Google Meet (meet.google.com)
    - Microsoft Teams (teams.microsoft.com)
    - Webex, GoToMeeting, Whereby, Amazon Chime

    Rationale:
    - Video conferencing links are strong indicators of meetings
    - Weighted higher than keywords due to specificity
    - Searches both title and description
    """

    @property
    def name(self) -> str:
        return "meeting_link"

    def evaluate(self, event_data: Dict[str, Any]) -> RuleResult:
        """
        Search for meeting platform links in title and description.

        Args:
            event_data: Must contain 'summary' and 'description' keys

        Returns:
            RuleResult with score 0 or 2
        """
        summary = event_data.get('summary', '').lower()
        description = event_data.get('description', '').lower()
        full_text = f"{summary} {description}"

        # Find all detected platforms
        detected_platforms = []
        for pattern in MEETING_LINK_PATTERNS:
            if pattern in full_text:
                detected_platforms.append(pattern)

        # Score is 2 if any link found, 0 otherwise
        score = 2 if detected_platforms else 0

        return RuleResult(
            score=score,
            metadata={
                'has_meeting_link': bool(detected_platforms),
                'platforms': detected_platforms
            }
        )

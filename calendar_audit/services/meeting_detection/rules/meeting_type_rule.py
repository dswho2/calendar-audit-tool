"""
Meeting Type Rule - Classifies meeting type based on keywords and attendees.

Also provides confidence boosts for certain high-priority types (e.g., Recruiting).
"""

from typing import Dict, Any
from .base_rule import BaseRule, RuleResult


class MeetingTypeRule(BaseRule):
    """
    Classify meeting type and provide confidence boosts.

    Meeting Types:
    - Recruiting: interview, recruiting, hiring, candidate keywords
    - 1:1: "1:1", "one on one", "1-on-1" patterns
    - Standup: "standup", "daily sync" keywords
    - All-Hands: "all hands", "town hall" keywords
    - Large Meeting: 10+ attendees
    - General: fallback (set by engine if no type specified)

    Confidence Boosts:
    - Recruiting: +2 points (high priority for tracking)

    Rationale:
    - Meeting type classification helps with metrics (e.g., "Recruiting Time")
    - Recruiting gets confidence boost as it's particularly important to track
    - Priority order: Recruiting > other types (recruiting overrides others)
    """

    @property
    def name(self) -> str:
        return "meeting_type_classifier"

    def evaluate(self, event_data: Dict[str, Any]) -> RuleResult:
        """
        Classify meeting type based on content and attendees.

        Priority Order:
        1. Recruiting (if keywords present)
        2. 1:1 (if pattern matches)
        3. Standup
        4. All-Hands
        5. Large Meeting (by attendee count)
        6. None (engine will set to 'General')

        Args:
            event_data: Must contain 'summary', 'description', 'attendees'

        Returns:
            RuleResult with meeting_type and optional confidence_boost
        """
        summary = event_data.get('summary', '').lower()
        description = event_data.get('description', '').lower()
        full_text = f"{summary} {description}"
        attendees = event_data.get('attendees', [])
        attendee_count = len(attendees)

        meeting_type = None
        confidence_boost = 0

        # Priority 1: Recruiting (highest priority, also boosts confidence)
        recruiting_keywords = ['interview', 'recruiting', 'hiring', 'candidate']
        if any(keyword in full_text for keyword in recruiting_keywords):
            meeting_type = 'Recruiting'
            confidence_boost = 2  # Boost confidence for recruiting

        # Priority 2: 1:1
        elif any(pattern in full_text for pattern in ['1:1', 'one on one', '1-on-1']):
            meeting_type = '1:1'

        # Priority 3: Standup
        elif any(keyword in full_text for keyword in ['standup', 'daily sync']):
            meeting_type = 'Standup'

        # Priority 4: All-Hands
        elif any(keyword in full_text for keyword in ['all hands', 'town hall']):
            meeting_type = 'All-Hands'

        # Priority 5: Large Meeting (by attendee count)
        elif attendee_count >= 10:
            meeting_type = 'Large Meeting'

        # Otherwise: meeting_type = None, engine will set to 'General' if is_meeting=True

        return RuleResult(
            score=0,  # This rule doesn't contribute to base score
            confidence_boost=confidence_boost,
            meeting_type=meeting_type,
            metadata={
                'detected_type': meeting_type,
                'attendee_count': attendee_count
            }
        )

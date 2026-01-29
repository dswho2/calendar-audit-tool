"""
Meeting Detection Rule Engine.

Orchestrates multiple rules to determine if a calendar event is a meeting.
"""

from typing import List, Dict, Any, Tuple
from .rules.base_rule import BaseRule
from .config import MEETING_THRESHOLD


class MeetingDetectionEngine:
    """
    Orchestrates multiple rules to classify calendar events as meetings.

    The engine:
    1. Applies all registered rules to an event
    2. Aggregates scores based on rule weights
    3. Determines if score exceeds threshold
    4. Provides debug information about rule contributions

    Example:
        rules = [DurationRule(), AttendeeRule(), MeetingLinkRule()]
        engine = MeetingDetectionEngine(rules, threshold=4)

        event_data = {'summary': 'Team Sync', 'duration': 30, ...}
        is_meeting, meeting_type, score, debug = engine.analyze(event_data)
    """

    def __init__(self, rules: List[BaseRule], threshold: int = MEETING_THRESHOLD):
        """
        Initialize the engine with a list of rules.

        Args:
            rules: List of BaseRule instances to apply
            threshold: Minimum score to classify as meeting (default: 4)
        """
        self.rules = rules
        self.threshold = threshold

    def analyze(
        self,
        event_data: Dict[str, Any]
    ) -> Tuple[bool, str, int, Dict[str, Any]]:
        """
        Analyze an event using all registered rules.

        Args:
            event_data: Dictionary containing event information:
                - summary: str
                - description: str
                - duration: float (minutes)
                - attendees: list
                - full_event: dict (raw Google event)

        Returns:
            Tuple of:
            - is_meeting (bool): Whether event is classified as meeting
            - meeting_type (str): Type of meeting (e.g., 'Recruiting', 'General')
            - confidence_score (int): Total score from all rules
            - debug_info (dict): Rule contributions and metadata
        """
        total_score = 0
        meeting_type = None
        rule_contributions = {}

        # Apply each rule
        for rule in self.rules:
            # Skip if rule is not applicable to this event
            if not rule.is_applicable(event_data):
                continue

            # Evaluate the rule
            result = rule.evaluate(event_data)

            # Apply rule weight
            weighted_score = result.score * rule.weight
            total_score += weighted_score

            # Track contribution for debugging
            rule_contributions[rule.name] = {
                'score': result.score,
                'weighted_score': weighted_score,
                'metadata': result.metadata
            }

            # Handle meeting type classification
            if result.meeting_type:
                meeting_type = result.meeting_type

            # Handle confidence boosts (e.g., recruiting keywords)
            total_score += result.confidence_boost

        # Determine if event is a meeting
        is_meeting = total_score >= self.threshold

        # Default meeting type if none specified
        if is_meeting and not meeting_type:
            meeting_type = 'General'

        # Prepare debug information
        debug_info = {
            'total_score': total_score,
            'threshold': self.threshold,
            'rule_contributions': rule_contributions
        }

        return is_meeting, meeting_type, total_score, debug_info

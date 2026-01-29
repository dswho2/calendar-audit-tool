"""
Base rule interface for meeting detection.

All concrete rules must inherit from BaseRule and implement the evaluate() method.
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Dict, Any, Optional


@dataclass
class RuleResult:
    """
    Result from evaluating a rule against an event.

    Attributes:
        score: Base score contribution from this rule
        confidence_boost: Additional score boost (separate from base score)
        meeting_type: Optional meeting type classification (e.g., 'Recruiting', '1:1')
        metadata: Additional data for debugging/logging
    """
    score: int
    confidence_boost: int = 0
    meeting_type: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)


class BaseRule(ABC):
    """
    Abstract base class for meeting detection rules.

    Each rule evaluates one aspect of a calendar event (e.g., duration, attendees)
    and returns a score indicating how likely the event is a meeting.

    Example:
        class DurationRule(BaseRule):
            @property
            def name(self) -> str:
                return "duration"

            def evaluate(self, event_data: Dict[str, Any]) -> RuleResult:
                duration = event_data.get('duration', 0)
                score = 2 if duration >= 15 else 0
                return RuleResult(score=score)
    """

    def __init__(self, weight: int = 1):
        """
        Initialize the rule with an optional weight multiplier.

        Args:
            weight: Multiplier for this rule's score (default: 1)
        """
        self.weight = weight

    @property
    @abstractmethod
    def name(self) -> str:
        """
        Unique identifier for this rule.

        Used for debugging and tracking rule contributions.

        Returns:
            str: Rule name (e.g., "duration", "attendees")
        """
        pass

    @abstractmethod
    def evaluate(self, event_data: Dict[str, Any]) -> RuleResult:
        """
        Evaluate the rule against event data.

        Args:
            event_data: Dictionary containing:
                - summary: str (event title)
                - description: str (event description)
                - duration: float (duration in minutes)
                - attendees: list (list of attendee objects)
                - full_event: dict (raw Google Calendar event)

        Returns:
            RuleResult with score and optional metadata
        """
        pass

    def is_applicable(self, event_data: Dict[str, Any]) -> bool:
        """
        Check if this rule should be applied to the event.

        Override this method for conditional rules that only apply
        in certain circumstances.

        Args:
            event_data: Event data dictionary

        Returns:
            bool: True if rule should be evaluated (default: always True)
        """
        return True

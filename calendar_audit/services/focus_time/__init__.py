"""
Focus Time Analysis Package

This package analyzes calendar events to identify "deep work" opportunities.
Focus time is defined as uninterrupted blocks of 60+ minutes without meetings.
"""

from .analyzer import FocusTimeAnalyzer
from .models import DayFocusMetrics, FocusTimeMetrics

__all__ = ['FocusTimeAnalyzer', 'DayFocusMetrics', 'FocusTimeMetrics']

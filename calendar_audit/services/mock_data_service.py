"""
Mock Data Service for Demo/Interview Mode

Provides realistic calendar data without requiring Google OAuth setup.
All mock data is designed to showcase the app's features comprehensively.
"""

from django.utils import timezone
import datetime
from typing import Dict, List, Any


class MockDataService:
    """
    Provides realistic mock calendar data for demo/interview purposes.
    Generates data that showcases the app's capabilities without requiring Google OAuth.
    """

    MOCK_USER = {
        'user_id': 'mock_user_123',
        'email': 'demo.user@example.com',
        'status': 'authenticated'
    }

    @staticmethod
    def get_mock_user() -> Dict[str, Any]:
        """Return mock user data for authentication bypass."""
        return MockDataService.MOCK_USER.copy()

    @staticmethod
    def get_mock_metrics() -> Dict[str, Any]:
        """
        Generate comprehensive mock metrics that demonstrate all app features.

        Returns realistic meeting data for a busy professional:
        - 3 months of historical data showing growth
        - ~10-15 meetings per week
        - Mix of internal and external collaborators
        - Significant recruiting activity
        """
        return {
            'monthly_summary': [
                {
                    'month': 'November 2024',
                    'meetings': 48,
                    'hours': 36.5
                },
                {
                    'month': 'December 2024',
                    'meetings': 52,
                    'hours': 42.0
                },
                {
                    'month': 'January 2025',
                    'meetings': 61,
                    'hours': 48.5
                }
            ],
            'weekly_averages': {
                'avg_meetings': 13.5,
                'avg_hours': 10.8
            },
            'top_attendees': [
                {'email': 'first.last@company.com', 'count': 23},
                {'email': 'user.name@domain.com', 'count': 18},
                {'email': 'john.google@gmail.com', 'count': 15},
                {'email': 'cal.endar@api.com', 'count': 12},
                {'email': 'au.dit@tool.com', 'count': 10}
            ],
            'recruiting': {
                'meetings': 14,
                'hours': 12.5
            }
        }

    @staticmethod
    def get_mock_focus_time() -> Dict[str, Any]:
        """
        Generate mock focus time analysis for last 7 work days.

        Shows realistic patterns:
        - Mix of busy days (6 meetings) and lighter days (2 meetings)
        - Focus time varies inversely with meeting load
        - Work days only (Monday-Friday pattern)
        """
        today = timezone.now()
        days_data = []

        # Generate data for last 7 work days with realistic variety
        mock_daily_patterns = [
            {'meetings': 4, 'focus_hours': 3.5, 'percentage': 35},
            {'meetings': 3, 'focus_hours': 4.2, 'percentage': 42},
            {'meetings': 5, 'focus_hours': 2.8, 'percentage': 28},
            {'meetings': 2, 'focus_hours': 5.5, 'percentage': 55},
            {'meetings': 4, 'focus_hours': 3.8, 'percentage': 38},
            {'meetings': 6, 'focus_hours': 2.0, 'percentage': 20},
            {'meetings': 3, 'focus_hours': 4.5, 'percentage': 45}
        ]

        work_day_names = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Monday', 'Tuesday']

        for i, (day_name, pattern) in enumerate(zip(work_day_names, mock_daily_patterns)):
            # Count backwards from today
            date = today - datetime.timedelta(days=6-i)
            days_data.append({
                'day_name': day_name,
                'date': date.strftime('%Y-%m-%d'),
                'num_meetings': pattern['meetings'],
                'meeting_minutes': pattern['meetings'] * 45,  # Avg 45 min per meeting
                'focus_minutes': int(pattern['focus_hours'] * 60),
                'focus_percentage': pattern['percentage']
            })

        return {
            'summary': {
                'total_days_analyzed': 7,
                'total_focus_hours': 26.3,
                'total_meeting_hours': 21.0,
                'focus_percentage': 37
            },
            'daily_breakdown': days_data
        }

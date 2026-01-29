from django.urls import path
from .api import views

urlpatterns = [
    path('auth/google/url/', views.GoogleAuthURLView.as_view(), name='google-auth-url'),
    path('auth/google/callback/', views.GoogleAuthCallbackView.as_view(), name='google-auth-callback'),
    path('calendar/sync/', views.SyncCalendarView.as_view(), name='calendar-sync'),
    path('webhook/calendar/', views.CalendarWebhookView.as_view(), name='calendar-webhook'),
    path('metrics/', views.MetricsView.as_view(), name='metrics'),
    path('focus-time/', views.FocusTimeView.as_view(), name='focus-time'),
    path('updates/stream/', views.calendar_updates_sse, name='calendar-updates-sse'),
]

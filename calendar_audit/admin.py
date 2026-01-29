from django.contrib import admin
from .models import CalendarUser, CalendarEvent

@admin.register(CalendarUser)
class CalendarUserAdmin(admin.ModelAdmin):
    list_display = ('email', 'user_id', 'updated_at')
    search_fields = ('email', 'user_id')

@admin.register(CalendarEvent)
class CalendarEventAdmin(admin.ModelAdmin):
    list_display = ('summary', 'user', 'start_time', 'duration_minutes', 'is_meeting', 'status')
    list_filter = ('is_meeting', 'status', 'meeting_type', 'user')
    search_fields = ('summary', 'description')
    date_hierarchy = 'start_time'

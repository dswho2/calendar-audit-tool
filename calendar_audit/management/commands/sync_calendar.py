from django.core.management.base import BaseCommand
from calendar_audit.models import CalendarUser
from calendar_audit.services.google_calendar_service import GoogleCalendarService

class Command(BaseCommand):
    help = 'Sync calendar events for users'

    def add_arguments(self, parser):
        parser.add_argument('--user_id', type=str, help='Sync specific user ID')

    def handle(self, *args, **options):
        user_id = options.get('user_id')
        
        if user_id:
            users = CalendarUser.objects.filter(user_id=user_id)
        else:
            users = CalendarUser.objects.all()
            
        for user in users:
            self.stdout.write(f"Syncing calendar for {user.email}...")
            try:
                service = GoogleCalendarService(user)
                count = service.sync_events()
                self.stdout.write(self.style.SUCCESS(f"Successfully synced {count} events for {user.email}"))
            except Exception as e:
                self.stdout.write(self.style.ERROR(f"Failed to sync {user.email}: {e}"))

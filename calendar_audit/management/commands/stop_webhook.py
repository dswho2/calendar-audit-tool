from django.core.management.base import BaseCommand
from django.conf import settings
from calendar_audit.models import CalendarUser
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build

class Command(BaseCommand):
    help = 'Stop webhook notifications for all users'

    def handle(self, *args, **options):
        users = CalendarUser.objects.all()

        if not users.exists():
            self.stdout.write(self.style.WARNING("No users found"))
            return

        for user in users:
            self.stdout.write(f"Stopping webhooks for {user.email}...")

            if not user.channel_id or not user.resource_id:
                self.stdout.write(self.style.WARNING(f"  No active webhook found"))
                continue

            try:
                creds = Credentials(
                    token=user.access_token,
                    refresh_token=user.refresh_token,
                    token_uri="https://oauth2.googleapis.com/token",
                    client_id=settings.GOOGLE_CLIENT_ID,
                    client_secret=settings.GOOGLE_CLIENT_SECRET,
                )
                service = build('calendar', 'v3', credentials=creds)

                # Stop the channel
                service.channels().stop(body={
                    'id': user.channel_id,
                    'resourceId': user.resource_id
                }).execute()

                self.stdout.write(self.style.SUCCESS(f"  ✓ Stopped webhook (channel_id: {user.channel_id})"))

                # Clear from database
                user.channel_id = None
                user.resource_id = None
                user.save()

            except Exception as e:
                self.stdout.write(self.style.ERROR(f"  Failed: {e}"))

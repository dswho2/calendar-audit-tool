from django.core.management.base import BaseCommand
from django.conf import settings
from calendar_audit.models import CalendarUser
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
import uuid
from django.utils import timezone
import datetime

class Command(BaseCommand):
    help = 'Register webhook for calendar push notifications'

    def handle(self, *args, **options):
        # Determine public URL
        # For dev: assume ngrok or similar in settings.WEBHOOK_URL
        webhook_url = settings.WEBHOOK_URL
        if not webhook_url or 'localhost' in webhook_url:
            self.stdout.write(self.style.WARNING(f"Warning: WEBHOOK_URL is {webhook_url}. Webhooks require a public HTTPS URL."))
            
        users = CalendarUser.objects.all()
        for user in users:
            self.stdout.write(f"Registering webhook for {user.email}...")
            
            try:
                creds = Credentials(
                    token=user.access_token,
                    refresh_token=user.refresh_token,
                    token_uri="https://oauth2.googleapis.com/token",
                    client_id=settings.GOOGLE_CLIENT_ID,
                    client_secret=settings.GOOGLE_CLIENT_SECRET,
                )
                service = build('calendar', 'v3', credentials=creds)
                
                channel_id = str(uuid.uuid4())
                expiration = (timezone.now() + datetime.timedelta(days=7)).timestamp() * 1000
                
                body = {
                    "id": channel_id,
                    "type": "web_hook",
                    "address": webhook_url,
                    # "expiration": int(expiration) # Optional
                }
                
                response = service.events().watch(calendarId='primary', body=body).execute()
                
                user.channel_id = channel_id
                user.resource_id = response['resourceId']
                user.save()
                
                self.stdout.write(self.style.SUCCESS(f"Registered! Channel ID: {channel_id}"))
                
            except Exception as e:
                self.stdout.write(self.style.ERROR(f"Failed: {e}"))

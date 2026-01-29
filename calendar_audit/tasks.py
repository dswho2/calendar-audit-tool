from background_task import background
from calendar_audit.models import CalendarUser
from calendar_audit.services.google_calendar_service import GoogleCalendarService
import logging

logger = logging.getLogger(__name__)

@background(schedule=0)
def sync_calendar_bg(user_id):
    """
    Background task to sync calendar events.
    This is called by webhooks for instantaneous updates.
    """
    print(f"[BACKGROUND TASK] Starting sync for user_id={user_id}")
    try:
        user = CalendarUser.objects.get(pk=user_id)

        service = GoogleCalendarService(user)
        count = service.sync_events()

        print(f"[BACKGROUND TASK] ✓ Synced {count} events for {user.email}")
        logger.info(f"Background sync complete for user {user.email}: {count} events processed.")

        # NOTE: Cannot broadcast from background task - it runs in separate process
        # Broadcast is done from webhook handler in main Django process

    except CalendarUser.DoesNotExist:
        print(f"[BACKGROUND TASK] ✗ User {user_id} not found")
        logger.error(f"User {user_id} not found for background sync.")
    except Exception as e:
        print(f"[BACKGROUND TASK] ✗ Error: {e}")
        logger.error(f"Background sync failed: {e}")

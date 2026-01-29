from django.conf import settings
from django.http import StreamingHttpResponse
from django.views.decorators.csrf import csrf_exempt
from django.utils.decorators import method_decorator
from rest_framework import status, views
from rest_framework.response import Response
from ..services.google_auth_service import GoogleAuthService
from ..services.google_calendar_service import GoogleCalendarService
from ..services.metrics_service import MetricsService
from ..tasks import sync_calendar_bg
from ..models import CalendarUser
from ..sse import event_stream, broadcaster
from django.utils import timezone
import datetime
import uuid

class GoogleAuthURLView(views.APIView):
    def get(self, request):
        # Mock mode: return a dummy URL with mock flag
        if settings.APP_MODE == 'mock':
            return Response({'url': 'mock://auth', 'mock_mode': True})

        service = GoogleAuthService()
        authorization_url, state = service.get_authorization_url()
        return Response({'url': authorization_url})

class GoogleAuthCallbackView(views.APIView):
    def post(self, request):
        # Mock mode: bypass OAuth and return mock user
        if settings.APP_MODE == 'mock':
            from ..services.mock_data_service import MockDataService
            return Response(MockDataService.get_mock_user())

        code = request.data.get('code')
        if not code:
            return Response({'error': 'No code provided'}, status=status.HTTP_400_BAD_REQUEST)

        try:
            service = GoogleAuthService()
            credentials, user_info = service.exchange_code_for_token(code)
            
            # Extract user info
            email = user_info.get('email')
            user_id = user_info.get('id')
            
            if not email:
                return Response({'error': 'Could not fetch email'}, status=status.HTTP_400_BAD_REQUEST)
                
            # Create or update user
            # Token expiry from credentials is usually a datetime object or None
            # If it is None, we default to 1 hour from now for safety
            expiry = credentials.expiry
            if not expiry:
                expiry = timezone.now() + datetime.timedelta(hours=1)
            elif timezone.is_naive(expiry):
                # Make timezone-aware if naive
                expiry = timezone.make_aware(expiry)

            # Prepare defaults - Google doesn't always return refresh_token on re-auth
            defaults = {
                'email': email,
                'access_token': credentials.token,
                'token_expiry': expiry,
            }

            # Only update refresh_token if we got a new one
            # (Google only sends it on first auth or if access was revoked)
            if credentials.refresh_token:
                defaults['refresh_token'] = credentials.refresh_token

            user, created = CalendarUser.objects.update_or_create(
                user_id=user_id,
                defaults=defaults
            )
            
            return Response({
                'user_id': user.user_id,
                'email': user.email,
                'status': 'authenticated',
                'message': 'Authentication successful'
            })
            
        except Exception as e:
            # Log the error for debugging
            print(f"Auth Error: {e}")
            return Response({'error': str(e)}, status=status.HTTP_400_BAD_REQUEST)

class SyncCalendarView(views.APIView):
    def post(self, request):
        # Mock mode: simulate successful sync
        if settings.APP_MODE == 'mock':
            return Response({'status': 'synced', 'count': 161, 'mock_mode': True})

        user_id = request.data.get('user_id')
        async_mode = request.data.get('async', False)  # Allow async mode via parameter

        if not user_id:
            # Try to get from authenticated user if available (e.g. session/token)
            # For this MVP, we rely on passed user_id or first user
            user = CalendarUser.objects.first()
        else:
            user = CalendarUser.objects.filter(user_id=user_id).first()

        if not user:
            return Response({'error': 'User not found'}, status=status.HTTP_404_NOT_FOUND)

        try:
            if async_mode:
                # Trigger background task
                sync_calendar_bg(user.id)
                return Response({'status': 'queued', 'message': 'Sync scheduled in background'})
            else:
                # Synchronous sync (useful for immediate feedback in UI)
                service = GoogleCalendarService(user)
                result = service.sync_events()
                return Response({'status': 'synced', 'count': result})
        except Exception as e:
            return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

@method_decorator(csrf_exempt, name='dispatch')
class CalendarWebhookView(views.APIView):
    def post(self, request):
        try:
            print(f"[WEBHOOK] Received webhook request")
            print(f"[WEBHOOK] Headers: {dict(request.headers)}")

            # Verify headers
            channel_id = request.headers.get('X-Goog-Channel-ID')
            resource_state = request.headers.get('X-Goog-Resource-State')

            print(f"[WEBHOOK] Channel ID: {channel_id}, State: {resource_state}")

            # Initial webhook verification from Google
            if resource_state == 'sync':
                print(f"[WEBHOOK] Sync verification received")
                return Response({'status': 'ok'})

            # Calendar change notification
            if resource_state == 'exists':
                # Find user by channel_id
                user = CalendarUser.objects.filter(channel_id=channel_id).first()
                if user:
                    # Trigger async background sync for instantaneous feel
                    # Schedule immediately (schedule=0)
                    sync_calendar_bg(user.id)
                    print(f"[WEBHOOK] Triggered async sync for user {user.email} (user.id={user.id})")

                    # Broadcast update to frontend via SSE (must do in main Django process, not background task)
                    broadcaster.broadcast(
                        user_id=user.user_id,
                        event_type='calendar_updated',
                        data={'status': 'syncing', 'email': user.email}
                    )
                    print(f"[WEBHOOK] Broadcasted SSE update for user {user.user_id}")
                else:
                    print(f"[WEBHOOK] Warning: No user found for channel_id={channel_id}")

            print(f"[WEBHOOK] Returning success response")
            return Response({'status': 'processed'})

        except Exception as e:
            print(f"[WEBHOOK] ERROR: {e}")
            import traceback
            traceback.print_exc()
            return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

class MetricsView(views.APIView):
    def get(self, request):
        # Mock mode: return mock metrics
        if settings.APP_MODE == 'mock':
            from ..services.mock_data_service import MockDataService
            return Response(MockDataService.get_mock_metrics())

        user_id = request.query_params.get('user_id')
        user = None
        if user_id:
            user = CalendarUser.objects.filter(user_id=user_id).first()

        if not user:
            # Fallback to first user for MVP demo if no user_id passed
            user = CalendarUser.objects.first()

        if not user:
            return Response({'error': 'User not found'}, status=status.HTTP_404_NOT_FOUND)

        service = MetricsService(user)

        data = {
            'monthly_summary': service.get_monthly_summary(),
            'weekly_averages': service.get_weekly_averages(),
            'top_attendees': service.get_top_attendees(limit=5),
            'recruiting': service.get_recruiting_metrics()
        }

        return Response(data)


class FocusTimeView(views.APIView):
    """
    On-demand focus time analysis for last 7 work days.
    Only called when user clicks "Analyze Focus Time" button.

    Focus time is defined as uninterrupted blocks of 60+ minutes without meetings.
    This helps identify "deep work" opportunities vs. fragmented schedules.
    """
    def get(self, request):
        # Mock mode: return mock focus time data
        if settings.APP_MODE == 'mock':
            from ..services.mock_data_service import MockDataService
            return Response(MockDataService.get_mock_focus_time())

        user_id = request.query_params.get('user_id')
        user = None
        if user_id:
            user = CalendarUser.objects.filter(user_id=user_id).first()

        if not user:
            # Fallback to first user for MVP demo
            user = CalendarUser.objects.first()

        if not user:
            return Response({'error': 'User not found'}, status=status.HTTP_404_NOT_FOUND)

        service = MetricsService(user)

        # Calculate for last 7 work days (Mon-Fri only)
        focus_data = service.get_focus_time_metrics(work_days=7)

        return Response(focus_data)


@csrf_exempt
def calendar_updates_sse(request):
    """
    Server-Sent Events endpoint for real-time calendar updates.
    Frontend subscribes to this to get notified when webhooks trigger syncs.
    """
    print(f"[SSE] New SSE connection request from {request.META.get('REMOTE_ADDR')}")

    user_id = request.GET.get('user_id')
    print(f"[SSE] Requested user_id: {user_id}")

    if not user_id:
        # Fallback to first user for MVP
        user = CalendarUser.objects.first()
        if user:
            user_id = str(user.user_id)
            print(f"[SSE] Using fallback user_id: {user_id}")
        else:
            print(f"[SSE] ERROR: No user found")
            return StreamingHttpResponse("data: {\"error\": \"No user found\"}\n\n", content_type='text/event-stream')

    print(f"[SSE] Creating streaming response for user {user_id}")
    response = StreamingHttpResponse(
        event_stream(user_id),
        content_type='text/event-stream; charset=utf-8'
    )
    response['Cache-Control'] = 'no-cache, no-transform'
    response['X-Accel-Buffering'] = 'no'  # Disable buffering in nginx
    # Note: Cannot set Connection header in WSGI - Django handles this
    print(f"[SSE] Streaming response created, returning to client")
    return response

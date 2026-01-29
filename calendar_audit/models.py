from django.db import models

class CalendarUser(models.Model):
    user_id = models.CharField(max_length=255, unique=True)
    email = models.EmailField()
    # OAuth tokens
    access_token = models.TextField()
    refresh_token = models.TextField(null=True, blank=True)  # Can be null on re-auth
    token_expiry = models.DateTimeField()
    # Webhook info
    channel_id = models.CharField(max_length=255, null=True, blank=True)
    resource_id = models.CharField(max_length=255, null=True, blank=True)
    last_sync = models.DateTimeField(null=True, blank=True)  # Track last successful sync

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.email

class CalendarEvent(models.Model):
    event_id = models.CharField(max_length=255, unique=True)
    user = models.ForeignKey(CalendarUser, on_delete=models.CASCADE, related_name='events')
    summary = models.CharField(max_length=500)
    description = models.TextField(blank=True, null=True)
    start_time = models.DateTimeField()
    end_time = models.DateTimeField()
    duration_minutes = models.IntegerField()
    status = models.CharField(max_length=50)
    attendees = models.JSONField(default=list)
    
    # Computed properties for filtering
    is_meeting = models.BooleanField(default=False)
    meeting_type = models.CharField(max_length=50, null=True, blank=True) # e.g., 'Internal', 'External', 'Recruiting'
    confidence_score = models.IntegerField(default=0)  # Confidence score for meeting classification
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        indexes = [
            models.Index(fields=['user', 'start_time']),
            models.Index(fields=['is_meeting']),
        ]

    def __str__(self):
        return f"{self.summary} ({self.start_time})"

import os
from google_auth_oauthlib.flow import Flow
from django.conf import settings

class GoogleAuthService:
    SCOPES = [
        'https://www.googleapis.com/auth/calendar.readonly',
        'https://www.googleapis.com/auth/userinfo.email',
        'openid'
    ]
    
    # We will trust the host header or env var for redirect_uri
    REDIRECT_URI = 'http://localhost:5173/auth/callback' # Frontend URL

    def __init__(self):
        self.client_config = {
            "web": {
                "client_id": settings.GOOGLE_CLIENT_ID,
                "client_secret": settings.GOOGLE_CLIENT_SECRET,
                "auth_uri": "https://accounts.google.com/o/oauth2/auth",
                "token_uri": "https://oauth2.googleapis.com/token",
            }
        }

    def get_authorization_url(self):
        flow = Flow.from_client_config(
            self.client_config,
            scopes=self.SCOPES
        )
        flow.redirect_uri = self.REDIRECT_URI
        authorization_url, state = flow.authorization_url(
            access_type='offline',
            include_granted_scopes='true',
            prompt='consent'  # Force consent screen to always get refresh_token
        )
        return authorization_url, state

    def exchange_code_for_token(self, code):
        flow = Flow.from_client_config(
            self.client_config,
            scopes=self.SCOPES
        )
        flow.redirect_uri = self.REDIRECT_URI
        flow.fetch_token(code=code)
        
        credentials = flow.credentials
        
        # Get user info
        session = flow.authorized_session()
        user_info = session.get('https://www.googleapis.com/userinfo/v2/me').json()
        
        return credentials, user_info

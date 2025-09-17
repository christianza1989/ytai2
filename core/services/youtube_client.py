import os
from typing import Dict, Any, Optional
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import Flow
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload
from google.auth.transport.requests import Request


class YouTubeClient:
    """
    Stateless YouTube API client for OAuth and video uploads.

    This client handles YouTube OAuth flow and video uploads without
    storing any state internally.
    """

    def __init__(self):
        """Initialize the YouTube client with OAuth configuration."""
        self.client_id = os.getenv('GOOGLE_CLIENT_ID')
        self.client_secret = os.getenv('GOOGLE_CLIENT_SECRET')

        if not self.client_id or not self.client_secret:
            raise ValueError("GOOGLE_CLIENT_ID and GOOGLE_CLIENT_SECRET environment variables are required")

        self.scopes = ['https://www.googleapis.com/auth/youtube.upload']
        self.redirect_uri = 'http://127.0.0.1:5000/oauth/youtube/callback'

    def _create_flow(self) -> Flow:
        """Create OAuth flow instance."""
        flow = Flow.from_client_config(
            {
                "web": {
                    "client_id": self.client_id,
                    "client_secret": self.client_secret,
                    "redirect_uris": [self.redirect_uri],
                    "auth_uri": "https://accounts.google.com/o/oauth2/auth",
                    "token_uri": "https://oauth2.googleapis.com/token"
                }
            },
            scopes=self.scopes,
            redirect_uri=self.redirect_uri
        )
        return flow

    def get_oauth_url(self) -> str:
        """
        Generate YouTube OAuth authorization URL.

        Returns:
            str: Authorization URL for user to grant permissions
        """
        flow = self._create_flow()
        authorization_url, state = flow.authorization_url(
            access_type='offline',
            include_granted_scopes='true',
            prompt='consent'  # Force refresh token
        )
        return authorization_url

    def exchange_code_for_credentials(self, code: str) -> Dict[str, Any]:
        """
        Exchange authorization code for OAuth credentials.

        Args:
            code: Authorization code from OAuth callback

        Returns:
            Dict: Credentials dictionary with tokens
        """
        flow = self._create_flow()
        flow.fetch_token(code=code)

        credentials = flow.credentials

        return {
            'token': credentials.token,
            'refresh_token': credentials.refresh_token,
            'token_uri': credentials.token_uri,
            'client_id': credentials.client_id,
            'client_secret': credentials.client_secret,
            'scopes': credentials.scopes,
            'expiry': credentials.expiry.isoformat() if credentials.expiry else None
        }

    def _get_credentials_from_dict(self, creds_dict: Dict[str, Any]) -> Credentials:
        """Convert credentials dictionary to Credentials object."""
        return Credentials(
            token=creds_dict['token'],
            refresh_token=creds_dict.get('refresh_token'),
            token_uri=creds_dict['token_uri'],
            client_id=creds_dict['client_id'],
            client_secret=creds_dict['client_secret'],
            scopes=creds_dict['scopes']
        )

    def upload_video(self, credentials: Dict[str, Any], video_path: str,
                    title: str, description: str) -> str:
        """
        Upload video to YouTube.

        Args:
            credentials: OAuth credentials dictionary
            video_path: Path to video file
            title: Video title
            description: Video description

        Returns:
            str: YouTube video ID
        """
        creds = self._get_credentials_from_dict(credentials)

        # Refresh token if expired
        if creds.expired and creds.refresh_token:
            creds.refresh(Request())

        # Build YouTube API service
        youtube = build('youtube', 'v3', credentials=creds)

        # Prepare video metadata
        body = {
            'snippet': {
                'title': title,
                'description': description,
                'tags': ['AI', 'Music', 'Generated'],
                'categoryId': '10'  # Music category
            },
            'status': {
                'privacyStatus': 'unlisted'  # Private for V1
            }
        }

        # Prepare media upload
        media = MediaFileUpload(video_path, chunksize=-1, resumable=True)

        # Execute upload
        request = youtube.videos().insert(
            part=','.join(body.keys()),
            body=body,
            media_body=media
        )

        response = request.execute()

        return response['id']

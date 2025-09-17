from flask import Blueprint, request, jsonify, session, redirect, url_for
from models import db, YouTubeChannel
from core.services.youtube_client import YouTubeClient
import json
import logging
import os

logger = logging.getLogger(__name__)

bp = Blueprint('oauth_youtube', __name__, url_prefix='/oauth/youtube')

@bp.route('/api/authorize/<int:channel_id>', methods=['POST'])
def start_oauth_authorization(channel_id):
    """Start YouTube OAuth authorization flow for a channel."""
    try:
        # Get channel data
        channel = YouTubeChannel.query.get(channel_id)
        if not channel:
            return jsonify({'success': False, 'error': 'Channel not found'}), 404

        # Check if channel has required credentials
        if not channel.client_id or not channel.client_secret:
            return jsonify({
                'success': False,
                'error': 'Channel missing OAuth credentials. Please save Client ID and Client Secret first.'
            }), 400

        # Create YouTube client with channel-specific credentials
        try:
            client = YouTubeClient()
            # Override with channel-specific credentials
            client.client_id = channel.client_id
            client.client_secret = channel.client_secret

            # Generate OAuth URL
            authorization_url = client.get_oauth_url()

            # Store state information in session for security
            state_token = authorization_url.split('state=')[1].split('&')[0]
            session[f'oauth_state_{channel_id}'] = state_token
            session[f'oauth_channel_{channel_id}'] = channel_id

            logger.info(f"OAuth authorization started for channel: {channel.channel_name}")

            return jsonify({
                'success': True,
                'authorization_url': authorization_url,
                'state_token': state_token,
                'flow_type': 'redirect',  # Use redirect flow for better UX
                'channel_name': channel.channel_name
            })

        except Exception as e:
            logger.error(f"Error creating OAuth flow: {str(e)}")
            return jsonify({
                'success': False,
                'error': f'Failed to create OAuth flow: {str(e)}'
            }), 500

    except Exception as e:
        logger.error(f"Error starting OAuth authorization: {str(e)}")
        return jsonify({'success': False, 'error': str(e)}), 500

@bp.route('/api/submit-code/<int:channel_id>', methods=['POST'])
def submit_authorization_code(channel_id):
    """Submit OAuth authorization code and exchange for tokens."""
    try:
        data = request.get_json()
        if not data:
            return jsonify({'success': False, 'error': 'No data provided'}), 400

        authorization_code = data.get('authorization_code', '').strip()
        state_token = data.get('state_token', '').strip()

        if not authorization_code:
            return jsonify({'success': False, 'error': 'Authorization code is required'}), 400

        # Verify state token for security
        session_state = session.get(f'oauth_state_{channel_id}')
        if not session_state or session_state != state_token:
            return jsonify({'success': False, 'error': 'Invalid state token'}), 400

        # Get channel
        channel = YouTubeChannel.query.get(channel_id)
        if not channel:
            return jsonify({'success': False, 'error': 'Channel not found'}), 404

        # Exchange code for tokens
        try:
            client = YouTubeClient()
            # Override with channel-specific credentials
            client.client_id = channel.client_id
            client.client_secret = channel.client_secret

            credentials = client.exchange_code_for_credentials(authorization_code)

            # Store tokens in database
            channel.oauth_access_token = credentials['token']
            channel.oauth_refresh_token = credentials['refresh_token']
            channel.oauth_token_uri = credentials['token_uri']
            channel.oauth_client_id = credentials['client_id']
            channel.oauth_client_secret = credentials['client_secret']
            channel.oauth_scopes = json.dumps(credentials['scopes'])

            if credentials.get('expiry'):
                from datetime import datetime
                channel.oauth_token_expiry = datetime.fromisoformat(credentials['expiry'])

            # Update channel status
            channel.status = 'active'
            channel.automation_enabled = True

            db.session.commit()

            # Clear session data
            session.pop(f'oauth_state_{channel_id}', None)
            session.pop(f'oauth_channel_{channel_id}', None)

            logger.info(f"OAuth tokens stored successfully for channel: {channel.channel_name}")

            return jsonify({
                'success': True,
                'message': f'Authorization successful for {channel.channel_name}',
                'channel_name': channel.channel_name,
                'token_expiry': credentials.get('expiry')
            })

        except Exception as e:
            logger.error(f"Error exchanging code for tokens: {str(e)}")
            return jsonify({
                'success': False,
                'error': f'Failed to exchange authorization code: {str(e)}'
            }), 500

    except Exception as e:
        logger.error(f"Error submitting authorization code: {str(e)}")
        return jsonify({'success': False, 'error': str(e)}), 500

@bp.route('/callback')
def oauth_callback():
    """Handle OAuth callback from Google."""
    try:
        # Get parameters from callback
        code = request.args.get('code')
        state = request.args.get('state')
        error = request.args.get('error')

        if error:
            logger.error(f"OAuth callback error: {error}")
            return f"OAuth Error: {error}", 400

        if not code or not state:
            return "Missing authorization code or state", 400

        # Find channel by state token
        channel_id = None
        for key, value in session.items():
            if key.startswith('oauth_state_') and value == state:
                channel_id = int(key.replace('oauth_state_', ''))
                break

        if not channel_id:
            return "Invalid state token", 400

        # Get channel
        channel = YouTubeChannel.query.get(channel_id)
        if not channel:
            return "Channel not found", 404

        # Exchange code for tokens
        try:
            client = YouTubeClient()
            client.client_id = channel.client_id
            client.client_secret = channel.client_secret

            credentials = client.exchange_code_for_credentials(code)

            # Store tokens
            channel.oauth_access_token = credentials['token']
            channel.oauth_refresh_token = credentials['refresh_token']
            channel.oauth_token_uri = credentials['token_uri']
            channel.oauth_client_id = credentials['client_id']
            channel.oauth_client_secret = credentials['client_secret']
            channel.oauth_scopes = json.dumps(credentials['scopes'])

            if credentials.get('expiry'):
                from datetime import datetime
                channel.oauth_token_expiry = datetime.fromisoformat(credentials['expiry'])

            channel.status = 'active'
            channel.automation_enabled = True

            db.session.commit()

            # Clear session
            session.pop(f'oauth_state_{channel_id}', None)
            session.pop(f'oauth_channel_{channel_id}', None)

            logger.info(f"OAuth callback successful for channel: {channel.channel_name}")

            # Redirect to success page
            return f"""
            <html>
            <head>
                <title>YouTube Authorization Successful</title>
                <style>
                    body {{
                        font-family: Arial, sans-serif;
                        text-align: center;
                        padding: 50px;
                        background-color: #f8f9fa;
                    }}
                    .success {{
                        color: #28a745;
                        font-size: 24px;
                        margin-bottom: 20px;
                    }}
                    .channel {{
                        font-weight: bold;
                        color: #007bff;
                    }}
                </style>
            </head>
            <body>
                <div class="success">✅ Authorization Successful!</div>
                <p>YouTube channel <span class="channel">{channel.channel_name}</span> has been authorized.</p>
                <p>You can now close this window and return to the application.</p>
                <script>
                    // Auto-close window after 3 seconds
                    setTimeout(function() {{
                        window.close();
                    }}, 3000);
                </script>
            </body>
            </html>
            """

        except Exception as e:
            logger.error(f"Error in OAuth callback: {str(e)}")
            return f"OAuth Error: {str(e)}", 500

    except Exception as e:
        logger.error(f"OAuth callback error: {str(e)}")
        return f"OAuth Error: {str(e)}", 500

@bp.route('/api/validate/<int:channel_id>', methods=['GET'])
def validate_oauth_credentials(channel_id):
    """Validate OAuth credentials for a channel."""
    try:
        channel = YouTubeChannel.query.get(channel_id)
        if not channel:
            return jsonify({'success': False, 'error': 'Channel not found'}), 404

        if not channel.oauth_access_token:
            return jsonify({
                'success': False,
                'error': 'No OAuth tokens found',
                'valid': False
            })

        # Create credentials dict
        creds_dict = {
            'token': channel.oauth_access_token,
            'refresh_token': channel.oauth_refresh_token,
            'token_uri': channel.oauth_token_uri or 'https://oauth2.googleapis.com/token',
            'client_id': channel.oauth_client_id or channel.client_id,
            'client_secret': channel.oauth_client_secret or channel.client_secret,
            'scopes': json.loads(channel.oauth_scopes) if channel.oauth_scopes else ['https://www.googleapis.com/auth/youtube.upload']
        }

        try:
            client = YouTubeClient()
            # Simple validation - try to create credentials object
            from google.oauth2.credentials import Credentials
            creds = Credentials(
                token=creds_dict['token'],
                refresh_token=creds_dict.get('refresh_token'),
                token_uri=creds_dict['token_uri'],
                client_id=creds_dict['client_id'],
                client_secret=creds_dict['client_secret'],
                scopes=creds_dict['scopes']
            )

            # Check if token is expired
            if creds.expired:
                return jsonify({
                    'success': True,
                    'valid': False,
                    'message': 'Access token expired',
                    'needs_refresh': True
                })

            return jsonify({
                'success': True,
                'valid': True,
                'message': 'OAuth credentials are valid',
                'token_expiry': channel.oauth_token_expiry.isoformat() if channel.oauth_token_expiry else None
            })

        except Exception as e:
            return jsonify({
                'success': True,
                'valid': False,
                'error': f'Invalid credentials: {str(e)}'
            })

    except Exception as e:
        logger.error(f"Error validating OAuth credentials: {str(e)}")
        return jsonify({'success': False, 'error': str(e)}), 500

@bp.route('/api/refresh-token/<int:channel_id>', methods=['POST'])
def refresh_oauth_token(channel_id):
    """Refresh OAuth access token for a channel."""
    try:
        channel = YouTubeChannel.query.get(channel_id)
        if not channel:
            return jsonify({'success': False, 'error': 'Channel not found'}), 404

        if not channel.oauth_refresh_token:
            return jsonify({'success': False, 'error': 'No refresh token available'}), 400

        # Create credentials dict
        creds_dict = {
            'token': channel.oauth_access_token,
            'refresh_token': channel.oauth_refresh_token,
            'token_uri': channel.oauth_token_uri or 'https://oauth2.googleapis.com/token',
            'client_id': channel.oauth_client_id or channel.client_id,
            'client_secret': channel.oauth_client_secret or channel.client_secret,
            'scopes': json.loads(channel.oauth_scopes) if channel.oauth_scopes else ['https://www.googleapis.com/auth/youtube.upload']
        }

        try:
            from google.oauth2.credentials import Credentials
            from google.auth.transport.requests import Request

            creds = Credentials(
                token=creds_dict['token'],
                refresh_token=creds_dict['refresh_token'],
                token_uri=creds_dict['token_uri'],
                client_id=creds_dict['client_id'],
                client_secret=creds_dict['client_secret'],
                scopes=creds_dict['scopes']
            )

            # Refresh the token
            creds.refresh(Request())

            # Update database with new token
            channel.oauth_access_token = creds.token
            if creds.expiry:
                channel.oauth_token_expiry = creds.expiry

            db.session.commit()

            return jsonify({
                'success': True,
                'message': 'Access token refreshed successfully',
                'new_expiry': creds.expiry.isoformat() if creds.expiry else None
            })

        except Exception as e:
            logger.error(f"Error refreshing OAuth token: {str(e)}")
            return jsonify({
                'success': False,
                'error': f'Failed to refresh token: {str(e)}'
            }), 500

    except Exception as e:
        logger.error(f"Error refreshing OAuth token: {str(e)}")
        return jsonify({'success': False, 'error': str(e)}), 500

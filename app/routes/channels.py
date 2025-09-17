from flask import Blueprint, request, jsonify, redirect, session, url_for, render_template
from models import db, YouTubeChannel
from core.services import YouTubeClient
from core.utils import encrypt_credentials, decrypt_credentials
import json

bp = Blueprint('channels', __name__, url_prefix='/channels')

@bp.route('', methods=['POST'])
def create_channel():
    """
    Create a new YouTube channel.

    Expects JSON: {"name": "My Channel"}
    Returns: {"channel_id": 1, "name": "My Channel", "status": "pending_auth"}
    """
    try:
        data = request.get_json()
        if not data or 'name' not in data:
            return jsonify({'error': 'Channel name is required'}), 400

        name = data['name'].strip()
        if not name:
            return jsonify({'error': 'Channel name cannot be empty'}), 400

        # Create channel
        channel = YouTubeChannel(name=name, status='pending_auth')
        db.session.add(channel)
        db.session.commit()

        return jsonify({
            'channel_id': channel.id,
            'name': channel.name,
            'status': channel.status
        })

    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

@bp.route('/<int:channel_id>/authorize', methods=['GET'])
def authorize_channel(channel_id):
    """
    Initiate YouTube OAuth authorization for a channel.

    Redirects user to Google OAuth page.
    """
    try:
        channel = db.session.get(YouTubeChannel, channel_id)
        if not channel:
            return jsonify({'error': 'Channel not found'}), 404

        # Store channel_id in session for callback
        session['oauth_channel_id'] = channel_id

        # Get OAuth URL
        youtube_client = YouTubeClient()
        auth_url = youtube_client.get_oauth_url()

        return redirect(auth_url)

    except Exception as e:
        return jsonify({'error': str(e)}), 500

@bp.route('/oauth-callback', methods=['GET'])
def oauth_callback():
    """
    Handle OAuth callback from Google.

    Exchanges authorization code for credentials and saves them.
    """
    try:
        # Get parameters from callback
        code = request.args.get('code')
        error = request.args.get('error')

        if error:
            return f"OAuth error: {error}", 400

        if not code:
            return "Authorization code missing", 400

        # Get channel_id from session
        channel_id = session.get('oauth_channel_id')
        if not channel_id:
            return "Session expired. Please try again.", 400

        channel = db.session.get(YouTubeChannel, channel_id)
        if not channel:
            return "Channel not found", 404

        # Exchange code for credentials
        youtube_client = YouTubeClient()
        credentials = youtube_client.exchange_code_for_credentials(code)

        # Encrypt credentials
        encrypted_creds = encrypt_credentials(credentials)

        # Save encrypted credentials
        channel.oauth_credentials = encrypted_creds
        channel.status = 'active'
        db.session.commit()

        # Clear session
        session.pop('oauth_channel_id', None)

        return f"""
        <h1>Success!</h1>
        <p>YouTube channel "{channel.name}" has been authorized successfully.</p>
        <p>You can now generate and upload videos to this channel.</p>
        <a href="{url_for('main.index')}">Return to Home</a>
        """

    except Exception as e:
        db.session.rollback()
        return f"OAuth callback error: {str(e)}", 500

# Template route for YouTube channels page
@bp.route('/youtube-channels', methods=['GET'])
def youtube_channels_page():
    """Render the YouTube channels management page."""
    return render_template('youtube_channels.html')

# API routes for channel management
@bp.route('/api/channels', methods=['GET'])
def get_channels():
    """Get all YouTube channels."""
    try:
        channels = YouTubeChannel.query.all()
        channels_data = []

        for channel in channels:
            # Decrypt credentials to get channel info (without exposing secrets)
            channel_info = {
                'id': channel.id,
                'name': channel.name,
                'youtube_channel_id': channel.youtube_channel_id,
                'status': channel.status,
                'created_at': channel.created_at.isoformat() if channel.created_at else None,
                'updated_at': channel.updated_at.isoformat() if channel.updated_at else None,
                'api_key': channel.api_key,
                'client_id': channel.client_id,
                'selected_genres': channel.selected_genres,
                'upload_schedule': channel.upload_schedule
            }
            channels_data.append(channel_info)

        return jsonify({'success': True, 'channels': channels_data})

    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@bp.route('/api/channels', methods=['POST'])
def create_or_update_channel():
    """Create a new channel or update existing one."""
    try:
        data = request.get_json()
        if not data:
            return jsonify({'success': False, 'error': 'No data provided'}), 400

        channel_id = data.get('id')

        if channel_id:
            # Update existing channel
            channel = db.session.get(YouTubeChannel, channel_id)
            if not channel:
                return jsonify({'success': False, 'error': 'Channel not found'}), 404
        else:
            # Create new channel
            channel = YouTubeChannel()
            db.session.add(channel)

        # Update channel fields
        if 'name' in data:
            channel.name = data['name'].strip()
        if 'api_key' in data:
            channel.api_key = data['api_key']
        if 'client_id' in data:
            channel.client_id = data['client_id']
        if 'client_secret' in data:
            channel.client_secret = data['client_secret']
        if 'selected_genres' in data:
            channel.selected_genres = json.dumps(data['selected_genres'])
        if 'upload_schedule' in data:
            channel.upload_schedule = json.dumps(data['upload_schedule'])

        db.session.commit()

        return jsonify({
            'success': True,
            'channel': {
                'id': channel.id,
                'name': channel.name,
                'status': channel.status,
                'api_key': channel.api_key,
                'client_id': channel.client_id,
                'selected_genres': channel.selected_genres,
                'upload_schedule': channel.upload_schedule
            }
        })

    except Exception as e:
        db.session.rollback()
        return jsonify({'success': False, 'error': str(e)}), 500

@bp.route('/api/channels/<int:channel_id>', methods=['DELETE'])
def delete_channel(channel_id):
    """Delete a YouTube channel."""
    try:
        channel = db.session.get(YouTubeChannel, channel_id)
        if not channel:
            return jsonify({'success': False, 'error': 'Channel not found'}), 404

        db.session.delete(channel)
        db.session.commit()

        return jsonify({'success': True, 'message': 'Channel deleted successfully'})

    except Exception as e:
        db.session.rollback()
        return jsonify({'success': False, 'error': str(e)}), 500

@bp.route('/api/channels/<int:channel_id>/authorize', methods=['GET'])
def get_authorization_url(channel_id):
    """Get OAuth authorization URL for a channel."""
    try:
        channel = db.session.get(YouTubeChannel, channel_id)
        if not channel:
            return jsonify({'success': False, 'error': 'Channel not found'}), 404

        # Store channel_id in session for callback
        session['oauth_channel_id'] = channel_id

        # Get OAuth URL
        youtube_client = YouTubeClient()
        auth_url = youtube_client.get_oauth_url()

        return jsonify({'success': True, 'authorization_url': auth_url})

    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

# Update OAuth callback route to use new prefix
@bp.route('/oauth/callback', methods=['GET'])
def oauth_callback_new():
    """
    Handle OAuth callback from Google (updated route).

    Exchanges authorization code for credentials and saves them.
    """
    try:
        # Get parameters from callback
        code = request.args.get('code')
        error = request.args.get('error')

        if error:
            return jsonify({'success': False, 'error': f'OAuth error: {error}'}), 400

        if not code:
            return jsonify({'success': False, 'error': 'Authorization code missing'}), 400

        # Get channel_id from session
        channel_id = session.get('oauth_channel_id')
        if not channel_id:
            return jsonify({'success': False, 'error': 'Session expired. Please try again.'}), 400

        channel = db.session.get(YouTubeChannel, channel_id)
        if not channel:
            return jsonify({'success': False, 'error': 'Channel not found'}), 404

        # Exchange code for credentials
        youtube_client = YouTubeClient()
        credentials = youtube_client.exchange_code_for_credentials(code)

        # Encrypt credentials
        encrypted_creds = encrypt_credentials(credentials)

        # Save encrypted credentials
        channel.oauth_credentials = encrypted_creds
        channel.status = 'active'
        db.session.commit()

        # Clear session
        session.pop('oauth_channel_id', None)

        return jsonify({
            'success': True,
            'message': f'YouTube channel "{channel.name}" has been authorized successfully.',
            'channel': {
                'id': channel.id,
                'name': channel.name,
                'status': channel.status
            }
        })

    except Exception as e:
        db.session.rollback()
        return jsonify({'success': False, 'error': str(e)}), 500

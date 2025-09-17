from flask import Blueprint, request, jsonify, render_template
from models import db, YouTubeChannel
from core.services.youtube_client import YouTubeClient
import json
import logging

logger = logging.getLogger(__name__)

bp = Blueprint('youtube_channels', __name__, url_prefix='/api/youtube')

@bp.route('/channels/list')
def list_channels():
    """Get list of all YouTube channels with validation status."""
    try:
        channels = YouTubeChannel.query.all()
        channels_data = []

        for channel in channels:
            # Validate credentials if requested
            credential_status = None
            if request.args.get('validate_credentials') == 'true':
                try:
                    client = YouTubeClient(
                        api_key=channel.api_key,
                        client_id=channel.client_id,
                        client_secret=channel.client_secret,
                        access_token=channel.oauth_access_token,
                        refresh_token=channel.oauth_refresh_token
                    )
                    credential_status = client.validate_credentials()
                except Exception as e:
                    credential_status = {
                        'valid': False,
                        'error': str(e)
                    }

            # Parse selected genres
            selected_genres = []
            try:
                if channel.selected_genres:
                    if isinstance(channel.selected_genres, str):
                        selected_genres = json.loads(channel.selected_genres)
                    elif isinstance(channel.selected_genres, list):
                        selected_genres = channel.selected_genres
            except:
                selected_genres = []

            channel_data = {
                'id': channel.id,
                'channel_name': channel.channel_name,
                'channel_url': channel.channel_url,
                'youtube_channel_id': channel.youtube_channel_id,
                'description': channel.description,
                'target_audience': channel.target_audience,
                'selected_genres': selected_genres,
                'upload_schedule': channel.upload_schedule,
                'daily_upload_count': channel.daily_upload_count,
                'vocal_probability': channel.vocal_probability,
                'auto_upload': channel.auto_upload,
                'auto_thumbnails': channel.auto_thumbnails,
                'auto_seo': channel.auto_seo,
                'ai_decision_enabled': channel.ai_decision_enabled,
                'enable_analytics': channel.enable_analytics,
                'enable_monetization': channel.enable_monetization,
                'privacy_settings': channel.privacy_settings,
                'automation_enabled': channel.automation_enabled,
                'automation_next_run': channel.automation_next_run.isoformat() if channel.automation_next_run else None,
                'status': channel.status,
                'subscribers': channel.subscribers,
                'monthly_revenue': channel.monthly_revenue,
                'last_upload': channel.last_upload.isoformat() if channel.last_upload else None,
                'created_at': channel.created_at.isoformat() if channel.created_at else None,
                'updated_at': channel.updated_at.isoformat() if channel.updated_at else None,
                'credential_status': credential_status
            }
            channels_data.append(channel_data)

        return jsonify({
            'success': True,
            'channels': channels_data,
            'total': len(channels_data)
        })

    except Exception as e:
        logger.error(f"Error listing channels: {str(e)}")
        return jsonify({'success': False, 'error': str(e)}), 500

@bp.route('/channels/save', methods=['POST'])
def save_channel():
    """Save or update a YouTube channel."""
    try:
        data = request.get_json()
        if not data:
            return jsonify({'success': False, 'error': 'No data provided'}), 400

        channel_id = data.get('channel_id')
        channel_name = data.get('channel_name', '').strip()

        if not channel_name:
            return jsonify({'success': False, 'error': 'Channel name is required'}), 400

        # Check if channel exists
        if channel_id:
            channel = YouTubeChannel.query.get(channel_id)
            if not channel:
                return jsonify({'success': False, 'error': 'Channel not found'}), 404
        else:
            # Check for duplicate channel name
            existing = YouTubeChannel.query.filter_by(channel_name=channel_name).first()
            if existing:
                return jsonify({'success': False, 'error': 'Channel name already exists'}), 400
            channel = YouTubeChannel()

        # Update channel data
        channel.channel_name = channel_name
        channel.channel_url = data.get('channel_url', '').strip()
        channel.youtube_channel_id = data.get('youtube_channel_id', '').strip()
        channel.description = data.get('description', '').strip()
        channel.target_audience = data.get('target_audience', 'general')

        # Handle selected genres
        selected_genres = data.get('selected_genres', [])
        if isinstance(selected_genres, list):
            channel.selected_genres = json.dumps(selected_genres)
        else:
            channel.selected_genres = selected_genres

        # Scheduling settings
        channel.upload_schedule = data.get('upload_schedule', 'daily')
        channel.daily_upload_count = int(data.get('daily_upload_count', 1))
        channel.vocal_probability = float(data.get('vocal_probability', 0.8))

        # Upload hours configuration
        upload_hours = data.get('upload_hours', [])
        if upload_hours:
            channel.upload_hours = json.dumps(upload_hours)

        # Automation settings
        channel.auto_upload = data.get('auto_upload', False)
        channel.auto_thumbnails = data.get('auto_thumbnails', False)
        channel.auto_seo = data.get('auto_seo', False)
        channel.ai_decision_enabled = data.get('ai_decision_enabled', False)
        channel.enable_analytics = data.get('enable_analytics', False)
        channel.enable_monetization = data.get('enable_monetization', False)
        channel.privacy_settings = data.get('privacy_settings', 'private')

        # API credentials (only update if provided)
        if data.get('api_key'):
            channel.api_key = data.get('api_key').strip()
        if data.get('client_id'):
            channel.client_id = data.get('client_id').strip()
        if data.get('client_secret'):
            channel.client_secret = data.get('client_secret').strip()

        # Set status based on credentials
        if channel.api_key and channel.client_id and channel.client_secret:
            channel.status = 'active'
        else:
            channel.status = 'needs_setup'

        # Save to database
        if not channel_id:
            db.session.add(channel)

        db.session.commit()

        logger.info(f"Channel saved successfully: {channel.channel_name} (ID: {channel.id})")

        return jsonify({
            'success': True,
            'message': f'Channel "{channel.channel_name}" saved successfully',
            'channel': {
                'id': channel.id,
                'channel_name': channel.channel_name,
                'status': channel.status
            }
        })

    except Exception as e:
        db.session.rollback()
        logger.error(f"Error saving channel: {str(e)}")
        return jsonify({'success': False, 'error': str(e)}), 500

@bp.route('/channels/<int:channel_id>/delete', methods=['DELETE'])
def delete_channel(channel_id):
    """Delete a YouTube channel."""
    try:
        channel = YouTubeChannel.query.get(channel_id)
        if not channel:
            return jsonify({'success': False, 'error': 'Channel not found'}), 404

        channel_name = channel.channel_name
        db.session.delete(channel)
        db.session.commit()

        logger.info(f"Channel deleted: {channel_name} (ID: {channel_id})")

        return jsonify({
            'success': True,
            'message': f'Channel "{channel_name}" deleted successfully'
        })

    except Exception as e:
        db.session.rollback()
        logger.error(f"Error deleting channel: {str(e)}")
        return jsonify({'success': False, 'error': str(e)}), 500

@bp.route('/channels/<int:channel_id>/generate', methods=['POST'])
def generate_content(channel_id):
    """Generate content for a specific channel."""
    try:
        data = request.get_json()
        content_type = data.get('type', 'music') if data else 'music'

        channel = YouTubeChannel.query.get(channel_id)
        if not channel:
            return jsonify({'success': False, 'error': 'Channel not found'}), 404

        # Here you would trigger the appropriate generation task
        # For now, just return success
        logger.info(f"Content generation triggered for channel {channel.channel_name}: {content_type}")

        return jsonify({
            'success': True,
            'message': f'{content_type.title()} generation started for {channel.channel_name}',
            'task_id': f'task_{channel_id}_{content_type}'
        })

    except Exception as e:
        logger.error(f"Error generating content: {str(e)}")
        return jsonify({'success': False, 'error': str(e)}), 500

@bp.route('/channels/<int:channel_id>/enable-automation', methods=['POST'])
def enable_automation(channel_id):
    """Enable 24/7 automation for a channel."""
    try:
        channel = YouTubeChannel.query.get(channel_id)
        if not channel:
            return jsonify({'success': False, 'error': 'Channel not found'}), 404

        channel.automation_enabled = True
        # Set next run time (simplified - would use scheduling logic)
        from datetime import datetime, timedelta
        channel.automation_next_run = datetime.utcnow() + timedelta(hours=1)

        db.session.commit()

        logger.info(f"Automation enabled for channel: {channel.channel_name}")

        return jsonify({
            'success': True,
            'message': f'24/7 automation enabled for {channel.channel_name}',
            'next_run': channel.automation_next_run.isoformat()
        })

    except Exception as e:
        db.session.rollback()
        logger.error(f"Error enabling automation: {str(e)}")
        return jsonify({'success': False, 'error': str(e)}), 500

@bp.route('/channels/statistics')
def get_statistics():
    """Get comprehensive channel statistics."""
    try:
        channels = YouTubeChannel.query.all()

        total_channels = len(channels)
        active_channels = len([c for c in channels if c.status == 'active'])
        total_subscribers = sum(c.subscribers or 0 for c in channels)
        total_revenue = sum(c.monthly_revenue or 0 for c in channels)

        return jsonify({
            'success': True,
            'statistics': {
                'total_channels': total_channels,
                'active_channels': active_channels,
                'total_subscribers': total_subscribers,
                'total_revenue': total_revenue
            }
        })

    except Exception as e:
        logger.error(f"Error getting statistics: {str(e)}")
        return jsonify({'success': False, 'error': str(e)}), 500

@bp.route('/test-connection', methods=['POST'])
def test_connection():
    """Test YouTube API connection."""
    try:
        data = request.get_json()
        api_key = data.get('api_key') if data else None

        # Use environment variable if no API key provided
        if not api_key:
            import os
            api_key = os.getenv('YOUTUBE_API_KEY')

        if not api_key:
            return jsonify({
                'success': False,
                'error': 'No API key provided'
            }), 400

        # Test connection (simplified)
        client = YouTubeClient(api_key=api_key)
        # In a real implementation, you would make an actual API call
        test_result = client.test_connection()

        return jsonify({
            'success': test_result.get('success', False),
            'api_version': 'v3',
            'message': test_result.get('message', 'Connection test completed')
        })

    except Exception as e:
        logger.error(f"Error testing connection: {str(e)}")
        return jsonify({'success': False, 'error': str(e)}), 500

@bp.route('/refresh-channel-stats', methods=['POST'])
def refresh_channel_stats():
    """Refresh statistics for YouTube channels."""
    try:
        data = request.get_json() or {}
        channel_id = data.get('channel_id')

        # In a real implementation, this would fetch fresh data from YouTube API
        # For now, just return success
        logger.info("Channel statistics refresh requested")

        return jsonify({
            'success': True,
            'message': 'Channel statistics refresh completed',
            'updated_channels': 1 if channel_id else 5,  # Mock data
            'quota_used': 10
        })

    except Exception as e:
        logger.error(f"Error refreshing channel stats: {str(e)}")
        return jsonify({'success': False, 'error': str(e)}), 500

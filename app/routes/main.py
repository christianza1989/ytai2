import logging
from flask import Blueprint, request, jsonify, render_template
from celery import chain
from models import db, GeneratedVideo
from tasks.generation import generate_assets_task, create_video_file_task
from tasks.youtube import upload_to_youtube_task
import json
import os

logger = logging.getLogger(__name__)

bp = Blueprint('main', __name__)

@bp.route('/')
def index():
    return render_template('dashboard.html')

@bp.route('/dashboard')
def dashboard():
    """Render the main dashboard page."""
    return render_template('dashboard.html')

@bp.route('/channels')
def channels():
    return render_template('channels.html')

@bp.route('/generate')
def generate():
    return render_template('generator.html')

@bp.route('/gallery')
def gallery():
    return render_template('gallery.html')

@bp.route('/music-generator')
def music_generator():
    """Render the music generator page."""
    return render_template('music_generator.html')

@bp.route('/music-gallery')
def music_gallery():
    """Render the music gallery page."""
    return render_template('music_gallery.html')

@bp.route('/automation-control-center')
def automation_control_center():
    """Render the 24/7 automation control center page."""
    return render_template('automation_control_center.html')

@bp.route('/music-queue')
def music_queue():
    """Render the music queue management page."""
    return render_template('music_queue.html')

@bp.route('/voice-empire')
def voice_empire():
    """Render the Voice Empire page."""
    return render_template('voice_empire.html')

@bp.route('/youtube-channels')
def youtube_channels():
    """Render the YouTube Channels Manager page."""
    return render_template('youtube_channels.html')

@bp.route('/api-config')
def api_config():
    """Render the API Configuration page."""
    return render_template('api_config.html')

@bp.route('/api/music-gallery', methods=['GET'])
def get_music_gallery():
    """Get music gallery tracks with filtering, searching, and sorting capabilities."""
    try:
        from models import MusicQueueTrack
        from sqlalchemy import or_, and_, desc, asc

        # Get query parameters
        status_filter = request.args.get('status', 'all')
        genre_filter = request.args.get('genre', 'all')
        search_query = request.args.get('q', '').strip()
        sort_by = request.args.get('sort_by', 'newest')

        # Base query
        query = MusicQueueTrack.query

        # Apply status filter
        if status_filter != 'all':
            query = query.filter(MusicQueueTrack.status == status_filter)

        # Apply genre filter
        if genre_filter != 'all':
            query = query.filter(MusicQueueTrack.genre == genre_filter)

        # Apply search filter
        if search_query:
            search_filter = f"%{search_query}%"
            query = query.filter(
                or_(
                    MusicQueueTrack.title.ilike(search_filter),
                    MusicQueueTrack.genre.ilike(search_filter),
                    MusicQueueTrack.mood.ilike(search_filter)
                )
            )

        # Apply sorting
        if sort_by == 'newest':
            query = query.order_by(desc(MusicQueueTrack.created_at))
        elif sort_by == 'oldest':
            query = query.order_by(asc(MusicQueueTrack.created_at))
        elif sort_by == 'quality_score_desc':
            query = query.order_by(desc(MusicQueueTrack.quality_score))
        elif sort_by == 'quality_score_asc':
            query = query.order_by(asc(MusicQueueTrack.quality_score))
        elif sort_by == 'title':
            query = query.order_by(asc(MusicQueueTrack.title))

        # Execute query
        tracks = query.all()

        # Calculate statistics
        total_tracks = len(tracks)
        available_tracks = len([t for t in tracks if t.status == 'available'])
        used_tracks = len([t for t in tracks if t.status == 'used'])
        archived_tracks = len([t for t in tracks if t.status == 'archived'])

        total_duration = sum(t.duration for t in tracks if t.duration)
        avg_quality = sum(t.quality_score for t in tracks) / total_tracks if total_tracks > 0 else 0.0
        avg_success_rate = sum(t.success_rate for t in tracks) / total_tracks if total_tracks > 0 else 0.0

        # Get unique values for filters
        all_genres = list(set(t.genre for t in tracks if t.genre))
        all_genres.sort()

        all_moods = list(set(t.mood for t in tracks if t.mood))
        all_moods.sort()

        # Format tracks for response
        tracks_data = []
        for track in tracks:
            tracks_data.append({
                'id': track.id,
                'title': track.title,
                'audio_url': track.audio_url,
                'image_url': track.image_url,
                'genre': track.genre,
                'mood': track.mood,
                'duration': track.duration,
                'quality_score': track.quality_score,
                'status': track.status,
                'usage_count': track.usage_count,
                'success_rate': track.success_rate,
                'created_at': track.created_at.isoformat() if track.created_at else None,
                'used_at': track.used_at.isoformat() if track.used_at else None,
                'source_video_id': track.source_video_id
            })

        return jsonify({
            'success': True,
            'tracks': tracks_data,
            'stats': {
                'total': total_tracks,
                'available': available_tracks,
                'used': used_tracks,
                'archived': archived_tracks,
                'total_duration': total_duration,
                'avg_quality': avg_quality,
                'success_rate': avg_success_rate
            },
            'filters': {
                'genres': all_genres,
                'moods': all_moods
            }
        })

    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@bp.route('/api/music-queue/<int:track_id>', methods=['GET'])
def get_music_queue_track(track_id):
    """Get a specific music queue track."""
    try:
        from models import MusicQueueTrack

        track = MusicQueueTrack.query.get(track_id)
        if not track:
            return jsonify({'success': False, 'error': 'Track not found'}), 404

        return jsonify({
            'success': True,
            'track': {
                'id': track.id,
                'title': track.title,
                'audio_url': track.audio_url,
                'image_url': track.image_url,
                'genre': track.genre,
                'mood': track.mood,
                'duration': track.duration,
                'quality_score': track.quality_score,
                'status': track.status,
                'usage_count': track.usage_count,
                'success_rate': track.success_rate,
                'created_at': track.created_at.isoformat() if track.created_at else None,
                'used_at': track.used_at.isoformat() if track.used_at else None
            }
        })

    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@bp.route('/api/music-queue/<int:track_id>/prioritize', methods=['POST'])
def prioritize_music_queue_track(track_id):
    """Increase the quality score of a music queue track."""
    try:
        from models import MusicQueueTrack

        track = MusicQueueTrack.query.get(track_id)
        if not track:
            return jsonify({'success': False, 'error': 'Track not found'}), 404

        # Increase quality score
        track.quality_score = min(track.quality_score + 0.2, 1.0)
        db.session.commit()

        return jsonify({
            'success': True,
            'message': 'Track prioritized successfully',
            'new_quality_score': track.quality_score
        })

    except Exception as e:
        db.session.rollback()
        return jsonify({'success': False, 'error': str(e)}), 500

@bp.route('/api/music-queue/<int:track_id>/archive', methods=['POST'])
def archive_music_queue_track(track_id):
    """Archive a music queue track."""
    try:
        from models import MusicQueueTrack

        track = MusicQueueTrack.query.get(track_id)
        if not track:
            return jsonify({'success': False, 'error': 'Track not found'}), 404

        track.status = 'archived'
        db.session.commit()

        return jsonify({
            'success': True,
            'message': 'Track archived successfully'
        })

    except Exception as e:
        db.session.rollback()
        return jsonify({'success': False, 'error': str(e)}), 500

@bp.route('/api/automation/status', methods=['GET'])
def get_automation_status():
    """Get comprehensive automation system status."""
    try:
        from models import YouTubeChannel, AutomationRun, MusicQueueTrack, GeneratedVideo
        from datetime import datetime, timedelta

        # System status
        system_status = "running"  # Could be enhanced to check Celery status

        # Channel statistics
        total_channels = YouTubeChannel.query.count()
        active_channels = YouTubeChannel.query.filter_by(automation_enabled=True).count()

        # Today's generation statistics
        today_start = datetime.utcnow().replace(hour=0, minute=0, second=0, microsecond=0)
        total_generated_today = GeneratedVideo.query.filter(
            GeneratedVideo.created_at >= today_start
        ).count()

        # Calculate uptime (simplified - in production would track actual service uptime)
        uptime_seconds = 3600 * 3 + 45 * 60  # Mock 3h 45m for demo
        uptime_hours = uptime_seconds // 3600
        uptime_minutes = (uptime_seconds % 3600) // 60
        uptime = f"{uptime_hours}h {uptime_minutes}m"

        # Channel performance data
        channels = YouTubeChannel.query.all()
        channel_performance = []

        for channel in channels:
            # Count videos generated today for this channel
            videos_today = GeneratedVideo.query.filter(
                GeneratedVideo.channel_id == channel.id,
                GeneratedVideo.created_at >= today_start
            ).count()

            # Get recent automation runs
            recent_runs = AutomationRun.query.filter_by(channel_id=channel.id)\
                .order_by(AutomationRun.created_at.desc()).limit(1).all()

            last_activity = "Never"
            if recent_runs:
                last_activity = recent_runs[0].created_at.strftime("%H:%M")
            elif channel.last_run_at:
                last_activity = channel.last_run_at.strftime("%H:%M")

            channel_performance.append({
                'channel_name': channel.name,
                'genre': getattr(channel, 'selected_genres', 'All') or 'All',
                'status': 'Active' if channel.automation_enabled else 'Inactive',
                'generated_today': videos_today,
                'last_activity': last_activity
            })

        # Live activity feed (recent automation runs)
        recent_activities = AutomationRun.query\
            .order_by(AutomationRun.created_at.desc())\
            .limit(10).all()

        live_activity_feed = []
        for run in recent_activities:
            channel = YouTubeChannel.query.get(run.channel_id)
            channel_name = channel.name if channel else "Unknown"

            status_messages = {
                'scheduled': f'Dispatcher scheduled for {channel_name}',
                'running': f'Automation started for {channel_name}',
                'completed': f'Automation completed for {channel_name} ({run.tracks_used} tracks used)',
                'failed': f'Automation failed for {channel_name}: {run.error_message or "Unknown error"}',
                'cancelled': f'Automation cancelled for {channel_name}'
            }

            message = status_messages.get(run.status, f'Automation {run.status} for {channel_name}')
            live_activity_feed.append({
                'timestamp': run.created_at.strftime("%H:%M:%S"),
                'message': message
            })

        # Queue statistics
        queue_stats = {
            'available_tracks': MusicQueueTrack.query.filter_by(status='available').count(),
            'used_tracks': MusicQueueTrack.query.filter_by(status='used').count(),
            'total_tracks': MusicQueueTrack.query.count()
        }

        return jsonify({
            'success': True,
            'system_status': system_status,
            'active_channels': active_channels,
            'total_channels': total_channels,
            'total_generated_today': total_generated_today,
            'uptime': uptime,
            'channel_performance': channel_performance,
            'live_activity_feed': live_activity_feed,
            'queue_stats': queue_stats
        })

    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@bp.route('/api/dashboard/stats', methods=['GET'])
def get_dashboard_stats():
    """Get comprehensive dashboard statistics from the entire system."""
    try:
        from models import YouTubeChannel, AutomationRun, MusicQueueTrack, GeneratedVideo
        from datetime import datetime, timedelta

        # Time ranges
        now = datetime.utcnow()
        last_24h = now - timedelta(hours=24)
        today_start = now.replace(hour=0, minute=0, second=0, microsecond=0)

        # Project Statistics
        total_videos = GeneratedVideo.query.count()
        total_channels = YouTubeChannel.query.count()
        videos_today = GeneratedVideo.query.filter(
            GeneratedVideo.created_at >= today_start
        ).count()

        # Automation Statistics
        active_channels = YouTubeChannel.query.filter_by(automation_enabled=True).count()
        automation_runs_24h = AutomationRun.query.filter(
            AutomationRun.created_at >= last_24h
        ).count()

        # Count currently running automation tasks (simplified)
        running_tasks = AutomationRun.query.filter_by(status='running').count()

        # Content Statistics
        available_tracks = MusicQueueTrack.query.filter_by(status='available').count()
        total_queue_duration = sum(
            track.duration for track in MusicQueueTrack.query.filter_by(status='available').all()
            if track.duration
        )

        # Financial Statistics (simulated from channel data)
        total_revenue = sum(
            channel.monthly_revenue or 0
            for channel in YouTubeChannel.query.all()
        )

        # Recent Activity (last 5 completed/failed automation runs)
        recent_activity = AutomationRun.query.filter(
            AutomationRun.status.in_(['completed', 'failed'])
        ).order_by(
            AutomationRun.created_at.desc()
        ).limit(5).all()

        recent_activity_data = []
        for run in recent_activity:
            channel = YouTubeChannel.query.get(run.channel_id)
            channel_name = channel.name if channel else "Unknown"

            # Get tracks used/generated info
            tracks_info = ""
            if run.tracks_used and run.tracks_used > 0:
                tracks_info = f"Used {run.tracks_used} queued tracks"
            elif run.new_tracks_generated and run.new_tracks_generated > 0:
                tracks_info = f"Generated {run.new_tracks_generated} new tracks"

            recent_activity_data.append({
                'id': run.id,
                'channel_name': channel_name,
                'status': run.status,
                'message': f"Automation {run.status} for {channel_name}",
                'details': tracks_info,
                'timestamp': run.created_at.strftime("%H:%M"),
                'date': run.created_at.strftime("%Y-%m-%d")
            })

        # System Health (simplified)
        system_health = {
            'database': 'connected',
            'celery': 'running',  # Could be enhanced with actual health checks
            'api_services': 'operational',
            'storage': 'healthy'
        }

        # Performance Metrics
        avg_generation_time = 0  # Could be calculated from automation runs
        success_rate = 0  # Could be calculated from automation runs

        if automation_runs_24h > 0:
            successful_runs = AutomationRun.query.filter(
                AutomationRun.created_at >= last_24h,
                AutomationRun.status == 'completed'
            ).count()
            success_rate = (successful_runs / automation_runs_24h) * 100

        return jsonify({
            'success': True,
            'stats': {
                'project': {
                    'total_videos': total_videos,
                    'total_channels': total_channels,
                    'videos_today': videos_today
                },
                'automation': {
                    'active_channels': active_channels,
                    'runs_24h': automation_runs_24h,
                    'running_tasks': running_tasks,
                    'success_rate': round(success_rate, 1)
                },
                'content': {
                    'available_tracks': available_tracks,
                    'total_duration': total_queue_duration
                },
                'financial': {
                    'total_revenue': total_revenue,
                    'monthly_target': 10000  # Example target
                }
            },
            'system_health': system_health,
            'recent_activity': recent_activity_data,
            'performance': {
                'avg_generation_time': avg_generation_time,
                'success_rate': success_rate
            }
        })

    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@bp.route('/api/genres', methods=['GET'])
def get_genres():
    """Get available music genres and subgenres."""
    try:
        genres_path = os.path.join(os.getcwd(), 'genres.json')
        with open(genres_path, 'r', encoding='utf-8') as f:
            genres_data = json.load(f)
        return jsonify(genres_data)
    except FileNotFoundError:
        return jsonify({'error': 'Genres file not found'}), 404
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@bp.route('/api/config/load', methods=['GET'])
def load_api_config():
    """Load current API configuration from environment variables."""
    try:
        import os
        from dotenv import load_dotenv

        # Reload environment variables
        load_dotenv()

        # Define the configuration keys we manage
        config_keys = [
            'SUNO_API_KEY', 'SUNO_MODEL', 'SUNO_INSTRUMENTAL',
            'GEMINI_API_KEY', 'GEMINI_MODEL', 'GEMINI_ENHANCED',
            'IDEOGRAM_API_KEY', 'IDEOGRAM_MODEL', 'IDEOGRAM_ASPECT_RATIO',
            'IDEOGRAM_STYLE', 'ELEVENLABS_API_KEY', 'ELEVENLABS_MODEL',
            'TEMP_DIR', 'MAX_RETRIES', 'DEBUG_MODE'
        ]

        config = {}
        for key in config_keys:
            value = os.getenv(key, '')
            # Mask API keys for security
            if 'API_KEY' in key and value:
                if len(value) > 10:
                    config[key.lower()] = f"{value[:6]}...{value[-4:]}"
                else:
                    config[key.lower()] = "****"
            else:
                config[key.lower()] = value

        return jsonify({
            'success': True,
            'config': config
        })

    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@bp.route('/api/config/test', methods=['POST'])
def test_api_config():
    """Test API connections for a specific service."""
    try:
        from core.services.suno_client import SunoClient
        from core.services.voice_client import VoiceClient
        import google.generativeai as genai
        import requests

        data = request.get_json()
        if not data:
            return jsonify({'success': False, 'error': 'No data provided'}), 400

        service = data.get('service', '').lower()
        api_key = data.get('api_key', '')

        if not service or not api_key:
            return jsonify({'success': False, 'error': 'Service and API key are required'}), 400

        result = {'success': False, 'message': 'Unknown service'}

        if service == 'suno':
            try:
                client = SunoClient()
                # Test with a simple prompt
                test_result = client.generate_music("test prompt", model="chirp-v3-5")
                if test_result.get('success'):
                    result = {'success': True, 'message': 'Suno API connection successful'}
                else:
                    result = {'success': False, 'message': test_result.get('error', 'Connection failed')}
            except Exception as e:
                result = {'success': False, 'message': f'Suno API error: {str(e)}'}

        elif service == 'gemini':
            try:
                genai.configure(api_key=api_key)
                model = genai.GenerativeModel('gemini-1.5-pro')
                response = model.generate_content("Hello")
                if response.text:
                    result = {'success': True, 'message': 'Gemini API connection successful'}
                else:
                    result = {'success': False, 'message': 'Gemini API returned empty response'}
            except Exception as e:
                result = {'success': False, 'message': f'Gemini API error: {str(e)}'}

        elif service == 'ideogram':
            try:
                # Simple test request to Ideogram API
                headers = {'Authorization': f'Bearer {api_key}'}
                response = requests.get('https://api.ideogram.ai/health', headers=headers, timeout=10)
                if response.status_code == 200:
                    result = {'success': True, 'message': 'Ideogram API connection successful'}
                else:
                    result = {'success': False, 'message': f'Ideogram API error: {response.status_code}'}
            except Exception as e:
                result = {'success': False, 'message': f'Ideogram API error: {str(e)}'}

        elif service == 'elevenlabs':
            try:
                client = VoiceClient()
                voices = client.get_available_voices()
                if voices.get('success'):
                    result = {'success': True, 'message': 'ElevenLabs API connection successful'}
                else:
                    result = {'success': False, 'message': voices.get('error', 'Connection failed')}
            except Exception as e:
                result = {'success': False, 'message': f'ElevenLabs API error: {str(e)}'}

        return jsonify(result)

    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@bp.route('/api/config/save', methods=['POST'])
def save_api_config():
    """Save API configuration to environment file."""
    try:
        import os
        from dotenv import load_dotenv, set_key

        data = request.get_json()
        if not data:
            return jsonify({'success': False, 'error': 'No data provided'}), 400

        # Define mapping from form fields to environment variables
        field_mapping = {
            'suno_api_key': 'SUNO_API_KEY',
            'suno_model': 'SUNO_MODEL',
            'suno_instrumental': 'SUNO_INSTRUMENTAL',
            'gemini_api_key': 'GEMINI_API_KEY',
            'gemini_model': 'GEMINI_MODEL',
            'gemini_enhanced': 'GEMINI_ENHANCED',
            'ideogram_api_key': 'IDEOGRAM_API_KEY',
            'ideogram_model': 'IDEOGRAM_MODEL',
            'ideogram_aspect_ratio': 'IDEOGRAM_ASPECT_RATIO',
            'ideogram_style': 'IDEOGRAM_STYLE',
            'elevenlabs_api_key': 'ELEVENLABS_API_KEY',
            'elevenlabs_model': 'ELEVENLABS_MODEL',
            'temp_dir': 'TEMP_DIR',
            'max_retries': 'MAX_RETRIES',
            'debug_mode': 'DEBUG_MODE'
        }

        # Get the path to .env file
        env_path = os.path.join(os.getcwd(), '.env')

        # Update each environment variable
        updated_count = 0
        for field_name, env_var in field_mapping.items():
            if field_name in data:
                value = str(data[field_name])
                if value:  # Only set non-empty values
                    set_key(env_path, env_var, value)
                    updated_count += 1

        # Reload environment variables
        load_dotenv()

        return jsonify({
            'success': True,
            'message': f'Configuration saved successfully. Updated {updated_count} settings.',
            'updated_count': updated_count
        })

    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@bp.route('/api/active-channels', methods=['GET'])
def get_active_channels():
    """Get all active YouTube channels for dropdown selection."""
    try:
        from models import YouTubeChannel
        channels = YouTubeChannel.query.filter_by(status='active').all()
        channels_data = [{'id': c.id, 'name': c.name} for c in channels]
        return jsonify({'success': True, 'channels': channels_data})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@bp.route('/api/trends/live', methods=['GET'])
def get_live_trends():
    """
    Get live trending topics from simulated data source.

    This endpoint simulates a real-time trends API by returning
    a randomly selected trend from the simulated data file.
    """
    try:
        import random
        trends_file_path = os.path.join(os.getcwd(), 'simulated_data', 'trends.json')

        # Read simulated trends data
        with open(trends_file_path, 'r', encoding='utf-8') as f:
            trends_data = json.load(f)

        if not trends_data:
            return jsonify({
                'success': False,
                'error': 'No trend data available'
            }), 404

        # Randomly select one trend to simulate "live" detection
        selected_trend = random.choice(trends_data)

        # Add some randomization to make it feel more dynamic
        # Slightly vary the viral score and engagement volume
        viral_score_variation = random.uniform(-0.05, 0.05)
        selected_trend['viral_score'] = max(0.0, min(1.0,
            selected_trend['viral_score'] + viral_score_variation))

        engagement_variation = random.randint(-50000, 50000)
        selected_trend['engagement_volume'] = max(0,
            selected_trend['engagement_volume'] + engagement_variation)

        # Add timestamp for when this trend was "detected"
        from datetime import datetime
        selected_trend['detected_at'] = datetime.utcnow().isoformat()

        return jsonify({
            'success': True,
            'trend': selected_trend,
            'total_available_trends': len(trends_data),
            'detection_method': 'simulated'
        })

    except FileNotFoundError:
        return jsonify({
            'success': False,
            'error': 'Trends data file not found'
        }), 404
    except json.JSONDecodeError:
        return jsonify({
            'success': False,
            'error': 'Invalid trends data format'
        }), 500
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@bp.route('/api/voices', methods=['GET'])
def get_available_voices():
    """Get list of available voices from the voice service."""
    try:
        from core.services.voice_client import VoiceClient

        voice_client = VoiceClient()
        result = voice_client.get_available_voices()

        return jsonify(result)

    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@bp.route('/api/voices/characters', methods=['GET'])
def get_voice_characters():
    """Get all saved voice characters."""
    try:
        from models import VoiceCharacter

        characters = VoiceCharacter.query.filter_by(is_active=True).all()
        characters_data = [character.to_dict() for character in characters]

        return jsonify({
            'success': True,
            'characters': characters_data,
            'count': len(characters_data)
        })

    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@bp.route('/api/voices/characters', methods=['POST'])
def create_voice_character():
    """Create a new voice character."""
    try:
        from models import VoiceCharacter
        from core.services.voice_client import VoiceClient

        data = request.get_json()
        if not data:
            return jsonify({'success': False, 'error': 'No data provided'}), 400

        character_name = data.get('name', '').strip()
        voice_id = data.get('voice_id', '').strip()
        description = data.get('description', '').strip()

        if not character_name or not voice_id:
            return jsonify({'success': False, 'error': 'Name and voice_id are required'}), 400

        # Check if character name already exists
        existing = VoiceCharacter.query.filter_by(name=character_name).first()
        if existing:
            return jsonify({'success': False, 'error': 'Character name already exists'}), 400

        # Get voice details from the service
        voice_client = VoiceClient()
        voice_details = voice_client.get_voice_details(voice_id)

        if not voice_details.get('success'):
            return jsonify({'success': False, 'error': 'Invalid voice ID'}), 400

        voice_data = voice_details.get('data', {})

        # Create new character
        character = VoiceCharacter(
            name=character_name,
            display_name=character_name,
            provider=voice_data.get('provider', 'unknown'),
            voice_id=voice_id,
            provider_model=voice_data.get('model', ''),
            gender=voice_data.get('labels', {}).get('gender'),
            age_group=voice_data.get('labels', {}).get('age'),
            accent=voice_data.get('labels', {}).get('accent'),
            language=voice_data.get('labels', {}).get('language', 'en'),
            description=description
        )

        db.session.add(character)
        db.session.commit()

        return jsonify({
            'success': True,
            'character': character.to_dict(),
            'message': 'Voice character created successfully'
        })

    except Exception as e:
        db.session.rollback()
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@bp.route('/api/voices/synthesize', methods=['POST'])
def synthesize_voice():
    """Synthesize speech from text using a voice character."""
    try:
        from models import VoiceCharacter
        from core.services.voice_client import VoiceClient

        data = request.get_json()
        if not data:
            return jsonify({'success': False, 'error': 'No data provided'}), 400

        character_id = data.get('character_id')
        text = data.get('text', '').strip()

        if not character_id or not text:
            return jsonify({'success': False, 'error': 'Character ID and text are required'}), 400

        if len(text) > 5000:  # Reasonable limit
            return jsonify({'success': False, 'error': 'Text too long (max 5000 characters)'}), 400

        # Get the voice character
        character = VoiceCharacter.query.get(character_id)
        if not character:
            return jsonify({'success': False, 'error': 'Voice character not found'}), 404

        if not character.is_active:
            return jsonify({'success': False, 'error': 'Voice character is not active'}), 400

        # Synthesize the voice
        voice_client = VoiceClient()
        result = voice_client.synthesize_voice(
            voice_id=character.voice_id,
            text=text,
            stability=character.stability,
            similarity_boost=character.similarity_boost,
            style_exaggeration=character.style_exaggeration,
            speaker_boost=character.speaker_boost
        )

        if result.get('success'):
            # Update usage statistics
            character.increment_usage()
            db.session.commit()

            return jsonify({
                'success': True,
                'audio_url': result['data']['file_url'],
                'file_path': result['data']['file_path'],
                'character_name': character.name,
                'text_length': len(text),
                'provider': result['data']['provider']
            })
        else:
            return jsonify({
                'success': False,
                'error': result.get('error', 'Synthesis failed')
            }), 500

    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@bp.route('/api/generate-video', methods=['POST'])
def generate_video():
    """
    Enhanced endpoint to initiate video generation process with mode support.

    Expects JSON with mode data and channel selection.
    Returns: {"success": True, "video_id": 123}
    """
    try:
        data = request.get_json()
        if not data:
            return jsonify({'success': False, 'error': 'No data provided'}), 400

        mode = data.get('mode', 'simple')
        channel_id = data.get('channel_id')

        if not channel_id:
            return jsonify({'success': False, 'error': 'Channel ID is required'}), 400

        # Build prompt based on mode
        if mode == 'simple':
            prompt = data.get('prompt', '').strip()
            if not prompt:
                return jsonify({'success': False, 'error': 'Prompt is required for simple mode'}), 400

        elif mode == 'custom':
            base_prompt = data.get('prompt', '').strip()
            genre = data.get('genre', '')
            subgenre = data.get('subgenre', '')
            mood = data.get('mood', '')

            if not base_prompt:
                return jsonify({'success': False, 'error': 'Prompt is required for custom mode'}), 400

            # Build enhanced prompt
            prompt_parts = [base_prompt]
            if genre:
                prompt_parts.append(f"in {genre} style")
            if subgenre:
                prompt_parts.append(f"with {subgenre} elements")
            if mood:
                if mood:
                    prompt_parts.append(f"{mood} mood")

            prompt = ', '.join(prompt_parts)

        else:  # specialized mode (placeholder)
            return jsonify({'success': False, 'error': 'Specialized mode not yet implemented'}), 400

        # Store generation parameters in JSON for the task
        generation_params = {
            'mode': mode,
            'original_prompt': data.get('prompt', ''),
            'genre': data.get('genre', ''),
            'subgenre': data.get('subgenre', ''),
            'mood': data.get('mood', ''),
            'instrumental': data.get('instrumental', False),
            'model': data.get('model', 'chirp-v3-5')
        }

        # Create new video record
        new_video = GeneratedVideo(
            prompt=prompt,
            channel_id=channel_id,
            status='pending',
            partial_results_json=json.dumps(generation_params)
        )

        db.session.add(new_video)
        db.session.commit()

        video_id = new_video.id

        # Create task chain
        task_chain = chain(
            generate_assets_task.s(video_id),
            create_video_file_task.s(video_id)
        )
        task_chain.apply_async()

        return jsonify({
            'success': True,
            'video_id': video_id
        })

    except Exception as e:
        db.session.rollback()
        return jsonify({'success': False, 'error': str(e)}), 500

@bp.route('/video-status/<int:video_id>', methods=['GET'])
def get_video_status(video_id):
    """
    Endpoint to check video generation status.

    Returns complete video information for polling.
    """
    try:
        video = db.session.get(GeneratedVideo, video_id)
        if not video:
            return jsonify({'error': 'Video not found'}), 404

        return jsonify({
            'id': video.id,
            'prompt': video.prompt,
            'status': video.status,
            'audio_url': video.audio_url,
            'image_url': video.image_url,
            'video_path': video.video_path,
            'partial_results_json': video.partial_results_json,
            'youtube_video_id': video.youtube_video_id,
            'created_at': video.created_at.isoformat() if video.created_at else None
        })

    except Exception as e:
        return jsonify({'error': str(e)}), 500

@bp.route('/videos/<int:video_id>/upload', methods=['POST'])
def upload_video(video_id):
    """
    Endpoint to initiate video upload to YouTube.

    Expects video status to be 'video_ready'
    Returns: {"message": "Upload started", "video_id": 123}
    """
    try:
        video = db.session.get(GeneratedVideo, video_id)
        if not video:
            return jsonify({'error': 'Video not found'}), 404

        if video.status != 'video_ready':
            return jsonify({'error': f'Video status is {video.status}, must be video_ready'}), 400

        # Start upload task
        upload_to_youtube_task.delay(video_id)

        return jsonify({
            'message': 'Upload started',
            'video_id': video_id
        })

    except Exception as e:
        return jsonify({'error': str(e)}), 500

# ===== VIDEO CREATION PIPELINE ENDPOINTS =====

@bp.route('/api/videos/create-draft', methods=['POST'])
def create_video_draft():
    """
    Create a new GeneratedVideo record in draft status.

    Expects: {'music_queue_track_id': <id>}
    Returns: {'success': True, 'video_id': <new_video_id>}
    """
    try:
        data = request.get_json()
        if not data:
            logger.warning("Video draft creation failed: No data provided")
            return jsonify({'success': False, 'error': 'No data provided'}), 400

        music_queue_track_id = data.get('music_queue_track_id')
        if not music_queue_track_id:
            logger.warning("Video draft creation failed: music_queue_track_id is required")
            return jsonify({'success': False, 'error': 'music_queue_track_id is required'}), 400

        # Import here to avoid circular imports
        from models import MusicQueueTrack

        # Fetch the music queue track
        track = MusicQueueTrack.query.get(music_queue_track_id)
        if not track:
            logger.warning(f"Video draft creation failed: Music queue track {music_queue_track_id} not found")
            return jsonify({'success': False, 'error': 'Music queue track not found'}), 404

        # Create new GeneratedVideo in draft status
        new_video = GeneratedVideo(
            prompt='',  # Will be set during image generation
            channel_id=None,  # Will be set later if needed
            status='draft',
            partial_results_json=json.dumps({
                'music_queue_track_id': music_queue_track_id,
                'track_title': track.title,
                'track_genre': track.genre,
                'track_mood': track.mood,
                'track_audio_url': track.audio_url
            })
        )

        db.session.add(new_video)
        db.session.commit()

        logger.info(f"Video draft created successfully: video_id={new_video.id}, track_id={music_queue_track_id}")

        return jsonify({
            'success': True,
            'video_id': new_video.id,
            'message': 'Video draft created successfully'
        })

    except Exception as e:
        db.session.rollback()
        logger.error(f"Video draft creation failed: {str(e)}", exc_info=True)
        return jsonify({'success': False, 'error': str(e)}), 500

@bp.route('/api/videos/<int:video_id>/generate-image', methods=['POST'])
def generate_video_image(video_id):
    """
    Trigger image generation for a video.

    Expects: {'prompt': '<image_prompt>', 'style': '<art_style>'}
    Returns: {'success': True, 'message': 'Image generation started'}
    """
    try:
        # Fetch the video record
        video = db.session.get(GeneratedVideo, video_id)
        if not video:
            return jsonify({'success': False, 'error': 'Video not found'}), 404

        if video.status != 'draft':
            return jsonify({'success': False, 'error': f'Video status is {video.status}, must be draft'}), 400

        # Get request data
        data = request.get_json()
        if not data:
            return jsonify({'success': False, 'error': 'No data provided'}), 400

        prompt = data.get('prompt', '').strip()
        style = data.get('style', 'realistic')

        if not prompt:
            return jsonify({'success': False, 'error': 'Image prompt is required'}), 400

        # Update video status and prompt
        video.status = 'generating_image'
        video.prompt = prompt
        db.session.commit()

        # Import and trigger the image generation task
        from tasks.generation import generate_image_for_video_task
        generate_image_for_video_task.delay(video_id, prompt, style)

        return jsonify({
            'success': True,
            'message': 'Image generation started'
        })

    except Exception as e:
        db.session.rollback()
        return jsonify({'success': False, 'error': str(e)}), 500

@bp.route('/api/videos/<int:video_id>/create-video-file', methods=['POST'])
def create_video_file(video_id):
    """
    Trigger video file creation.

    Expects video status to be 'image_ready'
    Returns: {'success': True, 'message': 'Video file creation started'}
    """
    try:
        # Fetch the video record
        video = db.session.get(GeneratedVideo, video_id)
        if not video:
            return jsonify({'success': False, 'error': 'Video not found'}), 404

        if video.status != 'image_ready':
            return jsonify({'success': False, 'error': f'Video status is {video.status}, must be image_ready'}), 400

        # Update video status
        video.status = 'creating_video'
        db.session.commit()

        # Trigger the existing video creation task
        create_video_file_task.delay(video_id)

        return jsonify({
            'success': True,
            'message': 'Video file creation started'
        })

    except Exception as e:
        db.session.rollback()
        return jsonify({'success': False, 'error': str(e)}), 500

@bp.route('/api/video-status/<int:video_id>', methods=['GET'])
def get_video_status_api(video_id):
    """
    Get complete video status information for polling.

    Returns: Complete GeneratedVideo object as JSON
    """
    try:
        video = db.session.get(GeneratedVideo, video_id)
        if not video:
            return jsonify({'success': False, 'error': 'Video not found'}), 404

        # Parse partial results if available
        partial_results = {}
        if video.partial_results_json:
            try:
                partial_results = json.loads(video.partial_results_json)
            except json.JSONDecodeError:
                partial_results = {}

        return jsonify({
            'success': True,
            'video': {
                'id': video.id,
                'prompt': video.prompt,
                'status': video.status,
                'audio_url': video.audio_url,
                'image_url': video.image_url,
                'video_path': video.video_path,
                'partial_results': partial_results,
                'youtube_video_id': video.youtube_video_id,
                'channel_id': video.channel_id,
                'created_at': video.created_at.isoformat() if video.created_at else None,
                'updated_at': video.updated_at.isoformat() if video.updated_at else None
            }
        })

    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@bp.route('/api/video/generate-image', methods=['POST'])
def generate_image():
    """
    Generate album art image for video creation.

    Expects: {'prompt': '<image_prompt>', 'aspect_ratio': '16:9', 'style': '<style>'}
    Returns: {'success': True, 'image_url': '<url>', 'image_id': '<id>', 'model_used': '<model>'}
    """
    try:
        from core.services.ideogram_client import IdeogramClient

        data = request.get_json()
        if not data:
            return jsonify({'success': False, 'error': 'No data provided'}), 400

        prompt = data.get('prompt', '').strip()
        aspect_ratio = data.get('aspect_ratio', '16:9')
        style = data.get('style', 'GENERAL')

        if not prompt:
            return jsonify({'success': False, 'error': 'Image prompt is required'}), 400

        # Initialize Ideogram client
        ideogram_client = IdeogramClient()

        # Generate image
        result = ideogram_client.generate_image(
            prompt=prompt,
            aspect_ratio=aspect_ratio,
            style=style
        )

        if result.get('success'):
            return jsonify({
                'success': True,
                'image_url': result['data']['image_url'],
                'image_id': result['data']['image_id'],
                'model_used': result['data']['model_used']
            })
        else:
            return jsonify({
                'success': False,
                'error': result.get('error', 'Image generation failed')
            }), 500

    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@bp.route('/api/video/generate-metadata', methods=['POST'])
def generate_metadata():
    """
    Generate video metadata using AI.

    Expects: {'track_title': '<title>', 'genre': '<genre>', 'mood': '<mood>',
              'is_instrumental': <bool>, 'target_audience': '<audience>',
              'length_style': '<style>', 'prompt_used': '<prompt>'}
    Returns: {'success': True, 'metadata': {'title': '<title>', 'description': '<desc>', 'tags': [...]}}
    """
    try:
        import google.generativeai as genai
        import os

        data = request.get_json()
        if not data:
            return jsonify({'success': False, 'error': 'No data provided'}), 400

        track_title = data.get('track_title', '')
        genre = data.get('genre', '')
        mood = data.get('mood', '')
        is_instrumental = data.get('is_instrumental', False)
        target_audience = data.get('target_audience', 'general')
        length_style = data.get('length_style', 'medium')
        prompt_used = data.get('prompt_used', '')

        # Configure Gemini AI
        gemini_key = os.getenv('GEMINI_API_KEY')
        if not gemini_key:
            return jsonify({'success': False, 'error': 'Gemini API key not configured'}), 500

        genai.configure(api_key=gemini_key)
        model = genai.GenerativeModel('gemini-2.5-flash')

        # Create metadata generation prompt
        metadata_prompt = f"""
        Generate optimized YouTube video metadata for a music track with the following details:

        Track Title: {track_title}
        Genre: {genre}
        Mood: {mood}
        Type: {'Instrumental' if is_instrumental else 'Vocal'}
        Target Audience: {target_audience}
        Video Length Style: {length_style}
        Original Prompt: {prompt_used}

        Please provide:
        1. An engaging YouTube video title (max 100 characters)
        2. A compelling video description (max 5000 characters) that includes:
           - Track information
           - Genre and mood
           - Call to action (like, subscribe, comment)
           - Relevant hashtags
        3. A list of relevant tags (10-15 tags) for YouTube SEO

        Format your response as JSON with keys: "title", "description", "tags" (array)
        """

        response = model.generate_content(metadata_prompt)
        response_text = response.text.strip()

        # Clean up response (remove markdown code blocks if present)
        if response_text.startswith('```json'):
            response_text = response_text.replace('```json', '').replace('```', '').strip()
        elif response_text.startswith('```'):
            response_text = response_text.replace('```', '').strip()

        try:
            metadata = json.loads(response_text)
            return jsonify({
                'success': True,
                'metadata': {
                    'title': metadata.get('title', track_title),
                    'description': metadata.get('description', ''),
                    'tags': metadata.get('tags', [])
                }
            })
        except json.JSONDecodeError:
            # Fallback metadata if JSON parsing fails
            return jsonify({
                'success': True,
                'metadata': {
                    'title': f"{track_title} - {genre} Music",
                    'description': f"🎵 {track_title}\n\nGenre: {genre}\nMood: {mood}\n\nIf you enjoyed this track, please like, subscribe, and hit the bell for more music!\n\n#Music #{genre} #{mood}",
                    'tags': [genre, mood, 'music', 'ai', 'generated', target_audience]
                }
            })

    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@bp.route('/api/video/create', methods=['POST'])
def create_video():
    """
    Create video file from audio and image.

    Expects: {'track_id': <id>, 'audio_url': '<url>', 'image_url': '<url>',
              'title': '<title>', 'style': '<style>', 'quality': '<quality>',
              'description': '<desc>', 'genre': '<genre>', 'is_instrumental': <bool>,
              'metadata': {...}}
    Returns: {'success': True, 'task_id': '<id>'}
    """
    try:
        from tasks.generation import create_video_file_task

        data = request.get_json()
        if not data:
            return jsonify({'success': False, 'error': 'No data provided'}), 400

        track_id = data.get('track_id')
        audio_url = data.get('audio_url')
        image_url = data.get('image_url')
        title = data.get('title', '')
        style = data.get('style', 'album-art')
        quality = data.get('quality', '720p')
        description = data.get('description', '')
        genre = data.get('genre', '')
        is_instrumental = data.get('is_instrumental', False)
        metadata = data.get('metadata', {})

        if not track_id or not audio_url or not image_url:
            return jsonify({'success': False, 'error': 'Track ID, audio URL, and image URL are required'}), 400

        # Create video record
        new_video = GeneratedVideo(
            prompt=title,
            channel_id=None,  # Will be set during upload
            status='creating_video',
            partial_results_json=json.dumps({
                'track_id': track_id,
                'audio_url': audio_url,
                'image_url': image_url,
                'style': style,
                'quality': quality,
                'description': description,
                'genre': genre,
                'is_instrumental': is_instrumental,
                'metadata': metadata
            })
        )

        db.session.add(new_video)
        db.session.commit()

        # Start video creation task
        create_video_file_task.delay(new_video.id)

        return jsonify({
            'success': True,
            'task_id': str(new_video.id)
        })

    except Exception as e:
        db.session.rollback()
        return jsonify({'success': False, 'error': str(e)}), 500

@bp.route('/api/video/upload-youtube', methods=['POST'])
def upload_to_youtube():
    """
    Upload video to YouTube channel.

    Expects: {'video_path': '<path>', 'channel_id': <id>, 'title': '<title>',
              'description': '<desc>', 'tags': [...], 'privacy': '<privacy>',
              'upload_immediately': <bool>, 'scheduled_time': '<datetime>'}
    Returns: {'success': True, 'task_id': '<id>'}
    """
    try:
        from tasks.youtube import upload_to_youtube_task

        data = request.get_json()
        if not data:
            return jsonify({'success': False, 'error': 'No data provided'}), 400

        video_path = data.get('video_path')
        channel_id = data.get('channel_id')
        title = data.get('title', '')
        description = data.get('description', '')
        tags = data.get('tags', [])
        privacy = data.get('privacy', 'public')
        upload_immediately = data.get('upload_immediately', True)
        scheduled_time = data.get('scheduled_time')

        if not video_path or not channel_id:
            return jsonify({'success': False, 'error': 'Video path and channel ID are required'}), 400

        # Find the video record
        video = GeneratedVideo.query.filter_by(video_path=video_path).first()
        if not video:
            return jsonify({'success': False, 'error': 'Video not found'}), 404

        # Update video with channel and metadata
        video.channel_id = channel_id
        video.prompt = title  # Update title
        video.partial_results_json = json.dumps({
            'description': description,
            'tags': tags,
            'privacy': privacy,
            'upload_immediately': upload_immediately,
            'scheduled_time': scheduled_time
        })

        db.session.commit()

        # Start YouTube upload task
        upload_to_youtube_task.delay(video.id)

        return jsonify({
            'success': True,
            'task_id': str(video.id)
        })

    except Exception as e:
        db.session.rollback()
        return jsonify({'success': False, 'error': str(e)}), 500

@bp.route('/api/youtube/channels/list', methods=['GET'])
def list_youtube_channels():
    """
    Get list of available YouTube channels for upload.

    Returns: {'success': True, 'channels': [{'id': <id>, 'channel_name': '<name>', ...}]}
    """
    try:
        from models import YouTubeChannel

        channels = YouTubeChannel.query.filter_by(status='active').all()
        channels_data = []

        for channel in channels:
            channels_data.append({
                'id': channel.id,
                'channel_name': channel.name,
                'description': getattr(channel, 'description', ''),
                'style': getattr(channel, 'selected_genres', 'All'),
                'subscribers': getattr(channel, 'subscriber_count', 0),
                'upload_schedule': getattr(channel, 'upload_schedule', 'Daily'),
                'automation_enabled': getattr(channel, 'automation_enabled', False),
                'oauth_authorized': getattr(channel, 'oauth_token', None) is not None
            })

        return jsonify({
            'success': True,
            'channels': channels_data
        })

    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

# ===== VIDEO GALLERY ENDPOINTS =====

@bp.route('/api/video-gallery', methods=['GET'])
def get_video_gallery():
    """
    Get video gallery with filtering and statistics.

    Returns: {'success': True, 'videos': [...], 'stats': {...}}
    """
    try:
        # Get query parameters for filtering
        status_filter = request.args.get('status', 'all')
        genre_filter = request.args.get('genre', 'all')
        search_query = request.args.get('q', '').strip()
        sort_by = request.args.get('sort_by', 'newest')

        # Base query
        query = GeneratedVideo.query

        # Apply status filter
        if status_filter != 'all':
            if status_filter == 'ready':
                query = query.filter(GeneratedVideo.status == 'video_ready')
            elif status_filter == 'uploaded':
                query = query.filter(GeneratedVideo.youtube_video_id.isnot(None))
            elif status_filter == 'pending':
                query = query.filter(GeneratedVideo.status == 'pending')
            elif status_filter == 'failed':
                query = query.filter(GeneratedVideo.status == 'failed')

        # Apply sorting
        if sort_by == 'newest':
            query = query.order_by(desc(GeneratedVideo.created_at))
        elif sort_by == 'oldest':
            query = query.order_by(asc(GeneratedVideo.created_at))
        elif sort_by == 'title':
            query = query.order_by(asc(GeneratedVideo.prompt))

        # Execute query
        videos = query.all()

        # Format videos for response
        videos_data = []
        for video in videos:
            videos_data.append({
                'id': video.id,
                'prompt': video.prompt,
                'status': video.status,
                'audio_url': video.audio_url,
                'image_url': video.image_url,
                'video_path': video.video_path,
                'youtube_video_id': video.youtube_video_id,
                'created_at': video.created_at.isoformat() if video.created_at else None
            })

        return jsonify({
            'success': True,
            'videos': videos_data,
            'total': len(videos_data)
        })

    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

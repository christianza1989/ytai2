from flask import Blueprint, request, jsonify, current_app
from models import db, MusicQueueTrack
from core.services.suno_client import SunoClient
from tasks.generation import generate_music_task, generate_batch_music_task
import json
import logging
import os

logger = logging.getLogger(__name__)

bp = Blueprint('music_generator', __name__, url_prefix='/api/music')

@bp.route('/generate', methods=['POST'])
def generate_music():
    """Generate music using Suno AI."""
    try:
        data = request.get_json()
        if not data:
            return jsonify({'success': False, 'error': 'No data provided'}), 400

        # Validate required fields
        if not data.get('suno_model'):
            return jsonify({'success': False, 'error': 'Suno model is required'}), 400

        # Check if it's batch mode
        if data.get('batch_mode'):
            return _handle_batch_generation(data)

        # Single track generation
        return _handle_single_generation(data)

    except Exception as e:
        logger.error(f"Error in music generation: {str(e)}")
        return jsonify({'success': False, 'error': str(e)}), 500

def _handle_single_generation(data):
    """Handle single track generation."""
    try:
        # Prepare generation parameters
        generation_params = {
            'suno_model': data.get('suno_model', 'V4_5PLUS'),
            'mode': data.get('mode', 'simple'),
            'title': data.get('title'),
            'style': data.get('style'),
            'prompt': data.get('prompt'),
            'instrumental': data.get('instrumental', False),
            'genre': data.get('genre'),
            'subgenre': data.get('subgenre'),
            'vocal_type': data.get('vocal_type'),
            'vocal_style': data.get('vocal_style'),
            'vocal_age': data.get('vocal_age'),
            'additional_style': data.get('additional_style'),
            'custom_mode': data.get('custom_mode', False),
            'specialized_category': data.get('specialized_category'),
            'specialized_subcategory': data.get('specialized_subcategory')
        }

        # Start Celery task
        task = generate_music_task.delay(generation_params)

        logger.info(f"Started music generation task: {task.id}")

        return jsonify({
            'success': True,
            'task_id': task.id,
            'message': 'Music generation started successfully',
            'estimated_time': '2-4 minutes'
        })

    except Exception as e:
        logger.error(f"Error starting music generation: {str(e)}")
        return jsonify({'success': False, 'error': str(e)}), 500

def _handle_batch_generation(data):
    """Handle batch music generation."""
    try:
        # Prepare batch generation parameters
        batch_params = {
            'suno_model': data.get('suno_model', 'V4_5PLUS'),
            'track_count': min(int(data.get('track_count', 6)), 20),  # Max 20 tracks
            'category': data.get('specialized_category'),
            'subcategory': data.get('specialized_subcategory'),
            'style': data.get('style'),
            'fade_transitions': data.get('fade_transitions', True),
            'create_video': data.get('create_video', False),
            'output_type': data.get('output_type', 'merged')
        }

        # Start batch Celery task
        task = generate_batch_music_task.delay(batch_params)

        logger.info(f"Started batch music generation task: {task.id} with {batch_params['track_count']} tracks")

        return jsonify({
            'success': True,
            'task_id': task.id,
            'message': f'Batch generation started for {batch_params["track_count"]} tracks',
            'estimated_time': f'{batch_params["track_count"] * 2}-{batch_params["track_count"] * 4} minutes',
            'batch_mode': True,
            'track_count': batch_params['track_count']
        })

    except Exception as e:
        logger.error(f"Error starting batch generation: {str(e)}")
        return jsonify({'success': False, 'error': str(e)}), 500

@bp.route('/status/<task_id>', methods=['GET'])
def get_generation_status(task_id):
    """Get the status of a music generation task."""
    try:
        from tasks import celery

        # Get task result
        task_result = celery.AsyncResult(task_id)

        if task_result.state == 'PENDING':
            response = {
                'task_id': task_id,
                'status': 'pending',
                'current_step': 'Initializing...',
                'progress': 0
            }
        elif task_result.state == 'PROGRESS':
            response = {
                'task_id': task_id,
                'status': 'running',
                'current_step': task_result.info.get('current_step', 'Processing...'),
                'progress': task_result.info.get('progress', 0),
                'partial_tracks': task_result.info.get('partial_tracks', [])
            }
        elif task_result.state == 'SUCCESS':
            result_data = task_result.result
            response = {
                'task_id': task_id,
                'status': 'completed',
                'result': result_data,
                'progress': 100
            }
        else:  # FAILURE, RETRY, etc.
            response = {
                'task_id': task_id,
                'status': 'failed',
                'error': str(task_result.info) if task_result.info else 'Unknown error',
                'progress': -1
            }

        return jsonify(response)

    except Exception as e:
        logger.error(f"Error getting task status: {str(e)}")
        return jsonify({
            'task_id': task_id,
            'status': 'error',
            'error': str(e),
            'progress': -1
        }), 500

@bp.route('/merge-batch', methods=['POST'])
def merge_batch_tracks():
    """Merge multiple tracks into a single audio file."""
    try:
        data = request.get_json()
        if not data:
            return jsonify({'success': False, 'error': 'No data provided'}), 400

        tracks = data.get('tracks', [])
        fade_transitions = data.get('fade_transitions', True)

        if not tracks:
            return jsonify({'success': False, 'error': 'No tracks provided'}), 400

        # Start merge task
        from tasks.generation import merge_audio_tracks_task
        task = merge_audio_tracks_task.delay(tracks, fade_transitions)

        return jsonify({
            'success': True,
            'task_id': task.id,
            'message': f'Started merging {len(tracks)} tracks'
        })

    except Exception as e:
        logger.error(f"Error starting batch merge: {str(e)}")
        return jsonify({'success': False, 'error': str(e)}), 500

@bp.route('/models', methods=['GET'])
def get_available_models():
    """Get available Suno AI models."""
    try:
        models = {
            'V4_5PLUS': {
                'name': 'V4.5 PLUS - Premium quality',
                'description': 'Premium quality with enhanced features and longest duration',
                'max_duration': 8,
                'max_prompt_length': 5000,
                'simple_prompt_limit': 400,
                'features': ['Premium Quality', 'Enhanced Features', 'Longest Duration']
            },
            'V4_5': {
                'name': 'V4.5 - Superior genre blending',
                'description': 'Superior genre blending with smarter prompts and faster output',
                'max_duration': 8,
                'max_prompt_length': 5000,
                'simple_prompt_limit': 400,
                'features': ['Superior Genre Blending', 'Smarter Prompts', 'Faster Output']
            },
            'V4': {
                'name': 'V4 - Best audio quality',
                'description': 'Best audio quality with refined song structure',
                'max_duration': 4,
                'max_prompt_length': 3000,
                'simple_prompt_limit': 400,
                'features': ['Best Audio Quality', 'Refined Structure']
            },
            'V3_5': {
                'name': 'V3.5 - Creative diversity',
                'description': 'Solid arrangements with creative diversity',
                'max_duration': 4,
                'max_prompt_length': 3000,
                'simple_prompt_limit': 400,
                'features': ['Creative Diversity', 'Solid Arrangements']
            }
        }

        return jsonify({
            'success': True,
            'models': models
        })

    except Exception as e:
        logger.error(f"Error getting models: {str(e)}")
        return jsonify({'success': False, 'error': str(e)}), 500

@bp.route('/genres', methods=['GET'])
def get_genres():
    """Get available music genres and subgenres."""
    try:
        # Load genres from JSON file
        genres_path = os.path.join(current_app.root_path, '..', 'genres.json')
        with open(genres_path, 'r', encoding='utf-8') as f:
            genres_data = json.load(f)

        return jsonify({
            'success': True,
            'genres': genres_data
        })

    except FileNotFoundError:
        # Fallback to hardcoded genres
        genres_data = {
            'genres': [
                {'value': 'pop', 'name': 'Pop'},
                {'value': 'rock', 'name': 'Rock'},
                {'value': 'electronic', 'name': 'Electronic/EDM'},
                {'value': 'hiphop', 'name': 'Hip-Hop/Rap'},
                {'value': 'jazz', 'name': 'Jazz'},
                {'value': 'classical', 'name': 'Classical'},
                {'value': 'country', 'name': 'Country'},
                {'value': 'folk', 'name': 'Folk/Acoustic'},
                {'value': 'blues', 'name': 'Blues'},
                {'value': 'reggae', 'name': 'Reggae'},
                {'value': 'latin', 'name': 'Latin'},
                {'value': 'world', 'name': 'World Music'},
                {'value': 'ambient', 'name': 'Ambient/Chillout'},
                {'value': 'metal', 'name': 'Metal'},
                {'value': 'punk', 'name': 'Punk'},
                {'value': 'funk', 'name': 'Funk'},
                {'value': 'soul', 'name': 'Soul/R&B'},
                {'value': 'alternative', 'name': 'Alternative'},
                {'value': 'indie', 'name': 'Indie'},
                {'value': 'experimental', 'name': 'Experimental'}
            ]
        }

        return jsonify({
            'success': True,
            'genres': genres_data
        })

    except Exception as e:
        logger.error(f"Error getting genres: {str(e)}")
        return jsonify({'success': False, 'error': str(e)}), 500

@bp.route('/specialized-categories', methods=['GET'])
def get_specialized_categories():
    """Get specialized music categories for different activities."""
    try:
        categories = {
            'study': {
                'title': 'Study & Focus',
                'description': 'Ambient, lo-fi instrumental tracks perfect for concentration',
                'subcategories': ['lofi', 'ambient', 'classical', 'nature'],
                'style': 'lo-fi, ambient, instrumental, study music, concentration, peaceful, soft beats, minimal'
            },
            'sleep': {
                'title': 'Sleep & Rest',
                'description': 'Soothing, calming music for relaxation and peaceful sleep',
                'subcategories': ['ambient', 'nature', 'meditative', 'lullaby'],
                'style': 'ambient, peaceful, calming, sleep music, soft, meditative, slow tempo, relaxing'
            },
            'work': {
                'title': 'Work & Productivity',
                'description': 'Energizing background music that enhances focus and productivity',
                'subcategories': ['upbeat', 'electronic', 'jazzy', 'cinematic'],
                'style': 'upbeat, energetic, motivational, productivity, background music, electronic, rhythmic'
            },
            'meditation': {
                'title': 'Meditation',
                'description': 'Peaceful, zen-like music designed for mindfulness and deep meditation',
                'subcategories': ['tibetan', 'zen', 'chakra', 'mindfulness'],
                'style': 'meditative, zen, peaceful, spiritual, mindfulness, ambient, healing, tranquil'
            },
            'exercise': {
                'title': 'Exercise & Fitness',
                'description': 'High-energy, motivating beats perfect for workouts and physical training',
                'subcategories': ['cardio', 'strength', 'yoga', 'running'],
                'style': 'high energy, motivational, workout music, upbeat, strong beats, energetic, fitness'
            },
            'creative': {
                'title': 'Creative Work',
                'description': 'Inspiring music for artistic and creative tasks',
                'subcategories': ['inspiring', 'jazzy', 'electronic', 'classical'],
                'style': 'creative, inspiring, artistic, flow state, ambient, experimental, innovative, imaginative'
            }
        }

        return jsonify({
            'success': True,
            'categories': categories
        })

    except Exception as e:
        logger.error(f"Error getting specialized categories: {str(e)}")
        return jsonify({'success': False, 'error': str(e)}), 500

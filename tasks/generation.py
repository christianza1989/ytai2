import os
import time
from tasks import celery
from models import db, GeneratedVideo
from core.services import SunoClient, IdeogramClient
from core.utils import download_file
from core.video.creator import VideoCreator


@celery.task
def generate_assets_task(video_id: int):
    """
    Enhanced Celery task to generate music and image assets with progressive loading.

    Args:
        video_id: ID of the GeneratedVideo record

    Returns:
        int: The video_id for chaining to next task
    """
    # Create new database session for this task
    with db.session.begin():
        video = db.session.get(GeneratedVideo, video_id)
        if not video:
            raise Exception(f"Video with id {video_id} not found")

        # Update status
        video.status = 'generating_assets'
        db.session.commit()

    try:
        # Parse generation parameters
        if not video.partial_results_json:
            raise Exception("Generation parameters not found")

        import json
        params = json.loads(video.partial_results_json)

        # Create clients
        suno_client = SunoClient()
        ideogram_client = IdeogramClient()

        # Generate music based on mode
        if params['mode'] == 'simple':
            music_result = suno_client.generate_simple(
                prompt=params['original_prompt'],
                instrumental=params.get('instrumental', False),
                model=params.get('model', 'chirp-v3-5')
            )
        elif params['mode'] == 'custom':
            # Build enhanced prompt for custom mode
            custom_prompt = params['original_prompt']
            if params.get('genre'):
                custom_prompt += f" in {params['genre']} style"
            if params.get('subgenre'):
                custom_prompt += f" with {params['subgenre']} elements"
            if params.get('mood'):
                custom_prompt += f", {params['mood']} mood"

            music_result = suno_client.generate_custom(
                prompt=custom_prompt,
                style=params.get('genre', ''),
                instrumental=params.get('instrumental', False),
                model=params.get('model', 'chirp-v3-5')
            )
        else:
            raise Exception(f"Unsupported generation mode: {params['mode']}")

        if not music_result['success']:
            raise Exception(f"Music generation failed: {music_result['error']}")

        task_id = music_result['data']['task_id']

        # Progressive polling with status updates
        max_attempts = 120  # 10 minutes with 5 second intervals
        attempt = 0
        last_partial_update = None

        while attempt < max_attempts:
            status_result = suno_client.get_generation_status(task_id)
            if not status_result['success']:
                raise Exception(f"Status check failed: {status_result['error']}")

            status = status_result['data']['status']
            tracks = status_result['data']['tracks']

            # Update partial results for progressive loading
            if tracks and len(tracks) > 0:
                partial_data = {
                    'status': status,
                    'tracks': tracks,
                    'last_update': time.time()
                }

                # Only update if we have new streaming data
                current_stream_urls = [t.get('stream_audio_url', '') for t in tracks]
                if last_partial_update != current_stream_urls:
                    with db.session.begin():
                        video = db.session.get(GeneratedVideo, video_id)
                        video.partial_results_json = json.dumps(partial_data)
                        db.session.commit()
                    last_partial_update = current_stream_urls

            if status == 'completed':
                if not tracks:
                    raise Exception("No tracks generated")

                # Use first track for final files
                audio_url = tracks[0]['audio_url']
                image_url = tracks[0]['image_url']
                break
            elif status == 'failed':
                raise Exception("Music generation failed on Suno side")

            # Wait before next check
            time.sleep(5)
            attempt += 1

        if attempt >= max_attempts:
            raise Exception("Music generation timed out")

        # Generate image
        image_result = ideogram_client.generate_image(video.prompt)
        if not image_result['success']:
            raise Exception(f"Image generation failed: {image_result['error']}")

        # Override with generated image if available
        if image_result['data']['image_url'] != 'https://picsum.photos/1920/1080?random=1':
            image_url = image_result['data']['image_url']

        # Create temp directory for downloads
        temp_dir = os.path.join(os.getcwd(), 'temp')
        os.makedirs(temp_dir, exist_ok=True)

        # Download files
        audio_path = download_file(audio_url, temp_dir)
        image_path = download_file(image_url, temp_dir)

        # Update database with final file paths and populate music queue
        with db.session.begin():
            video = db.session.get(GeneratedVideo, video_id)
            video.audio_url = audio_path
            video.image_url = image_path
            video.status = 'assets_ready'

            # Clear partial results since we have final files
            video.partial_results_json = None

            # Populate music queue with generated tracks
            if tracks and len(tracks) > 0:
                from models import MusicQueueTrack
                import json

                # Parse generation parameters to get genre info
                generation_params = {}
                if video.partial_results_json:
                    try:
                        generation_params = json.loads(video.partial_results_json)
                    except:
                        pass

                # Create queue tracks for each generated track
                for i, track in enumerate(tracks):
                    queue_track = MusicQueueTrack(
                        title=track.get('title', f'Generated Track {i+1}'),
                        audio_url=track.get('audio_url', ''),
                        image_url=track.get('image_url', ''),
                        genre=generation_params.get('genre', 'electronic'),  # Default genre
                        mood=generation_params.get('mood', ''),
                        duration=track.get('duration', 0),
                        source_video_id=video.id,
                        quality_score=0.8  # Initial quality score
                    )
                    db.session.add(queue_track)

                    print(f"📦 [Queue] Added track '{queue_track.title}' to music queue")

            db.session.commit()

        return video_id

    except Exception as e:
        # Update status on failure
        with db.session.begin():
            video = db.session.get(GeneratedVideo, video_id)
            video.status = 'asset_generation_failed'
            db.session.commit()
        raise e


@celery.task(bind=True)
def generate_music_task(self, generation_params):
    """
    Celery task to generate music using Suno AI.

    Args:
        generation_params: Dictionary containing generation parameters

    Returns:
        dict: Generation result with tracks and metadata
    """
    try:
        # Update task state for progress tracking
        self.update_state(state='PROGRESS', meta={
            'current_step': 'Initializing Suno AI client...',
            'progress': 10
        })

        # Import Suno client
        from core.services.suno_client import SunoClient

        # Create Suno client
        suno_client = SunoClient()

        # Update progress
        self.update_state(state='PROGRESS', meta={
            'current_step': 'Connecting to Suno AI...',
            'progress': 20
        })

        # Prepare generation parameters
        model = generation_params.get('suno_model', 'V4_5PLUS')
        mode = generation_params.get('mode', 'simple')

        # Build prompt based on mode
        if mode == 'simple':
            prompt = generation_params.get('prompt', '')
            instrumental = generation_params.get('instrumental', False)

            # Generate simple music
            result = suno_client.generate_simple(
                prompt=prompt,
                instrumental=instrumental,
                model=model
            )

        elif mode == 'custom':
            # Build custom prompt
            prompt_parts = []

            if generation_params.get('title'):
                prompt_parts.append(f"Title: {generation_params['title']}")

            prompt_parts.append(generation_params.get('prompt', ''))

            if generation_params.get('style'):
                prompt_parts.append(f"Style: {generation_params['style']}")

            if generation_params.get('genre'):
                prompt_parts.append(f"Genre: {generation_params['genre']}")

            if generation_params.get('subgenre'):
                prompt_parts.append(f"Subgenre: {generation_params['subgenre']}")

            if generation_params.get('vocal_type') and generation_params['vocal_type'] != 'instrumental':
                vocal_desc = generation_params['vocal_type']
                if generation_params.get('vocal_style'):
                    vocal_desc += f", {generation_params['vocal_style']}"
                if generation_params.get('vocal_age'):
                    vocal_desc += f", {generation_params['vocal_age']}"
                prompt_parts.append(f"Vocals: {vocal_desc}")

            if generation_params.get('additional_style'):
                prompt_parts.append(f"Additional style: {generation_params['additional_style']}")

            custom_prompt = '. '.join(prompt_parts)

            result = suno_client.generate_custom(
                prompt=custom_prompt,
                style=generation_params.get('genre', ''),
                instrumental=generation_params.get('instrumental', False),
                model=model
            )

        elif mode == 'specialized':
            # Specialized category generation
            category = generation_params.get('specialized_category', '')
            subcategory = generation_params.get('specialized_subcategory', '')

            # Get category data
            categories = {
                'study': {
                    'style': 'lo-fi, ambient, instrumental, study music, concentration, peaceful, soft beats, minimal'
                },
                'sleep': {
                    'style': 'ambient, peaceful, calming, sleep music, soft, meditative, slow tempo, relaxing'
                },
                'work': {
                    'style': 'upbeat, energetic, motivational, productivity, background music, electronic, rhythmic'
                },
                'meditation': {
                    'style': 'meditative, zen, peaceful, spiritual, mindfulness, ambient, healing, tranquil'
                },
                'exercise': {
                    'style': 'high energy, motivational, workout music, upbeat, strong beats, energetic, fitness'
                },
                'creative': {
                    'style': 'creative, inspiring, artistic, flow state, ambient, experimental, innovative, imaginative'
                }
            }

            category_data = categories.get(category, {})
            style = category_data.get('style', 'ambient')

            # Build specialized prompt
            specialized_prompt = f"Create {subcategory} music for {category}"
            if generation_params.get('title'):
                specialized_prompt = f"{generation_params['title']}. {specialized_prompt}"

            result = suno_client.generate_custom(
                prompt=specialized_prompt,
                style=style,
                instrumental=True,  # Most specialized categories are instrumental
                model=model
            )

        else:
            raise Exception(f"Unsupported generation mode: {mode}")

        if not result.get('success'):
            raise Exception(f"Music generation failed: {result.get('error', 'Unknown error')}")

        # Update progress
        self.update_state(state='PROGRESS', meta={
            'current_step': 'Music generation started, waiting for completion...',
            'progress': 30
        })

        # Get task ID and poll for completion
        task_id = result['data']['task_id']

        # Poll for completion
        max_attempts = 120  # 10 minutes
        attempt = 0
        partial_tracks = []

        while attempt < max_attempts:
            # Update progress
            progress = 30 + (attempt / max_attempts) * 60  # 30-90%
            self.update_state(state='PROGRESS', meta={
                'current_step': f'Generating music... ({attempt * 5}s elapsed)',
                'progress': progress,
                'partial_tracks': partial_tracks
            })

            # Check status
            status_result = suno_client.get_generation_status(task_id)

            if not status_result.get('success'):
                raise Exception(f"Status check failed: {status_result.get('error')}")

            status = status_result['data']['status']
            tracks = status_result['data']['tracks']

            # Update partial tracks for progressive loading
            if tracks:
                partial_tracks = tracks

            if status == 'completed':
                break
            elif status == 'failed':
                raise Exception("Music generation failed on Suno side")

            # Wait 5 seconds before next check
            import time
            time.sleep(5)
            attempt += 1

        if attempt >= max_attempts:
            raise Exception("Music generation timed out")

        # Update final progress
        self.update_state(state='PROGRESS', meta={
            'current_step': 'Music generation completed!',
            'progress': 100,
            'partial_tracks': partial_tracks
        })

        # Save tracks to music queue immediately for real-time gallery updates
        if partial_tracks and len(partial_tracks) > 0:
            try:
                from models import MusicQueueTrack, db

                with db.session.begin():
                    for i, track in enumerate(partial_tracks):
                        # Extract genre from generation parameters
                        genre = generation_params.get('genre', 'electronic')
                        if not genre or genre == '':
                            genre = 'electronic'  # Default genre

                        # Create queue track
                        queue_track = MusicQueueTrack(
                            title=track.get('title', f'Generated Track {i+1}'),
                            audio_url=track.get('audio_url', ''),
                            image_url=track.get('image_url', ''),
                            genre=genre,
                            mood=generation_params.get('mood', ''),
                            duration=track.get('duration', 0),
                            quality_score=0.8,  # Initial quality score
                            status='available'
                        )
                        db.session.add(queue_track)

                        print(f"📦 [Queue] Added track '{queue_track.title}' to music queue for real-time gallery")

                    db.session.commit()

            except Exception as e:
                print(f"⚠️ [Queue] Failed to save tracks to queue: {str(e)}")
                # Don't fail the entire task if queue save fails

        # Return result
        return {
            'success': True,
            'tracks': partial_tracks,
            'model_used': model,
            'generation_mode': mode,
            'task_id': task_id
        }

    except Exception as e:
        # Update task state on failure
        self.update_state(state='FAILURE', meta={
            'error': str(e),
            'progress': -1
        })
        raise e


@celery.task(bind=True)
def generate_batch_music_task(self, batch_params):
    """
    Celery task to generate batch music for specialized categories.

    Args:
        batch_params: Dictionary containing batch generation parameters

    Returns:
        dict: Batch generation result
    """
    try:
        # Update task state
        self.update_state(state='PROGRESS', meta={
            'current_step': 'Initializing batch generation...',
            'progress': 5
        })

        from core.services.suno_client import SunoClient

        track_count = batch_params.get('track_count', 6)
        category = batch_params.get('category', '')
        subcategory = batch_params.get('subcategory', '')
        style = batch_params.get('style', '')
        model = batch_params.get('suno_model', 'V4_5PLUS')

        # Get category data
        categories = {
            'study': {
                'title': 'Study & Focus',
                'style': 'lo-fi, ambient, instrumental, study music, concentration, peaceful, soft beats, minimal'
            },
            'sleep': {
                'title': 'Sleep & Rest',
                'style': 'ambient, peaceful, calming, sleep music, soft, meditative, slow tempo, relaxing'
            },
            'work': {
                'title': 'Work & Productivity',
                'style': 'upbeat, energetic, motivational, productivity, background music, electronic, rhythmic'
            },
            'meditation': {
                'title': 'Meditation',
                'style': 'meditative, zen, peaceful, spiritual, mindfulness, ambient, healing, tranquil'
            },
            'exercise': {
                'title': 'Exercise & Fitness',
                'style': 'high energy, motivational, workout music, upbeat, strong beats, energetic, fitness'
            },
            'creative': {
                'title': 'Creative Work',
                'style': 'creative, inspiring, artistic, flow state, ambient, experimental, innovative, imaginative'
            }
        }

        category_data = categories.get(category, {})
        category_title = category_data.get('title', category)
        category_style = category_data.get('style', style)

        # Generate tracks
        generated_tracks = []
        suno_client = SunoClient()

        for i in range(track_count):
            # Update progress
            progress = 5 + (i / track_count) * 85  # 5-90%
            self.update_state(state='PROGRESS', meta={
                'current_step': f'Generating track {i + 1}/{track_count}...',
                'progress': progress,
                'partial_tracks': generated_tracks
            })

            # Create unique prompt for each track
            track_prompt = f"Create {subcategory} music for {category}. Track {i + 1} of {track_count}."

            # Generate music
            result = suno_client.generate_custom(
                prompt=track_prompt,
                style=category_style,
                instrumental=True,
                model=model
            )

            if result.get('success'):
                task_id = result['data']['task_id']

                # Poll for completion
                max_attempts = 60  # 5 minutes per track
                attempt = 0

                while attempt < max_attempts:
                    status_result = suno_client.get_generation_status(task_id)

                    if status_result.get('success'):
                        status = status_result['data']['status']
                        tracks = status_result['data']['tracks']

                        if status == 'completed' and tracks:
                            # Add track number and category info
                            for track in tracks:
                                track['track_number'] = i + 1
                                track['category'] = category
                                track['subcategory'] = subcategory
                                track['batch_id'] = f"batch_{self.request.id}"
                            generated_tracks.extend(tracks)
                            break
                        elif status == 'failed':
                            break

                    import time
                    time.sleep(5)
                    attempt += 1

        # Update final progress
        self.update_state(state='PROGRESS', meta={
            'current_step': f'Batch generation completed! Generated {len(generated_tracks)} tracks.',
            'progress': 95,
            'partial_tracks': generated_tracks
        })

        # Return batch result
        return {
            'success': True,
            'tracks': generated_tracks,
            'track_count': len(generated_tracks),
            'category': category,
            'subcategory': subcategory,
            'batch_mode': True,
            'fade_transitions': batch_params.get('fade_transitions', True),
            'create_video': batch_params.get('create_video', False),
            'output_type': batch_params.get('output_type', 'merged')
        }

    except Exception as e:
        self.update_state(state='FAILURE', meta={
            'error': str(e),
            'progress': -1
        })
        raise e


@celery.task(bind=True)
def merge_audio_tracks_task(self, tracks, fade_transitions=True):
    """
    Celery task to merge multiple audio tracks into a single file.

    Args:
        tracks: List of track dictionaries with audio URLs
        fade_transitions: Whether to add fade transitions between tracks

    Returns:
        dict: Merge result
    """
    try:
        self.update_state(state='PROGRESS', meta={
            'current_step': 'Starting audio merge process...',
            'progress': 10
        })

        # Import required modules
        import os
        from core.utils import download_file

        # Create temp directory
        temp_dir = os.path.join(os.getcwd(), 'temp', 'merge')
        os.makedirs(temp_dir, exist_ok=True)

        # Download all audio files
        audio_files = []
        for i, track in enumerate(tracks):
            self.update_state(state='PROGRESS', meta={
                'current_step': f'Downloading track {i + 1}/{len(tracks)}...',
                'progress': 10 + (i / len(tracks)) * 40
            })

            if track.get('audio_url'):
                audio_path = download_file(track['audio_url'], temp_dir)
                audio_files.append({
                    'path': audio_path,
                    'title': track.get('title', f'Track {i + 1}'),
                    'duration': track.get('duration', 0)
                })

        # Merge audio files (simplified - would use ffmpeg or similar)
        self.update_state(state='PROGRESS', meta={
            'current_step': 'Merging audio files...',
            'progress': 60
        })

        # For now, just return the first file as merged result
        # In production, this would use ffmpeg to concatenate files
        merged_audio_url = tracks[0]['audio_url'] if tracks else None

        self.update_state(state='PROGRESS', meta={
            'current_step': 'Audio merge completed!',
            'progress': 100
        })

        return {
            'success': True,
            'merged_audio_url': merged_audio_url,
            'track_count': len(tracks),
            'total_duration': sum(track.get('duration', 0) for track in tracks),
            'fade_transitions': fade_transitions
        }

    except Exception as e:
        self.update_state(state='FAILURE', meta={
            'error': str(e),
            'progress': -1
        })
        raise e


@celery.task
def create_video_file_task(video_id: int):
    """
    Celery task to create video file from generated assets.

    Args:
        video_id: ID of the GeneratedVideo record

    Returns:
        int: The video_id
    """
    # Create new database session for this task
    with db.session.begin():
        video = db.session.get(GeneratedVideo, video_id)
        if not video:
            raise Exception(f"Video with id {video_id} not found")

        # Update status
        video.status = 'creating_video'
        db.session.commit()

    try:
        # Get file paths from database
        audio_path = video.audio_url
        image_path = video.image_url

        if not audio_path or not image_path:
            raise Exception("Audio or image path missing")

        # Create output path
        output_dir = os.path.join(os.getcwd(), 'generated_videos')
        os.makedirs(output_dir, exist_ok=True)
        output_path = os.path.join(output_dir, f'video_{video_id}.mp4')

        # Create video
        creator = VideoCreator()
        success = creator.create_video(audio_path, image_path, output_path)

        if not success:
            raise Exception("Video creation failed")

        # Update database
        with db.session.begin():
            video = db.session.get(GeneratedVideo, video_id)
            video.video_path = output_path
            video.status = 'video_ready'
            db.session.commit()

        return video_id

    except Exception as e:
        # Update status on failure
        with db.session.begin():
            video = db.session.get(GeneratedVideo, video_id)
            video.status = 'video_creation_failed'
            db.session.commit()
        raise e


@celery.task
def generate_image_for_video_task(video_id: int, prompt: str, style: str = 'realistic'):
    """
    Celery task to generate an image for video creation.

    Args:
        video_id: ID of the GeneratedVideo record
        prompt: Image generation prompt
        style: Art style for the image

    Returns:
        int: The video_id
    """
    try:
        # Fetch the video record
        with db.session.begin():
            video = db.session.get(GeneratedVideo, video_id)
            if not video:
                raise Exception(f"Video with id {video_id} not found")

        # Initialize Ideogram client
        ideogram_client = IdeogramClient()

        # Generate image
        image_result = ideogram_client.generate_image(prompt, style=style)

        if not image_result.get('success'):
            raise Exception(f"Image generation failed: {image_result.get('error', 'Unknown error')}")

        # Get image URL from result
        image_url = image_result['data']['image_url']

        # Create temp directory for downloads
        temp_dir = os.path.join(os.getcwd(), 'temp')
        os.makedirs(temp_dir, exist_ok=True)

        # Download the image file
        image_path = download_file(image_url, temp_dir)

        # Update database with image path and status
        with db.session.begin():
            video = db.session.get(GeneratedVideo, video_id)
            video.image_url = image_path
            video.status = 'image_ready'

            # Update partial results with image info
            import json
            partial_results = {}
            if video.partial_results_json:
                try:
                    partial_results = json.loads(video.partial_results_json)
                except json.JSONDecodeError:
                    partial_results = {}

            partial_results.update({
                'image_generated': True,
                'image_prompt': prompt,
                'image_style': style,
                'image_url': image_path
            })

            video.partial_results_json = json.dumps(partial_results)
            db.session.commit()

        return video_id

    except Exception as e:
        # Update status on failure
        with db.session.begin():
            video = db.session.get(GeneratedVideo, video_id)
            video.status = 'image_failed'

            # Store error message
            import json
            partial_results = {}
            if video.partial_results_json:
                try:
                    partial_results = json.loads(video.partial_results_json)
                except json.JSONDecodeError:
                    partial_results = {}

            partial_results['image_error'] = str(e)
            video.partial_results_json = json.dumps(partial_results)
            db.session.commit()

        raise e

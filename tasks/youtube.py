import os
from tasks import celery
from models import db, GeneratedVideo, YouTubeChannel
from core.services import YouTubeClient
from core.utils import decrypt_credentials


@celery.task
def upload_to_youtube_task(video_id: int):
    """
    Celery task to upload generated video to YouTube.

    Args:
        video_id: ID of the GeneratedVideo record
    """
    # Create new database session for this task
    with db.session.begin():
        video = db.session.get(GeneratedVideo, video_id)
        if not video:
            raise Exception(f"Video with id {video_id} not found")

        channel = db.session.get(YouTubeChannel, video.channel_id)
        if not channel:
            raise Exception(f"Channel with id {video.channel_id} not found")

        # Update status
        video.status = 'uploading'
        db.session.commit()

    try:
        # Decrypt credentials
        if not channel.oauth_credentials:
            raise Exception("Channel has no OAuth credentials")

        credentials = decrypt_credentials(channel.oauth_credentials)

        # Check if video file exists
        if not video.video_path or not os.path.exists(video.video_path):
            raise Exception(f"Video file not found: {video.video_path}")

        # Prepare upload metadata
        title = f"AI Generated Music - {video.prompt[:50]}..."
        description = f"AI-generated music video based on: {video.prompt}\n\nCreated with AI Music Empire"

        # Upload video
        youtube_client = YouTubeClient()
        youtube_video_id = youtube_client.upload_video(
            credentials=credentials,
            video_path=video.video_path,
            title=title,
            description=description
        )

        # Update database with YouTube video ID
        with db.session.begin():
            video = db.session.get(GeneratedVideo, video_id)
            video.youtube_video_id = youtube_video_id
            video.status = 'uploaded'
            db.session.commit()

        # Schedule analytics snapshots for performance tracking
        try:
            from tasks.analytics import schedule_analytics_snapshots_task
            schedule_analytics_snapshots_task.delay(video_id)
            print(f"Scheduled analytics snapshots for video {video_id}")
        except Exception as e:
            print(f"Warning: Failed to schedule analytics for video {video_id}: {str(e)}")

        return youtube_video_id

    except Exception as e:
        # Update status on failure
        with db.session.begin():
            video = db.session.get(GeneratedVideo, video_id)
            video.status = 'upload_failed'
            db.session.commit()
        raise e

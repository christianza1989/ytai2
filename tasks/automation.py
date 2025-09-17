"""
Automation Tasks for AI Music Empire V2

This module contains the core automation logic that runs the autonomous
content generation and publishing system.
"""

from celery import chain
from tasks import celery
from models import db, YouTubeChannel, AutomationRun, GeneratedVideo, MusicQueueTrack
from .generation import generate_assets_task, create_video_file_task
from .youtube import upload_to_youtube_task
from core.utils import find_best_track_for_channel, update_track_quality_after_use
from datetime import datetime, timedelta
import json


@celery.task
def dispatch_automation_tasks():
    """
    The main scheduler task that runs periodically.

    It finds channels that need new content and triggers their generation chains.
    This is the "brain" of the autonomous system.
    """
    print("🤖 [Dispatcher] Running automation check...")

    try:
        # 1. Find channels ready for automation
        # Query for channels where automation_enabled=True and next_run_at <= now()
        channels_to_run = YouTubeChannel.query.filter(
            YouTubeChannel.automation_enabled == True,
            YouTubeChannel.next_run_at <= datetime.utcnow()
        ).all()

        print(f"📊 [Dispatcher] Found {len(channels_to_run)} channels to process.")

        for channel in channels_to_run:
            print(f"🚀 [Dispatcher] Processing channel: {channel.name} (ID: {channel.id})")

            # 2. Create an AutomationRun record in the DB
            new_run = AutomationRun(
                channel_id=channel.id,
                status='running',
                started_at=datetime.utcnow()
            )
            db.session.add(new_run)
            db.session.commit()  # Commit to get the new_run.id

            # 3. Smart Content Selection: Check Music Queue first
            best_track = find_best_track_for_channel(channel)

            if best_track:
                # Use existing track from queue
                print(f"🎵 [Dispatcher] Using queued track '{best_track.title}' for channel '{channel.name}'")

                # Create a new GeneratedVideo record using the queued track
                new_video = GeneratedVideo(
                    channel_id=channel.id,
                    status='assets_ready',  # Skip to ready since we have assets
                    prompt=f'Using queued track: {best_track.title}',
                    audio_url=best_track.audio_url,
                    image_url=best_track.image_url
                )
                db.session.add(new_video)
                db.session.commit()  # Commit to get the new_video.id

                # Mark the track as used
                best_track.mark_as_used(channel.id)
                db.session.commit()

                # Update automation run metrics
                new_run.tracks_used = 1

                # 4. Trigger simplified chain (skip asset generation)
                task_chain = chain(
                    create_video_file_task.s(new_video.id),
                    upload_to_youtube_task.s(new_video.id)
                )
                task_chain.apply_async()

                print(f"✅ [Dispatcher] Dispatched queue-based generation for channel: {channel.name} (Video ID: {new_video.id}, Track: {best_track.title})")

            else:
                # No suitable track found, generate new content
                print(f"🏭 [Dispatcher] No suitable tracks found, generating new content for channel '{channel.name}'")

                # Create a new GeneratedVideo record for this run
                # TODO: In the future, we'll get the prompt/style from the channel's settings
                new_video = GeneratedVideo(
                    channel_id=channel.id,
                    status='pending',
                    prompt=f'Automated content generation for {channel.name}'
                )
                db.session.add(new_video)
                db.session.commit()  # Commit to get the new_video.id

                # Update automation run metrics
                new_run.new_tracks_generated = 2  # Suno typically generates 2 tracks

                # 4. Trigger the full content generation chain
                task_chain = chain(
                    generate_assets_task.s(new_video.id),
                    create_video_file_task.s(new_video.id),
                    upload_to_youtube_task.s(new_video.id)
                )
                task_chain.apply_async()

                print(f"✅ [Dispatcher] Dispatched full generation chain for channel: {channel.name} (Video ID: {new_video.id})")

            # 5. Update the channel's next run time
            # TODO: Implement proper schedule parsing from upload_schedule_json
            # For now, schedule next run in 24 hours
            channel.next_run_at = datetime.utcnow() + timedelta(days=1)
            channel.last_run_at = datetime.utcnow()
            db.session.commit()

            print(f"✅ [Dispatcher] Dispatched generation chain for channel: {channel.name} (Video ID: {new_video.id}, Run ID: {new_run.id})")

        if len(channels_to_run) == 0:
            print("ℹ️ [Dispatcher] No channels ready for automation at this time.")

        print("🎯 [Dispatcher] Automation check completed successfully.")

    except Exception as e:
        print(f"❌ [Dispatcher] Error during automation check: {str(e)}")
        db.session.rollback()
        raise e


@celery.task
def update_channel_schedule(channel_id: int):
    """
    Update the next_run_at for a specific channel based on its schedule.

    Args:
        channel_id: ID of the YouTubeChannel to update
    """
    try:
        channel = db.session.get(YouTubeChannel, channel_id)
        if not channel:
            print(f"⚠️ [Schedule] Channel {channel_id} not found")
            return

        if not channel.upload_schedule_json:
            # Default to daily schedule
            channel.next_run_at = datetime.utcnow() + timedelta(days=1)
        else:
            # TODO: Parse upload_schedule_json and calculate next run time
            # For now, default to daily
            channel.next_run_at = datetime.utcnow() + timedelta(days=1)

        db.session.commit()
        print(f"📅 [Schedule] Updated schedule for channel: {channel.name}")

    except Exception as e:
        print(f"❌ [Schedule] Error updating schedule for channel {channel_id}: {str(e)}")
        db.session.rollback()
        raise e


@celery.task
def cleanup_old_automation_runs():
    """
    Clean up old automation run records to prevent database bloat.

    This task runs periodically to remove automation runs older than 30 days.
    """
    try:
        cutoff_date = datetime.utcnow() - timedelta(days=30)

        old_runs = AutomationRun.query.filter(
            AutomationRun.created_at < cutoff_date
        ).delete()

        db.session.commit()
        print(f"🧹 [Cleanup] Removed {old_runs} old automation run records")

    except Exception as e:
        print(f"❌ [Cleanup] Error during cleanup: {str(e)}")
        db.session.rollback()
        raise e

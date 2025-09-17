"""
Trending Hijacker tasks for AI Music Empire V3

This module contains Celery tasks for detecting trending topics
and automatically generating content to "hijack" those trends.
"""

import requests
import json
import time
from datetime import datetime, timedelta
from .celery import celery
from models import db, TrendingTopic, TrendDetectionLog, GeneratedVideo
from tasks.generation import generate_assets_task, create_video_file_task
from tasks.youtube import upload_to_youtube_task
from celery import chain


@celery.task(bind=True, name='tasks.hijacker.scan_for_trends_task')
def scan_for_trends_task(self):
    """
    Scan for trending topics and initiate hijacking process.

    This task:
    1. Calls the trends API to get current trending topics
    2. Checks if any trends are worth hijacking
    3. Initiates the hijacking process for viable trends
    """
    start_time = time.time()
    topics_found = 0
    topics_created = 0
    topics_skipped = 0

    try:
        # Call the trends API
        trends_api_url = 'http://localhost:5000/api/trends/live'

        # In production, this would be an external API call
        # For now, we'll simulate the call
        response = requests.get(trends_api_url, timeout=10)

        if response.status_code != 200:
            raise Exception(f"Trends API returned status {response.status_code}")

        trends_data = response.json()

        if not trends_data.get('success'):
            raise Exception(f"Trends API error: {trends_data.get('error', 'Unknown error')}")

        trend = trends_data.get('trend')
        if not trend:
            raise Exception("No trend data received from API")

        topics_found = 1

        # Check if this trend was recently processed
        existing_topic = TrendingTopic.query.filter_by(
            topic_name=trend['topic'],
            platform=trend['platform']
        ).first()

        if existing_topic and existing_topic.is_recently_processed(hours=24):
            topics_skipped = 1
            print(f"Skipping recently processed trend: {trend['topic']}")
        else:
            # Create new trending topic
            new_topic = TrendingTopic.create_from_trend_data(trend)
            db.session.add(new_topic)
            db.session.commit()

            topics_created = 1

            # Check if trend is worth hijacking
            hijack_score = new_topic.calculate_hijack_score()

            if hijack_score >= 0.7:  # Hijack threshold
                print(f"Initiating hijack for trend: {new_topic.topic_name} (score: {hijack_score:.2f})")

                # Start the hijacking process
                initiate_hijack_task.delay(new_topic.id)
            else:
                print(f"Trend not worth hijacking: {new_topic.topic_name} (score: {hijack_score:.2f})")

        # Log the detection activity
        detection_log = TrendDetectionLog(
            platform=trend['platform'],
            detection_method='simulated',
            topics_found=topics_found,
            topics_created=topics_created,
            topics_skipped=topics_skipped,
            processing_time=time.time() - start_time
        )

        db.session.add(detection_log)
        db.session.commit()

        return {
            'success': True,
            'topics_found': topics_found,
            'topics_created': topics_created,
            'topics_skipped': topics_skipped
        }

    except Exception as e:
        # Log error
        error_log = TrendDetectionLog(
            platform='unknown',
            detection_method='simulated',
            topics_found=topics_found,
            topics_created=topics_created,
            topics_skipped=topics_skipped,
            processing_time=time.time() - start_time,
            error_message=str(e)
        )

        try:
            db.session.add(error_log)
            db.session.commit()
        except Exception:
            pass  # Ignore logging errors

        print(f"Error in trend scanning: {str(e)}")
        raise self.retry(countdown=60, max_retries=3, exc=e)


@celery.task(bind=True, name='tasks.hijacker.initiate_hijack_task')
def initiate_hijack_task(self, trend_id: int):
    """
    Initiate the hijacking process for a specific trending topic.

    This task:
    1. Updates trend status to 'hijacking'
    2. Generates a music prompt based on the trend
    3. Creates a new video record
    4. Starts the content generation pipeline
    """
    try:
        # Get the trending topic
        trend = TrendingTopic.query.get(trend_id)
        if not trend:
            raise Exception(f"Trending topic {trend_id} not found")

        # Mark as hijacking
        trend.mark_as_hijacking()
        db.session.commit()

        print(f"Starting hijack for trend: {trend.topic_name}")

        # Generate music prompt based on trend
        music_prompt = trend.generate_music_prompt()

        # Get a channel for uploading (use first active channel)
        from models import YouTubeChannel
        channel = YouTubeChannel.query.filter_by(
            automation_enabled=True,
            status='active'
        ).first()

        if not channel:
            raise Exception("No active channel available for hijacking")

        # Create new video record
        hijack_video = GeneratedVideo(
            prompt=music_prompt,
            channel_id=channel.id,
            status='pending',
            partial_results_json=json.dumps({
                'hijacked_trend_id': trend_id,
                'trend_topic': trend.topic_name,
                'trend_platform': trend.platform,
                'hijack_score': trend.calculate_hijack_score(),
                'generated_at': datetime.utcnow().isoformat()
            })
        )

        db.session.add(hijack_video)
        db.session.commit()

        video_id = hijack_video.id

        print(f"Created hijack video {video_id} for trend: {trend.topic_name}")

        # Start the content generation pipeline
        task_chain = chain(
            generate_assets_task.s(video_id),
            create_video_file_task.s(video_id),
            finalize_hijack_task.s(video_id, trend_id)
        )

        task_chain.apply_async()

        return {
            'success': True,
            'video_id': video_id,
            'trend_id': trend_id,
            'channel_id': channel.id
        }

    except Exception as e:
        print(f"Error initiating hijack for trend {trend_id}: {str(e)}")

        # Try to update trend status to failed
        try:
            if trend:
                trend.status = 'failed'
                db.session.commit()
        except Exception:
            pass

        raise self.retry(countdown=30, max_retries=2, exc=e)


@celery.task(bind=True, name='tasks.hijacker.finalize_hijack_task')
def finalize_hijack_task(self, video_id: int, trend_id: int):
    """
    Finalize the hijacking process after content generation is complete.

    This task:
    1. Updates the trend with the hijacked video ID
    2. Marks the trend as successfully hijacked
    3. Initiates YouTube upload
    """
    try:
        # Get the video and trend
        video = GeneratedVideo.query.get(video_id)
        trend = TrendingTopic.query.get(trend_id)

        if not video:
            raise Exception(f"Video {video_id} not found")

        if not trend:
            raise Exception(f"Trend {trend_id} not found")

        # Update trend with hijack video
        trend.mark_as_hijacked(video_id)
        db.session.commit()

        print(f"Finalizing hijack: video {video_id} for trend {trend.topic_name}")

        # Start YouTube upload
        upload_to_youtube_task.delay(video_id)

        return {
            'success': True,
            'video_id': video_id,
            'trend_id': trend_id,
            'youtube_upload_started': True
        }

    except Exception as e:
        print(f"Error finalizing hijack for video {video_id}, trend {trend_id}: {str(e)}")

        # Try to mark trend as failed
        try:
            if trend:
                trend.status = 'failed'
                db.session.commit()
        except Exception:
            pass

        raise self.retry(countdown=30, max_retries=2, exc=e)


@celery.task(bind=True, name='tasks.hijacker.cleanup_expired_trends_task')
def cleanup_expired_trends_task(self):
    """
    Clean up expired trending topics.

    This task marks old trends as expired if they haven't been
    processed recently and are no longer relevant.
    """
    try:
        # Mark trends older than 7 days as expired if not hijacked
        cutoff_date = datetime.utcnow() - timedelta(days=7)

        expired_count = TrendingTopic.query.filter(
            TrendingTopic.detected_at < cutoff_date,
            TrendingTopic.status.in_(['detected', 'analyzing'])
        ).update({'status': 'expired'})

        db.session.commit()

        print(f"Marked {expired_count} old trends as expired")

        return {
            'success': True,
            'expired_count': expired_count
        }

    except Exception as e:
        print(f"Error cleaning up expired trends: {str(e)}")
        raise self.retry(countdown=300, max_retries=3, exc=e)


@celery.task(bind=True, name='tasks.hijacker.analyze_trend_performance_task')
def analyze_trend_performance_task(self, trend_id: int):
    """
    Analyze the performance of a hijacked trend.

    This task:
    1. Gets the hijacked video's performance data
    2. Updates trend analytics
    3. Learns from the results for future hijacking decisions
    """
    try:
        trend = TrendingTopic.query.get(trend_id)
        if not trend:
            raise Exception(f"Trend {trend_id} not found")

        if not trend.hijack_video_id:
            raise Exception(f"Trend {trend_id} has no hijack video")

        # Get performance data (in a real implementation, this would fetch from YouTube API)
        # For now, we'll create a mock performance snapshot
        from models import PerformanceSnapshot

        snapshot = PerformanceSnapshot.create_snapshot(
            video_id=trend.hijack_video_id,
            snapshot_type='24h'
        )

        db.session.add(snapshot)
        db.session.commit()

        # Analyze performance
        performance_score = 0.0
        if snapshot.view_count:
            # Simple performance scoring based on views
            if snapshot.view_count > 10000:
                performance_score = 1.0
            elif snapshot.view_count > 1000:
                performance_score = 0.8
            elif snapshot.view_count > 100:
                performance_score = 0.6
            else:
                performance_score = 0.3

        # Update trend with performance insights
        trend.status = 'analyzed'
        db.session.commit()

        print(f"Analyzed performance for trend {trend.topic_name}: score {performance_score:.2f}")

        return {
            'success': True,
            'trend_id': trend_id,
            'performance_score': performance_score,
            'views': snapshot.view_count,
            'likes': snapshot.like_count
        }

    except Exception as e:
        print(f"Error analyzing trend performance for {trend_id}: {str(e)}")
        raise self.retry(countdown=60, max_retries=2, exc=e)

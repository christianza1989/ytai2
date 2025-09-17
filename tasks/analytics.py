"""
Analytics tasks for AI Music Empire V3

This module contains Celery tasks for collecting performance data
from YouTube and scheduling analytics snapshots for learning.
"""

import time
from datetime import datetime, timedelta
from .celery import celery
from models import db, PerformanceSnapshot, GeneratedVideo
from core.services.youtube_client import YouTubeClient
import os


@celery.task(bind=True, name='tasks.analytics.collect_youtube_stats_task')
def collect_youtube_stats_task(self, video_id: int, snapshot_type: str = '24h'):
    """
    Collect YouTube statistics for a video and create a performance snapshot.

    This task:
    1. Retrieves video statistics from YouTube API
    2. Creates a PerformanceSnapshot record
    3. Stores the data for future analytics

    Args:
        video_id: ID of the GeneratedVideo to analyze
        snapshot_type: Type of snapshot ('24h', '7d', '30d')
    """
    start_time = time.time()

    try:
        # Get the video
        video = GeneratedVideo.query.get(video_id)
        if not video:
            raise Exception(f"Video {video_id} not found")

        if not video.youtube_video_id:
            raise Exception(f"Video {video_id} has no YouTube video ID")

        print(f"Collecting YouTube stats for video {video_id} ({snapshot_type})")

        # Initialize YouTube client
        youtube_client = YouTubeClient()

        # Get video statistics
        stats = youtube_client.get_video_stats(video.youtube_video_id)

        if not stats.get('success'):
            raise Exception(f"Failed to get YouTube stats: {stats.get('error', 'Unknown error')}")

        video_stats = stats.get('stats', {})

        # Create performance snapshot
        snapshot = PerformanceSnapshot(
            video_id=video_id,
            snapshot_type=snapshot_type,
            snapshot_at=datetime.utcnow()
        )

        # Map YouTube stats to our model
        snapshot.view_count = video_stats.get('view_count', 0)
        snapshot.like_count = video_stats.get('like_count', 0)
        snapshot.comment_count = video_stats.get('comment_count', 0)
        snapshot.share_count = video_stats.get('share_count', 0)

        # Additional metrics (may not be available from basic API)
        snapshot.average_view_duration = video_stats.get('average_view_duration_seconds', 0.0)
        snapshot.click_through_rate = video_stats.get('click_through_rate', 0.0)
        snapshot.subscriber_gain = video_stats.get('subscriber_gain', 0)

        # Revenue metrics (if available)
        snapshot.estimated_revenue = video_stats.get('estimated_revenue', 0.0)
        snapshot.monetization_status = video_stats.get('monetization_status', 'eligible')

        # Save to database
        db.session.add(snapshot)
        db.session.commit()

        processing_time = time.time() - start_time

        print(f"Successfully collected stats for video {video_id}: {snapshot.view_count} views, {snapshot.like_count} likes")

        return {
            'success': True,
            'video_id': video_id,
            'snapshot_id': snapshot.id,
            'snapshot_type': snapshot_type,
            'views': snapshot.view_count,
            'likes': snapshot.like_count,
            'processing_time': processing_time
        }

    except Exception as e:
        db.session.rollback()
        processing_time = time.time() - start_time
        print(f"Error collecting YouTube stats for video {video_id}: {str(e)}")

        # Don't retry for certain errors (like video not found)
        if "not found" in str(e).lower():
            raise self.retry(countdown=300, max_retries=1, exc=e)  # Only retry once after 5 minutes
        else:
            raise self.retry(countdown=60, max_retries=3, exc=e)


@celery.task(bind=True, name='tasks.analytics.schedule_analytics_snapshots_task')
def schedule_analytics_snapshots_task(self, video_id: int):
    """
    Schedule future analytics data collection for a video.

    This task schedules collect_youtube_stats_task to run at specific intervals
    after video upload to track performance over time.

    Args:
        video_id: ID of the GeneratedVideo to schedule analytics for
    """
    try:
        # Get the video
        video = GeneratedVideo.query.get(video_id)
        if not video:
            raise Exception(f"Video {video_id} not found")

        print(f"Scheduling analytics snapshots for video {video_id}")

        # Schedule 24-hour snapshot
        collect_youtube_stats_task.apply_async(
            args=[video_id, '24h'],
            countdown=24 * 60 * 60  # 24 hours
        )

        # Schedule 7-day snapshot
        collect_youtube_stats_task.apply_async(
            args=[video_id, '7d'],
            countdown=7 * 24 * 60 * 60  # 7 days
        )

        # Schedule 30-day snapshot
        collect_youtube_stats_task.apply_async(
            args=[video_id, '30d'],
            countdown=30 * 24 * 60 * 60  # 30 days
        )

        print(f"Successfully scheduled analytics snapshots for video {video_id}")

        return {
            'success': True,
            'video_id': video_id,
            'scheduled_snapshots': ['24h', '7d', '30d']
        }

    except Exception as e:
        print(f"Error scheduling analytics for video {video_id}: {str(e)}")
        raise self.retry(countdown=30, max_retries=2, exc=e)


@celery.task(bind=True, name='tasks.analytics.analyze_performance_trends_task')
def analyze_performance_trends_task(self, video_id: int):
    """
    Analyze performance trends for a video across multiple snapshots.

    This task:
    1. Retrieves all performance snapshots for a video
    2. Calculates growth rates and engagement trends
    3. Updates video with performance insights

    Args:
        video_id: ID of the GeneratedVideo to analyze
    """
    try:
        # Get the video
        video = GeneratedVideo.query.get(video_id)
        if not video:
            raise Exception(f"Video {video_id} not found")

        print(f"Analyzing performance trends for video {video_id}")

        # Get all performance snapshots for this video, ordered by date
        snapshots = PerformanceSnapshot.query.filter_by(video_id=video_id)\
            .order_by(PerformanceSnapshot.snapshot_at.asc())\
            .all()

        if len(snapshots) < 2:
            print(f"Not enough snapshots for video {video_id} (only {len(snapshots)})")
            return {
                'success': True,
                'video_id': video_id,
                'message': 'Not enough data for trend analysis'
            }

        # Calculate growth rates
        first_snapshot = snapshots[0]
        last_snapshot = snapshots[-1]

        view_growth_rate = 0.0
        if first_snapshot.view_count and first_snapshot.view_count > 0:
            view_growth_rate = ((last_snapshot.view_count - first_snapshot.view_count) /
                              first_snapshot.view_count) * 100

        engagement_growth_rate = 0.0
        first_engagement = (first_snapshot.like_count + first_snapshot.comment_count +
                          first_snapshot.share_count)
        last_engagement = (last_snapshot.like_count + last_snapshot.comment_count +
                         last_snapshot.share_count)

        if first_engagement > 0:
            engagement_growth_rate = ((last_engagement - first_engagement) /
                                    first_engagement) * 100

        # Calculate average engagement rate
        avg_engagement_rate = 0.0
        if snapshots:
            total_engagement_rate = sum(s.calculate_engagement_rate() for s in snapshots)
            avg_engagement_rate = total_engagement_rate / len(snapshots)

        # Determine performance category
        performance_category = 'unknown'
        if last_snapshot.view_count >= 100000:
            performance_category = 'viral'
        elif last_snapshot.view_count >= 10000:
            performance_category = 'successful'
        elif last_snapshot.view_count >= 1000:
            performance_category = 'moderate'
        else:
            performance_category = 'low'

        # Store analysis results (could be saved to a new table in future)
        analysis_results = {
            'video_id': video_id,
            'total_snapshots': len(snapshots),
            'analysis_period_days': (last_snapshot.snapshot_at - first_snapshot.snapshot_at).days,
            'view_growth_rate_percent': view_growth_rate,
            'engagement_growth_rate_percent': engagement_growth_rate,
            'avg_engagement_rate_percent': avg_engagement_rate,
            'final_view_count': last_snapshot.view_count,
            'final_like_count': last_snapshot.like_count,
            'performance_category': performance_category,
            'analyzed_at': datetime.utcnow().isoformat()
        }

        print(f"Performance analysis for video {video_id}: {performance_category} "
              f"({view_growth_rate:.1f}% view growth, {avg_engagement_rate:.1f}% engagement)")

        return {
            'success': True,
            'video_id': video_id,
            'analysis': analysis_results
        }

    except Exception as e:
        print(f"Error analyzing performance trends for video {video_id}: {str(e)}")
        raise self.retry(countdown=60, max_retries=2, exc=e)


@celery.task(bind=True, name='tasks.analytics.generate_performance_report_task')
def generate_performance_report_task(self, channel_id: int = None, days: int = 30):
    """
    Generate a comprehensive performance report for videos.

    This task creates aggregated performance statistics across multiple videos
    for trend analysis and optimization insights.

    Args:
        channel_id: Optional channel ID to filter videos
        days: Number of days to look back
    """
    try:
        from models import YouTubeChannel

        # Calculate date range
        start_date = datetime.utcnow() - timedelta(days=days)

        # Base query for videos
        query = GeneratedVideo.query.filter(
            GeneratedVideo.created_at >= start_date
        )

        if channel_id:
            query = query.filter_by(channel_id=channel_id)

        videos = query.all()

        if not videos:
            return {
                'success': True,
                'message': f'No videos found for the specified period',
                'channel_id': channel_id,
                'days': days
            }

        # Aggregate statistics
        total_videos = len(videos)
        total_views = 0
        total_likes = 0
        total_comments = 0
        successful_videos = 0

        # Get latest snapshots for each video
        for video in videos:
            latest_snapshot = PerformanceSnapshot.query.filter_by(video_id=video.id)\
                .order_by(PerformanceSnapshot.snapshot_at.desc())\
                .first()

            if latest_snapshot:
                total_views += latest_snapshot.view_count or 0
                total_likes += latest_snapshot.like_count or 0
                total_comments += latest_snapshot.comment_count or 0

                # Count as successful if it has decent engagement
                if (latest_snapshot.view_count or 0) >= 1000:
                    successful_videos += 1

        # Calculate averages
        avg_views_per_video = total_views / total_videos if total_videos > 0 else 0
        avg_likes_per_video = total_likes / total_videos if total_videos > 0 else 0
        success_rate = (successful_videos / total_videos) * 100 if total_videos > 0 else 0

        # Get channel info if specified
        channel_name = None
        if channel_id:
            channel = YouTubeChannel.query.get(channel_id)
            channel_name = channel.name if channel else "Unknown"

        report = {
            'report_type': 'performance_summary',
            'channel_id': channel_id,
            'channel_name': channel_name,
            'period_days': days,
            'generated_at': datetime.utcnow().isoformat(),
            'summary': {
                'total_videos': total_videos,
                'total_views': total_views,
                'total_likes': total_likes,
                'total_comments': total_comments,
                'successful_videos': successful_videos,
                'avg_views_per_video': avg_views_per_video,
                'avg_likes_per_video': avg_likes_per_video,
                'success_rate_percent': success_rate
            }
        }

        print(f"Generated performance report: {total_videos} videos, "
              f"{total_views} total views, {success_rate:.1f}% success rate")

        return {
            'success': True,
            'report': report
        }

    except Exception as e:
        print(f"Error generating performance report: {str(e)}")
        raise self.retry(countdown=120, max_retries=2, exc=e)

"""
Content Matching Utilities for AI Music Empire V2

This module contains intelligent algorithms for matching pre-generated content
to channel requirements, optimizing API usage and improving efficiency.
"""

from typing import Optional, List
from models import MusicQueueTrack, YouTubeChannel, db
import json
from datetime import datetime, timedelta


def find_best_track_for_channel(channel: YouTubeChannel) -> Optional[MusicQueueTrack]:
    """
    Find the best matching track from the music queue for a given channel.

    This function implements intelligent content matching based on:
    - Genre preferences from channel settings
    - Quality scores of available tracks
    - Freshness (older tracks get priority)
    - Usage patterns and success rates

    Args:
        channel: YouTubeChannel object to find content for

    Returns:
        MusicQueueTrack: Best matching track, or None if no suitable track found
    """
    try:
        # Base query for available tracks
        query = MusicQueueTrack.query.filter_by(status='available')

        # Get channel preferences
        channel_genres = []
        if channel.selected_genres:
            try:
                channel_genres = json.loads(channel.selected_genres)
            except json.JSONDecodeError:
                channel_genres = []

        # If channel has genre preferences, prioritize those
        if channel_genres:
            # First, try to find tracks that match channel's preferred genres
            matching_tracks = query.filter(MusicQueueTrack.genre.in_(channel_genres)).all()

            if matching_tracks:
                # Sort by quality score (descending) and creation time (ascending - older first)
                best_track = max(matching_tracks,
                               key=lambda t: (t.quality_score, -t.created_at.timestamp()))
            else:
                # No genre matches, fall back to any available track
                all_tracks = query.all()
                if not all_tracks:
                    return None
                best_track = max(all_tracks,
                               key=lambda t: (t.quality_score, -t.created_at.timestamp()))
        else:
            # No channel preferences, use any available track
            all_tracks = query.all()
            if not all_tracks:
                return None
            best_track = max(all_tracks,
                           key=lambda t: (t.quality_score, -t.created_at.timestamp()))

        # Reserve the track immediately to prevent race conditions
        best_track.status = 'reserved'
        best_track.used_by_channel_id = channel.id
        db.session.commit()

        print(f"🎵 [Content Matcher] Found track '{best_track.title}' for channel '{channel.name}'")
        return best_track

    except Exception as e:
        print(f"❌ [Content Matcher] Error finding track for channel {channel.id}: {str(e)}")
        db.session.rollback()
        return None


def get_channel_genre_preferences(channel: YouTubeChannel) -> List[str]:
    """
    Extract genre preferences from channel settings.

    Args:
        channel: YouTubeChannel object

    Returns:
        List of preferred genres
    """
    if not channel.selected_genres:
        return []

    try:
        genres = json.loads(channel.selected_genres)
        return genres if isinstance(genres, list) else []
    except json.JSONDecodeError:
        return []


def calculate_track_fitness_score(track: MusicQueueTrack, channel: YouTubeChannel) -> float:
    """
    Calculate how well a track fits a channel's requirements.

    Args:
        track: MusicQueueTrack to evaluate
        channel: YouTubeChannel requirements

    Returns:
        Fitness score between 0.0 and 1.0
    """
    score = 0.0
    max_score = 1.0

    # Genre match (40% weight)
    channel_genres = get_channel_genre_preferences(channel)
    if channel_genres and track.genre in channel_genres:
        score += 0.4
    elif not channel_genres:
        # If no preferences, give partial credit
        score += 0.2

    # Quality score (30% weight)
    score += track.quality_score * 0.3

    # Freshness bonus (20% weight) - prefer tracks that haven't been sitting too long
    days_old = (datetime.utcnow() - track.created_at).days
    if days_old < 7:
        freshness_score = 0.2
    elif days_old < 14:
        freshness_score = 0.15
    elif days_old < 30:
        freshness_score = 0.1
    else:
        freshness_score = 0.05

    score += freshness_score

    # Success rate bonus (10% weight)
    score += track.success_rate * 0.1

    return min(score, max_score)


def update_track_quality_after_use(track: MusicQueueTrack, upload_successful: bool):
    """
    Update track quality metrics after use in automation.

    Args:
        track: MusicQueueTrack that was used
        upload_successful: Whether the upload was successful
    """
    try:
        # Update success rate
        track.calculate_success_rate(upload_successful)

        # Adjust quality score based on performance
        if upload_successful:
            # Small positive adjustment for successful uploads
            track.update_quality_score(min(track.quality_score + 0.1, 1.0))
        else:
            # Small negative adjustment for failed uploads
            track.update_quality_score(max(track.quality_score - 0.05, 0.0))

        db.session.commit()

    except Exception as e:
        print(f"❌ [Content Matcher] Error updating track quality: {str(e)}")
        db.session.rollback()


def cleanup_expired_tracks():
    """
    Remove tracks that are too old or have been archived.

    This function should be called periodically to maintain queue health.
    """
    try:
        # Remove tracks older than 60 days
        cutoff_date = datetime.utcnow() - timedelta(days=60)
        expired_count = MusicQueueTrack.query.filter(
            MusicQueueTrack.created_at < cutoff_date,
            MusicQueueTrack.status == 'available'
        ).update({'status': 'archived'})

        # Remove tracks that have been used and are older than 30 days
        used_cutoff = datetime.utcnow() - timedelta(days=30)
        used_count = MusicQueueTrack.query.filter(
            MusicQueueTrack.used_at < used_cutoff,
            MusicQueueTrack.status == 'used'
        ).delete()

        db.session.commit()

        if expired_count > 0 or used_count > 0:
            print(f"🧹 [Content Matcher] Cleaned up {expired_count} expired and {used_count} old used tracks")

    except Exception as e:
        print(f"❌ [Content Matcher] Error during cleanup: {str(e)}")
        db.session.rollback()

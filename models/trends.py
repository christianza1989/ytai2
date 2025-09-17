"""
Trending topics models for AI Music Empire V3

This module contains models for tracking trending topics and
implementing the "Trending Hijacker" functionality.
"""

from .database import db
from datetime import datetime, timedelta
import json


class TrendingTopic(db.Model):
    """
    Model for tracking trending topics detected from various platforms.

    This model stores information about trending topics that can be
    "hijacked" by generating relevant content quickly.
    """
    __tablename__ = 'trending_topics'

    id = db.Column(db.Integer, primary_key=True)

    # Topic information
    topic_name = db.Column(db.String(255), nullable=False)
    platform = db.Column(db.String(50), nullable=False)  # e.g., 'TikTok', 'YouTube', 'Instagram'
    keywords = db.Column(db.Text)  # JSON array of related keywords

    # Detection and scoring
    detected_at = db.Column(db.DateTime, default=datetime.utcnow)
    viral_score = db.Column(db.Float, default=0.0)  # 0.0 to 1.0 scale
    engagement_volume = db.Column(db.Integer, default=0)  # Total engagements detected

    # Status tracking
    status = db.Column(db.String(50), default='detected')  # detected, analyzing, hijacking, hijacked, expired

    # Hijack information
    hijack_video_id = db.Column(db.Integer, db.ForeignKey('generated_videos.id'), nullable=True)
    hijack_started_at = db.Column(db.DateTime, nullable=True)
    hijack_completed_at = db.Column(db.DateTime, nullable=True)

    # Additional metadata
    category = db.Column(db.String(100))  # e.g., 'music', 'dance', 'gaming', 'viral'
    region = db.Column(db.String(10), default='global')  # ISO country code or 'global'
    language = db.Column(db.String(10), default='en')  # ISO language code

    # Relationship to hijack video
    hijack_video = db.relationship('GeneratedVideo', backref=db.backref('hijacked_trends', lazy=True))

    def __repr__(self):
        return f'<TrendingTopic "{self.topic_name}" platform={self.platform} score={self.viral_score}>'

    @classmethod
    def create_from_trend_data(cls, trend_data: dict):
        """
        Create a TrendingTopic from trend detection data.

        Args:
            trend_data: Dictionary containing trend information

        Returns:
            TrendingTopic: The created trending topic
        """
        topic = cls(
            topic_name=trend_data.get('topic', ''),
            platform=trend_data.get('platform', ''),
            keywords=json.dumps(trend_data.get('keywords', [])),
            viral_score=trend_data.get('viral_score', 0.0),
            engagement_volume=trend_data.get('engagement_volume', 0),
            category=trend_data.get('category', 'unknown'),
            region=trend_data.get('region', 'global'),
            language=trend_data.get('language', 'en')
        )
        return topic

    def is_recently_processed(self, hours: int = 24) -> bool:
        """
        Check if this topic was recently processed within the given time frame.

        Args:
            hours: Number of hours to check back

        Returns:
            bool: True if topic was processed recently
        """
        if not self.detected_at:
            return False

        cutoff_time = datetime.utcnow() - timedelta(hours=hours)
        return self.detected_at > cutoff_time

    def mark_as_hijacking(self):
        """Mark the topic as being hijacked."""
        self.status = 'hijacking'
        self.hijack_started_at = datetime.utcnow()

    def mark_as_hijacked(self, video_id: int):
        """Mark the topic as successfully hijacked."""
        self.status = 'hijacked'
        self.hijack_video_id = video_id
        self.hijack_completed_at = datetime.utcnow()

    def mark_as_expired(self):
        """Mark the topic as expired (no longer trending)."""
        self.status = 'expired'

    def get_keywords_list(self) -> list:
        """
        Get keywords as a Python list.

        Returns:
            list: List of keywords
        """
        if self.keywords:
            try:
                return json.loads(self.keywords)
            except (json.JSONDecodeError, TypeError):
                return []
        return []

    def set_keywords_list(self, keywords: list):
        """
        Set keywords from a Python list.

        Args:
            keywords: List of keywords
        """
        self.keywords = json.dumps(keywords) if keywords else None

    def calculate_hijack_score(self) -> float:
        """
        Calculate a score for how valuable it would be to hijack this trend.

        Returns:
            float: Hijack score (0.0 to 1.0)
        """
        # Base score from viral score
        score = self.viral_score

        # Boost for high engagement
        if self.engagement_volume > 10000:
            score += 0.2
        elif self.engagement_volume > 1000:
            score += 0.1

        # Boost for music-related trends
        if self.category and 'music' in self.category.lower():
            score += 0.15

        # Penalty for recently processed topics
        if self.is_recently_processed(12):  # Within last 12 hours
            score *= 0.5

        return min(score, 1.0)  # Cap at 1.0

    def generate_music_prompt(self) -> str:
        """
        Generate a music creation prompt based on the trending topic.

        Returns:
            str: Generated prompt for music creation
        """
        keywords = self.get_keywords_list()
        keyword_text = ', '.join(keywords[:5]) if keywords else self.topic_name

        prompt_templates = {
            'music': f"Create an energetic and catchy {keyword_text} track that captures the current viral trend. Make it perfect for social media sharing and dancing.",
            'dance': f"Create an upbeat dance track inspired by {keyword_text}. Focus on infectious rhythms and melodies that encourage movement.",
            'gaming': f"Create an epic and immersive soundtrack for {keyword_text}. Build tension and excitement with dynamic arrangements.",
            'viral': f"Create a viral-worthy track based on {keyword_text}. Make it highly shareable with memorable hooks and beats."
        }

        template = prompt_templates.get(self.category, prompt_templates['viral'])
        return template

    def to_dict(self) -> dict:
        """
        Convert topic to dictionary for API responses.

        Returns:
            dict: Topic data as dictionary
        """
        return {
            'id': self.id,
            'topic_name': self.topic_name,
            'platform': self.platform,
            'keywords': self.get_keywords_list(),
            'detected_at': self.detected_at.isoformat() if self.detected_at else None,
            'viral_score': self.viral_score,
            'engagement_volume': self.engagement_volume,
            'status': self.status,
            'category': self.category,
            'region': self.region,
            'language': self.language,
            'hijack_video_id': self.hijack_video_id,
            'hijack_started_at': self.hijack_started_at.isoformat() if self.hijack_started_at else None,
            'hijack_completed_at': self.hijack_completed_at.isoformat() if self.hijack_completed_at else None,
            'hijack_score': self.calculate_hijack_score()
        }


class TrendDetectionLog(db.Model):
    """
    Log of trend detection activities for debugging and analytics.
    """
    __tablename__ = 'trend_detection_logs'

    id = db.Column(db.Integer, primary_key=True)
    timestamp = db.Column(db.DateTime, default=datetime.utcnow)

    # Detection details
    platform = db.Column(db.String(50), nullable=False)
    detection_method = db.Column(db.String(50), default='simulated')  # 'api', 'scraping', 'simulated'
    topics_found = db.Column(db.Integer, default=0)

    # Results
    topics_created = db.Column(db.Integer, default=0)
    topics_skipped = db.Column(db.Integer, default=0)  # Already processed recently

    # Metadata
    processing_time = db.Column(db.Float)  # in seconds
    error_message = db.Column(db.Text)

    def __repr__(self):
        return f'<TrendDetectionLog {self.timestamp} platform={self.platform} topics={self.topics_found}>'

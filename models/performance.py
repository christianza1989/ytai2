"""
Performance tracking models for AI Music Empire V3

This module contains models for tracking historical performance data
of generated videos to enable analytics and adaptive learning.
"""

from .database import db
from datetime import datetime


class PerformanceSnapshot(db.Model):
    """
    Historical performance snapshots for generated videos.

    This model stores performance metrics at different time intervals
    to enable trend analysis and adaptive content optimization.
    """
    __tablename__ = 'performance_snapshots'

    id = db.Column(db.Integer, primary_key=True)
    video_id = db.Column(db.Integer, db.ForeignKey('generated_videos.id'), nullable=False)

    # Snapshot metadata
    snapshot_at = db.Column(db.DateTime, default=datetime.utcnow)
    snapshot_type = db.Column(db.String(50))  # e.g., '24h', '7d', '30d'

    # Performance metrics
    view_count = db.Column(db.Integer, default=0)
    like_count = db.Column(db.Integer, default=0)
    comment_count = db.Column(db.Integer, default=0)
    share_count = db.Column(db.Integer, default=0)

    # Engagement metrics
    average_view_duration = db.Column(db.Float)  # in seconds
    click_through_rate = db.Column(db.Float)  # CTR percentage
    subscriber_gain = db.Column(db.Integer, default=0)

    # Revenue metrics (if applicable)
    estimated_revenue = db.Column(db.Float, default=0.0)
    monetization_status = db.Column(db.String(50))  # 'eligible', 'monetized', 'restricted'

    # Relationship to video
    video = db.relationship('GeneratedVideo', backref=db.backref('performance_snapshots', lazy=True))

    def __repr__(self):
        return f'<PerformanceSnapshot video_id={self.video_id} type={self.snapshot_type} views={self.view_count}>'

    @classmethod
    def create_snapshot(cls, video_id: int, snapshot_type: str = '24h'):
        """
        Create a new performance snapshot for a video.

        Args:
            video_id: ID of the GeneratedVideo
            snapshot_type: Type of snapshot ('24h', '7d', '30d')

        Returns:
            PerformanceSnapshot: The created snapshot
        """
        snapshot = cls(
            video_id=video_id,
            snapshot_type=snapshot_type,
            snapshot_at=datetime.utcnow()
        )

        # In a real implementation, you would fetch actual metrics from YouTube API
        # For now, we'll use placeholder values
        snapshot.view_count = 0
        snapshot.like_count = 0
        snapshot.comment_count = 0
        snapshot.share_count = 0
        snapshot.average_view_duration = 0.0
        snapshot.click_through_rate = 0.0
        snapshot.subscriber_gain = 0
        snapshot.estimated_revenue = 0.0
        snapshot.monetization_status = 'eligible'

        return snapshot

    def calculate_engagement_rate(self) -> float:
        """
        Calculate engagement rate based on available metrics.

        Returns:
            float: Engagement rate as percentage
        """
        if self.view_count and self.view_count > 0:
            total_engagements = self.like_count + self.comment_count + self.share_count
            return (total_engagements / self.view_count) * 100
        return 0.0

    def to_dict(self) -> dict:
        """
        Convert snapshot to dictionary for API responses.

        Returns:
            dict: Snapshot data as dictionary
        """
        return {
            'id': self.id,
            'video_id': self.video_id,
            'snapshot_at': self.snapshot_at.isoformat() if self.snapshot_at else None,
            'snapshot_type': self.snapshot_type,
            'view_count': self.view_count,
            'like_count': self.like_count,
            'comment_count': self.comment_count,
            'share_count': self.share_count,
            'average_view_duration': self.average_view_duration,
            'click_through_rate': self.click_through_rate,
            'subscriber_gain': self.subscriber_gain,
            'estimated_revenue': self.estimated_revenue,
            'monetization_status': self.monetization_status,
            'engagement_rate': self.calculate_engagement_rate()
        }

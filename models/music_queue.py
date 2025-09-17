from .database import db
from datetime import datetime


class MusicQueueTrack(db.Model):
    """
    Smart music queue for storing and managing generated tracks.

    This model implements the intelligent music queue system that allows
    reuse of generated tracks to optimize API costs and improve performance.
    """
    __tablename__ = 'music_queue_tracks'

    id = db.Column(db.Integer, primary_key=True)

    # Track metadata
    title = db.Column(db.String(200), nullable=False)
    audio_url = db.Column(db.String(500), nullable=False)
    image_url = db.Column(db.String(500), nullable=True)

    # Content classification
    genre = db.Column(db.String(50), nullable=True)
    mood = db.Column(db.String(50), nullable=True)
    duration = db.Column(db.Integer, nullable=True)  # Duration in seconds

    # Quality and usage tracking
    quality_score = db.Column(db.Float, default=0.0)  # 0.0 to 1.0 quality rating
    usage_count = db.Column(db.Integer, default=0)  # How many times this track has been used
    success_rate = db.Column(db.Float, default=0.0)  # Upload success rate (0.0 to 1.0)

    # Status management
    status = db.Column(db.String(20), default='available')  # available, used, archived, rejected

    # Source tracking
    source_video_id = db.Column(db.Integer, db.ForeignKey('generated_videos.id'), nullable=True)

    # Usage tracking
    generated_at = db.Column(db.DateTime, default=datetime.utcnow)
    used_at = db.Column(db.DateTime, nullable=True)
    used_by_channel_id = db.Column(db.Integer, db.ForeignKey('youtube_channels.id'), nullable=True)

    # Metadata
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    source_video = db.relationship('GeneratedVideo', back_populates='queued_tracks')
    used_by_channel = db.relationship('YouTubeChannel', backref='used_tracks')

    def __repr__(self):
        return f'<MusicQueueTrack {self.id} - {self.title} - {self.status}>'

    def mark_as_used(self, channel_id):
        """Mark this track as used by a specific channel."""
        self.status = 'used'
        self.used_at = datetime.utcnow()
        self.used_by_channel_id = channel_id
        self.usage_count += 1

    def update_quality_score(self, new_score):
        """Update the quality score with weighted average."""
        if self.usage_count == 0:
            self.quality_score = new_score
        else:
            # Weighted average: current score has more weight
            self.quality_score = (self.quality_score * self.usage_count + new_score) / (self.usage_count + 1)

    def calculate_success_rate(self, upload_successful):
        """Update success rate based on upload outcome."""
        if upload_successful:
            new_rate = (self.success_rate * self.usage_count + 1) / (self.usage_count + 1)
        else:
            new_rate = (self.success_rate * self.usage_count) / (self.usage_count + 1)

        self.success_rate = new_rate

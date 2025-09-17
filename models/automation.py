from .database import db
from datetime import datetime


class AutomationRun(db.Model):
    """
    Tracks automation runs for each channel.

    This model stores the history and status of automated content generation
    and publishing runs for monitoring and analytics purposes.
    """
    __tablename__ = 'automation_runs'

    id = db.Column(db.Integer, primary_key=True)

    # Link to the channel this automation run is for
    channel_id = db.Column(db.Integer, db.ForeignKey('youtube_channels.id'), nullable=False)

    # Automation run status
    status = db.Column(db.String(20), default='scheduled')  # scheduled, running, completed, failed, cancelled

    # Timing information
    started_at = db.Column(db.DateTime, nullable=True)
    completed_at = db.Column(db.DateTime, nullable=True)

    # Performance metrics
    tracks_used = db.Column(db.Integer, default=0)  # How many tracks from queue were used
    api_calls_made = db.Column(db.Integer, default=0)  # API calls made during this run
    new_tracks_generated = db.Column(db.Integer, default=0)  # New tracks generated

    # Error handling
    error_message = db.Column(db.Text, nullable=True)

    # Metadata
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    channel = db.relationship('YouTubeChannel', backref='automation_runs')

    def __repr__(self):
        return f'<AutomationRun {self.id} - Channel {self.channel_id} - {self.status}>'

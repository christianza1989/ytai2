from .database import db
from datetime import datetime

class YouTubeChannel(db.Model):
    __tablename__ = 'youtube_channels'

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(150), nullable=False)
    channel_name = db.Column(db.String(150), nullable=True)  # Display name for the channel
    youtube_channel_id = db.Column(db.String(100), unique=True, nullable=True)

    # Channel statistics
    subscribers = db.Column(db.Integer, default=0)
    monthly_revenue = db.Column(db.Float, default=0.0)
    channel_url = db.Column(db.String(255), nullable=True)

    # API credentials
    api_key = db.Column(db.String(255), nullable=True)
    client_id = db.Column(db.String(255), nullable=True)
    client_secret = db.Column(db.String(255), nullable=True)

    # Kredencialus saugosime kaip užšifruotą JSON tekstą
    oauth_credentials = db.Column(db.Text, nullable=True)

    # Additional settings
    selected_genres = db.Column(db.Text, nullable=True)  # JSON array of selected genres
    upload_schedule = db.Column(db.Text, nullable=True)  # JSON schedule configuration

    # Automation settings
    automation_enabled = db.Column(db.Boolean, default=False)
    last_run_at = db.Column(db.DateTime, nullable=True)
    next_run_at = db.Column(db.DateTime, nullable=True)
    automation_next_run = db.Column(db.DateTime, nullable=True)
    last_upload = db.Column(db.DateTime, nullable=True)
    upload_schedule_json = db.Column(db.Text, nullable=True)  # Complex schedule configuration

    status = db.Column(db.String(50), default='pending_auth', nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Ryšys su sugeneruotais video
    videos = db.relationship('GeneratedVideo', backref='channel', lazy=True, cascade="all, delete-orphan")

    def __repr__(self):
        return f'<YouTubeChannel {self.name}>'

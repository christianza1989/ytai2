from .database import db
from datetime import datetime

class GeneratedVideo(db.Model):
    __tablename__ = 'generated_videos'

    id = db.Column(db.Integer, primary_key=True)
    # Ryšys su kanalu, kuriam priklauso video
    channel_id = db.Column(db.Integer, db.ForeignKey('youtube_channels.id'), nullable=False)

    prompt = db.Column(db.Text, nullable=False)  # Muzikos generavimo užklausa

    status = db.Column(db.String(50), default='pending', nullable=False) # pvz., pending, generating, ready, uploading, uploaded, failed
    
    # Nuorodos į failus (bus saugomi lokaliai V1)
    audio_url = db.Column(db.String(500))
    image_url = db.Column(db.String(500))
    video_path = db.Column(db.String(500)) # Kelias iki sugeneruoto .mp4 failo

    # Tarpiniai rezultatai progresyviam atvaizdavimui
    partial_results_json = db.Column(db.Text, nullable=True)

    # YouTube informacija po įkėlimo
    youtube_video_id = db.Column(db.String(50), nullable=True)

    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    # Relationship to queued tracks
    queued_tracks = db.relationship('MusicQueueTrack', back_populates='source_video', lazy=True)
    
    def __repr__(self):
        return f'<GeneratedVideo {self.id} - {self.status}>'

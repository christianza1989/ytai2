"""
Voice character models for AI Music Empire V3

This module contains models for managing voice characters and
implementing the "Voice Empire" functionality.
"""

from .database import db
from datetime import datetime
import json


class VoiceCharacter(db.Model):
    """
    Model for managing voice characters used in voice cloning and TTS.

    This model stores information about different voice profiles that can be
    used for creating unique audio branding and narration.
    """
    __tablename__ = 'voice_characters'

    id = db.Column(db.Integer, primary_key=True)

    # Basic information
    name = db.Column(db.String(100), unique=True, nullable=False)
    display_name = db.Column(db.String(150), nullable=False)

    # Provider information
    provider = db.Column(db.String(50), nullable=False)  # e.g., 'ElevenLabs', 'Play.ht', 'Respeecher'
    voice_id = db.Column(db.String(100), nullable=False)  # Provider's internal voice ID
    provider_model = db.Column(db.String(100))  # Specific model used by provider

    # Voice characteristics
    gender = db.Column(db.String(20))  # 'male', 'female', 'neutral'
    age_group = db.Column(db.String(20))  # 'child', 'young', 'adult', 'senior'
    accent = db.Column(db.String(50))  # e.g., 'american', 'british', 'australian'
    language = db.Column(db.String(10), default='en')  # ISO language code

    # Audio settings
    stability = db.Column(db.Float, default=0.5)  # Voice stability (0.0 to 1.0)
    similarity_boost = db.Column(db.Float, default=0.8)  # Similarity to original (0.0 to 1.0)
    style_exaggeration = db.Column(db.Float, default=0.0)  # Style exaggeration (0.0 to 1.0)
    speaker_boost = db.Column(db.Boolean, default=True)  # Speaker boost enabled

    # Usage tracking
    is_active = db.Column(db.Boolean, default=True)
    usage_count = db.Column(db.Integer, default=0)
    last_used_at = db.Column(db.DateTime, nullable=True)

    # Metadata
    description = db.Column(db.Text)
    tags = db.Column(db.Text)  # JSON array of tags
    sample_audio_url = db.Column(db.String(500))  # URL to sample audio

    # Timestamps
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    def __repr__(self):
        return f'<VoiceCharacter "{self.name}" provider={self.provider}>'

    @classmethod
    def create_from_provider_data(cls, provider_data: dict):
        """
        Create a VoiceCharacter from provider API data.

        Args:
            provider_data: Dictionary containing voice data from provider

        Returns:
            VoiceCharacter: The created voice character
        """
        voice = cls(
            name=provider_data.get('name', ''),
            display_name=provider_data.get('display_name', provider_data.get('name', '')),
            provider=provider_data.get('provider', ''),
            voice_id=provider_data.get('voice_id', ''),
            provider_model=provider_data.get('model', ''),
            gender=provider_data.get('gender'),
            age_group=provider_data.get('age_group'),
            accent=provider_data.get('accent'),
            language=provider_data.get('language', 'en'),
            description=provider_data.get('description'),
            tags=json.dumps(provider_data.get('tags', [])),
            sample_audio_url=provider_data.get('sample_url')
        )

        # Set default audio settings
        voice.stability = provider_data.get('stability', 0.5)
        voice.similarity_boost = provider_data.get('similarity_boost', 0.8)
        voice.style_exaggeration = provider_data.get('style_exaggeration', 0.0)
        voice.speaker_boost = provider_data.get('speaker_boost', True)

        return voice

    def get_tags_list(self) -> list:
        """
        Get tags as a Python list.

        Returns:
            list: List of tags
        """
        if self.tags:
            try:
                return json.loads(self.tags)
            except (json.JSONDecodeError, TypeError):
                return []
        return []

    def set_tags_list(self, tags: list):
        """
        Set tags from a Python list.

        Args:
            tags: List of tags
        """
        self.tags = json.dumps(tags) if tags else None

    def increment_usage(self):
        """Increment usage count and update last used timestamp."""
        self.usage_count += 1
        self.last_used_at = datetime.utcnow()

    def get_audio_settings(self) -> dict:
        """
        Get audio settings as a dictionary for API calls.

        Returns:
            dict: Audio settings for TTS API
        """
        return {
            'stability': self.stability,
            'similarity_boost': self.similarity_boost,
            'style_exaggeration': self.style_exaggeration,
            'speaker_boost': self.speaker_boost
        }

    def generate_intro_script(self, channel_name: str, video_title: str) -> str:
        """
        Generate an intro script for a YouTube video.

        Args:
            channel_name: Name of the YouTube channel
            video_title: Title of the video

        Returns:
            str: Generated intro script
        """
        templates = [
            f"Welcome to {channel_name}! Today we're diving into {video_title}.",
            f"Hey everyone, {channel_name} here with something special: {video_title}.",
            f"What's up music lovers? {channel_name} bringing you {video_title}.",
            f"Hello and welcome! On {channel_name} today, we have {video_title}.",
            f"Ready for some amazing music? {channel_name} presents {video_title}."
        ]

        # Choose template based on voice characteristics
        if self.age_group == 'young':
            template_index = 2  # More casual
        elif self.accent == 'british':
            template_index = 3  # More formal
        else:
            template_index = 0  # Default

        return templates[template_index]

    def generate_outro_script(self, channel_name: str) -> str:
        """
        Generate an outro script for a YouTube video.

        Args:
            channel_name: Name of the YouTube channel

        Returns:
            str: Generated outro script
        """
        templates = [
            f"Thanks for watching! Don't forget to like, subscribe to {channel_name}, and hit that bell for more music!",
            f"If you enjoyed this, smash that like button and subscribe to {channel_name} for weekly uploads!",
            f"See you in the next one! Subscribe to {channel_name} and turn on notifications!",
            f"That's all for today! Like, comment, and subscribe to {channel_name}!",
            f"Until next time! Stay tuned to {channel_name} for more amazing content!"
        ]

        # Choose template based on voice characteristics
        if self.age_group == 'young':
            template_index = 1  # More energetic
        elif self.accent == 'british':
            template_index = 4  # More polite
        else:
            template_index = 0  # Default

        return templates[template_index]

    def to_dict(self) -> dict:
        """
        Convert voice character to dictionary for API responses.

        Returns:
            dict: Voice character data as dictionary
        """
        return {
            'id': self.id,
            'name': self.name,
            'display_name': self.display_name,
            'provider': self.provider,
            'voice_id': self.voice_id,
            'provider_model': self.provider_model,
            'gender': self.gender,
            'age_group': self.age_group,
            'accent': self.accent,
            'language': self.language,
            'stability': self.stability,
            'similarity_boost': self.similarity_boost,
            'style_exaggeration': self.style_exaggeration,
            'speaker_boost': self.speaker_boost,
            'is_active': self.is_active,
            'usage_count': self.usage_count,
            'last_used_at': self.last_used_at.isoformat() if self.last_used_at else None,
            'description': self.description,
            'tags': self.get_tags_list(),
            'sample_audio_url': self.sample_audio_url,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None
        }


class VoiceGenerationLog(db.Model):
    """
    Log of voice generation activities for tracking and analytics.
    """
    __tablename__ = 'voice_generation_logs'

    id = db.Column(db.Integer, primary_key=True)
    timestamp = db.Column(db.DateTime, default=datetime.utcnow)

    # Generation details
    voice_character_id = db.Column(db.Integer, db.ForeignKey('voice_characters.id'), nullable=False)
    text_content = db.Column(db.Text, nullable=False)
    audio_length_seconds = db.Column(db.Float)

    # API details
    provider = db.Column(db.String(50), nullable=False)
    api_call_duration = db.Column(db.Float)  # in seconds
    tokens_used = db.Column(db.Integer)  # If applicable

    # Results
    success = db.Column(db.Boolean, default=True)
    error_message = db.Column(db.Text)
    audio_file_path = db.Column(db.String(500))

    # Relationship to voice character
    voice_character = db.relationship('VoiceCharacter', backref=db.backref('generation_logs', lazy=True))

    def __repr__(self):
        return f'<VoiceGenerationLog voice_id={self.voice_character_id} success={self.success} duration={self.audio_length_seconds}s>'

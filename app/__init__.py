from flask import Flask
from config import Config
from models.database import db
from tasks import celery

def create_app(config_class=Config):
    """Creates and configures an instance of the Flask application."""
    app = Flask(__name__)
    app.config.from_object(config_class)

    # Initialize logging
    config_class.init_logging()

    # Susiejame plėtinius su aplikacija
    db.init_app(app)
    celery.conf.update(app.config)

    # Importuojame modelius, kad SQLAlchemy juos matytų ir sukurtų lentelių atvaizdavimą
    from models import (
        YouTubeChannel,
        GeneratedVideo,
        AutomationRun,
        MusicQueueTrack,
        PerformanceSnapshot,
        TrendingTopic,
        TrendDetectionLog,
        VoiceCharacter,
        VoiceGenerationLog
    )

    # Register blueprints
    from app.routes.main import bp as main_bp
    app.register_blueprint(main_bp)

    from app.routes.channels import bp as channels_bp
    app.register_blueprint(channels_bp)

    from app.routes.youtube_channels import bp as youtube_channels_bp
    app.register_blueprint(youtube_channels_bp)

    from app.routes.oauth_youtube import bp as oauth_youtube_bp
    app.register_blueprint(oauth_youtube_bp)

    from app.routes.music_generator import bp as music_generator_bp
    app.register_blueprint(music_generator_bp)

    @app.route('/test/')
    def test_page():
        return '<h1>Testing the Flask Application Factory Pattern</h1>'

    return app

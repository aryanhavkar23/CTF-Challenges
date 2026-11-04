"""Application factory for ARCHIVE // 09."""
import os
from flask import Flask
from app.database import init_app, init_database
from app.routes import auth_bp, archive_bp


def create_app(test_config=None):
    """Create and configure an instance of the Flask application."""
    app = Flask(__name__, instance_relative_config=True)

    base_dir = os.path.abspath(os.path.join(app.root_path, '..'))
    default_db_path = os.path.join(base_dir, 'data', 'archive.db')

    app.config.from_mapping(
        SECRET_KEY=os.environ.get('SECRET_KEY', 'archive-09-development-secret-key-change-in-prod'),
        DATABASE=os.environ.get('DATABASE_PATH', default_db_path),
    )

    if test_config is not None:
        app.config.update(test_config)

    # Initialize SQLite context management
    init_app(app)

    # Auto-initialize database if not already created
    db_path = app.config['DATABASE']
    if not os.path.exists(db_path):
        init_database(db_path)

    # Register blueprints
    app.register_blueprint(auth_bp)
    app.register_blueprint(archive_bp)

    return app

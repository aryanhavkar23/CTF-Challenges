"""SQLite database connection and lifecycle management."""
import os
import sqlite3
from flask import g, current_app


def get_db():
    """Get or create a database connection for the current request context."""
    if 'db' not in g:
        db_path = current_app.config['DATABASE']
        # Ensure parent directory exists
        os.makedirs(os.path.dirname(os.path.abspath(db_path)), exist_ok=True)
        g.db = sqlite3.connect(
            db_path,
            detect_types=sqlite3.PARSE_DECLTYPES
        )
        g.db.row_factory = sqlite3.Row
        # Enable foreign key support in SQLite
        g.db.execute("PRAGMA foreign_keys = ON")
    return g.db


def close_db(e=None):
    """Close the database connection at the end of the request."""
    db = g.pop('db', None)
    if db is not None:
        db.close()


def init_app(app):
    """Register database teardown callback with the application."""
    app.teardown_appcontext(close_db)

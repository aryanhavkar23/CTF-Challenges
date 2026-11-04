"""Routes package for ARCHIVE // 09."""
from .auth import auth_bp, login_required
from .archive import archive_bp

__all__ = ['auth_bp', 'login_required', 'archive_bp']

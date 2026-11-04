"""Authentication routes for ARCHIVE // 09."""
from functools import wraps
from flask import Blueprint, render_template, request, redirect, url_for, session, flash
from werkzeug.security import check_password_hash
from app.database.db import get_db

auth_bp = Blueprint('auth', __name__)


def login_required(view):
    """Decorator to require authenticated session for protected routes."""
    @wraps(view)
    def wrapped_view(**kwargs):
        if 'user_id' not in session:
            flash('Authentication required to access the archival system.', 'warning')
            return redirect(url_for('auth.login', next=request.url))
        return view(**kwargs)
    return wrapped_view


@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    """Handle user authentication for archive staff."""
    if 'user_id' in session:
        return redirect(url_for('archive.control'))

    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '').strip()

        if not username or not password:
            flash('Please enter both username and password.', 'danger')
            return render_template('login.html', username=username), 400

        db = get_db()
        # Parameterized query - Authentication is not vulnerable
        cursor = db.execute(
            "SELECT id, username, password, role FROM users WHERE username = ?",
            (username,)
        )
        user = cursor.fetchone()

        if user and check_password_hash(user['password'], password):
            session.clear()
            session['user_id'] = user['id']
            session['username'] = user['username']
            session['role'] = user['role']
            flash(f'Session authorized. Welcome back, {user["username"]}.', 'success')
            next_url = request.args.get('next')
            if next_url and next_url.startswith('/'):
                return redirect(next_url)
            return redirect(url_for('archive.control'))
        else:
            flash('Invalid username or security credentials.', 'danger')
            return render_template('login.html', username=username), 401

    return render_template('login.html')


@auth_bp.route('/logout', methods=['GET', 'POST'])
def logout():
    """Terminate the active archive session."""
    session.clear()
    flash('Archive control session terminated.', 'info')
    return redirect(url_for('auth.login'))

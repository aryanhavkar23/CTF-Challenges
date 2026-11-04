"""Archive control, record detail, catalog, and system event routes for ARCHIVE // 09."""
import sqlite3
from flask import Blueprint, render_template, request, redirect, url_for
from app.database.db import get_db
from app.routes.auth import login_required

archive_bp = Blueprint('archive', __name__)


@archive_bp.route('/', methods=['GET'])
@login_required
def index():
    """Redirect index to archive control interface."""
    return redirect(url_for('archive.control'))


@archive_bp.route('/control', methods=['GET', 'POST'])
@login_required
def control():
    """Archive control dashboard with legacy records search system.
    Intentionally contains unsafe query construction for search.
    """
    db = get_db()

    if request.method == 'POST':
        search_query = request.form.get('q', '').strip()
        return redirect(url_for('archive.control', q=search_query))

    search_query = request.args.get('q', '').strip()
    records = []
    query_error = None

    # Fetch total active records count for status bar
    stats_cursor = db.execute("SELECT COUNT(*) FROM records WHERE status = 'ACTIVE'")
    total_active_records = stats_cursor.fetchone()[0]

    if search_query:
        # Intentionally unsafe query construction for CTF investigation:
        # Legacy search query pattern similar to:
        # SELECT id, title, category FROM records WHERE title LIKE '%INPUT%';
        sql = (
            f"SELECT id, title, category "
            f"FROM records "
            f"WHERE status = 'ACTIVE' AND title LIKE '%{search_query}%' "
            f"ORDER BY id ASC"
        )
        try:
            cursor = db.execute(sql)
            records = cursor.fetchall()
        except sqlite3.Error as e:
            # Resemble legacy database error without disclosing CTF / SQLi keywords
            query_error = f"sqlite3.OperationalError: {str(e)}"
            records = []
    else:
        # Default listing of active archive records
        sql = (
            "SELECT id, title, category "
            "FROM records "
            "WHERE status = 'ACTIVE' "
            "ORDER BY id ASC "
            "LIMIT 50"
        )
        cursor = db.execute(sql)
        records = cursor.fetchall()

    return render_template(
        'control.html',
        records=records,
        query=search_query,
        query_error=query_error,
        total_records=total_active_records,
        result_count=len(records)
    )


@archive_bp.route('/records/<record_id>', methods=['GET'])
@login_required
def record_detail(record_id):
    """View detailed record metadata and associated notes.
    Protected and non-vulnerable endpoint using parameterized query.
    """
    db = get_db()

    # Parameterized query - NOT vulnerable
    record = db.execute(
        "SELECT id, title, category, status, created_at FROM records WHERE id = ?",
        (record_id,)
    ).fetchone()

    if not record:
        return render_template('record_detail.html', record=None, record_id=record_id), 404

    # Associated archive metadata if present
    archive_info = db.execute(
        "SELECT archive_id, classification, archived_at FROM archive WHERE record_id = ?",
        (record_id,)
    ).fetchone()

    # Associated incident notes if present
    notes = db.execute(
        "SELECT note_id, author, content, created_at FROM incident_notes WHERE record_id = ? ORDER BY created_at ASC",
        (record_id,)
    ).fetchall()

    return render_template(
        'record_detail.html',
        record=record,
        archive_info=archive_info,
        notes=notes
    )


@archive_bp.route('/archive', methods=['GET'])
@login_required
def archive_catalog():
    """Classified archive catalog overview.
    Protected and non-vulnerable endpoint using parameterized query.
    """
    db = get_db()

    # Parameterized query - NOT vulnerable
    items = db.execute(
        """
        SELECT a.archive_id, a.record_id, a.classification, a.archived_at, r.title, r.category
        FROM archive a
        JOIN records r ON a.record_id = r.id
        WHERE r.status != 'PURGED'
        ORDER BY a.archived_at DESC
        """
    ).fetchall()

    return render_template('archive_catalog.html', items=items)


@archive_bp.route('/system-events', methods=['GET'])
@login_required
def system_events():
    """Operational audit log and system events viewer.
    Protected and non-vulnerable endpoint using parameterized query.
    """
    db = get_db()

    # Parameterized query - NOT vulnerable
    events = db.execute(
        """
        SELECT event_id, event_type, reference, timestamp, details
        FROM system_events
        WHERE event_type != 'RECORD_PURGE'
        ORDER BY timestamp DESC
        LIMIT 50
        """
    ).fetchall()

    return render_template('system_events.html', events=events)


@archive_bp.route('/export', methods=['GET', 'POST'])
@login_required
def export_manifest():
    """Retrieve archive export / dispatch container by reference.
    Intentionally contains a second SQL injection vulnerability with quoted equality context:
    WHERE reference = 'INPUT'
    """
    db = get_db()

    if request.method == 'POST':
        ref = request.form.get('reference', '').strip()
        return redirect(url_for('archive.export_manifest', reference=ref))

    reference = request.args.get('reference', '').strip()

    if not reference:
        return render_template('export.html', export_data=None, reference='', error=None)

    # Intentionally unsafe query construction with quoted equality context:
    # Different from the LIKE '%INPUT%' search context in /control
    sql = (
        f"SELECT export_id, reference, payload, created_at "
        f"FROM exports "
        f"WHERE reference = '{reference}'"
    )

    export_data = None
    error = None

    try:
        cursor = db.execute(sql)
        export_data = cursor.fetchone()
        if not export_data:
            error = "No export found"
    except sqlite3.Error as e:
        # Realistic database error without disclosing SQL injection hints
        error = f"sqlite3.OperationalError: {str(e)}"
        export_data = None

    return render_template(
        'export.html',
        export_data=export_data,
        reference=reference,
        error=error
    )


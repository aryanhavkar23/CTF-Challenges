import os
from flask import Flask, request, render_template, render_template_string, g

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
TEMPLATES_DIR = os.path.join(BASE_DIR, 'templates')
STATIC_DIR = os.path.join(BASE_DIR, 'static')

app = Flask(
    __name__,
    template_folder=TEMPLATES_DIR,
    static_folder=STATIC_DIR
)
app.config['SECRET_KEY'] = 'echo_null_node07_session_key'

# Intended context clue (Base64 encoded: "The old node still accepts /archive/status")
ARCHIVE_NOTE = "VGhlIG9sZCBub2RlIHN0aWxsIGFjY2VwdHMgL2FyY2hpdmUvc3RhdHVz"
app.config['archive_note'] = ARCHIVE_NOTE

# Final challenge flag strictly isolated to the recovered sector route
FLAG = "OWASP{echoes_survive_the_shutdown}"


@app.before_request
def setup_context():
    g.archive_note = ARCHIVE_NOTE


@app.route('/')
def index():
    return render_template('terminal.html')


@app.route('/transmit', methods=['POST'])
def transmit():
    user_message = request.form.get('message', '')

    # Load transmission template and embed the user payload directly
    transmission_template_path = os.path.join(TEMPLATES_DIR, 'transmission.html')
    with open(transmission_template_path, 'r', encoding='utf-8') as f:
        template_raw = f.read()

    # Vulnerable SSTI vector: injecting raw user_message into the Jinja template string
    vulnerable_template = template_raw.replace('__MESSAGE_PAYLOAD__', user_message)

    try:
        rendered = render_template_string(
            vulnerable_template,
            archive_note=ARCHIVE_NOTE
        )
        return rendered
    except Exception:
        # Gracefully handle parser or evaluation errors without exposing tracebacks
        error_fallback = template_raw.replace(
            '__MESSAGE_PAYLOAD__',
            '[PARSER FAULT: Malformed expression syntax or invalid stream token]'
        ).replace(
            'TRANSMISSION ACCEPTED',
            'TRANSMISSION REJECTED'
        ).replace(
            'accepted',
            'rejected'
        )
        return render_template_string(error_fallback, archive_note=ARCHIVE_NOTE)


@app.route('/archive/status')
def archive_status():
    return render_template('status.html')


@app.route('/archive/mirror')
def archive_mirror():
    sector = request.args.get('sector', '').strip()
    if sector == '3':
        return render_template('archive.html', recovered=True, flag=FLAG)
    return render_template('archive.html', recovered=False)


@app.errorhandler(404)
def not_found(e):
    return """<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <title>404 NOT FOUND — ARCHIVE NODE 07</title>
    <link rel="stylesheet" href="/static/style.css">
</head>
<body>
    <div class="terminal-wrapper">
        <main class="terminal-container">
            <div class="ascii-divider">============================================================</div>
            <h1 class="node-title">ENDPOINT NOT FOUND</h1>
            <div class="node-status error">STATUS: 404_ROUTE_UNKNOWN</div>
            <div class="ascii-divider">============================================================</div>
            <div class="system-panel error-border">
                <p>The requested route does not exist on Archive Node 07.</p>
            </div>
            <div class="action-row">
                <a href="/" class="terminal-btn">[ &lt; RETURN TO TERMINAL ]</a>
            </div>
        </main>
    </div>
</body>
</html>""", 404


@app.errorhandler(500)
def server_error(e):
    return """<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <title>500 ERROR — ARCHIVE NODE 07</title>
    <link rel="stylesheet" href="/static/style.css">
</head>
<body>
    <div class="terminal-wrapper">
        <main class="terminal-container">
            <div class="ascii-divider">============================================================</div>
            <h1 class="node-title">INTERNAL SYSTEM FAULT</h1>
            <div class="node-status error">STATUS: 500_PROCESSING_EXCEPTION</div>
            <div class="ascii-divider">============================================================</div>
            <div class="system-panel error-border">
                <p>Internal execution stream interrupted. Traceback suppressed.</p>
            </div>
            <div class="action-row">
                <a href="/" class="terminal-btn">[ &lt; RETURN TO TERMINAL ]</a>
            </div>
        </main>
    </div>
</body>
</html>""", 500


if __name__ == '__main__':
    app.run(host='127.0.0.1', port=5000, debug=False)

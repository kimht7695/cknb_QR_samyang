import base64
import io
import os
import secrets
import sqlite3
from datetime import datetime
from urllib.parse import urlparse

import qrcode
from flask import Flask, abort, g, redirect, render_template, request, url_for

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, 'qr_demo.db')

app = Flask(__name__)
app.config['SECRET_KEY'] = os.getenv('SECRET_KEY', 'demo-secret-key')


def get_db():
    if 'db' not in g:
        g.db = sqlite3.connect(DB_PATH)
        g.db.row_factory = sqlite3.Row
    return g.db


@app.teardown_appcontext
def close_db(error=None):
    db = g.pop('db', None)
    if db is not None:
        db.close()


def init_db():
    db = sqlite3.connect(DB_PATH)
    db.executescript(
        """
        CREATE TABLE IF NOT EXISTS qr_codes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT,
            target_url TEXT NOT NULL,
            token TEXT NOT NULL UNIQUE,
            random_param TEXT NOT NULL,
            created_at TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS scan_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            qr_id INTEGER NOT NULL,
            scanned_at TEXT NOT NULL,
            ip_address TEXT,
            user_agent TEXT,
            FOREIGN KEY(qr_id) REFERENCES qr_codes(id)
        );
        """
    )
    db.commit()
    db.close()


def normalize_target_url(value: str) -> str:
    value = (value or '').strip()
    if not value:
        raise ValueError('URL을 입력해 주세요.')
    if not value.startswith(('http://', 'https://')):
        value = 'https://' + value
    parsed = urlparse(value)
    if not parsed.scheme or not parsed.netloc:
        raise ValueError('유효한 URL 형식이 아닙니다.')
    return value


def build_qr_base64(data: str) -> str:
    img = qrcode.make(data)
    buf = io.BytesIO()
    img.save(buf, format='PNG')
    return base64.b64encode(buf.getvalue()).decode('utf-8')


@app.route('/', methods=['GET', 'POST'])
def index():
    db = get_db()
    error = None

    if request.method == 'POST':
        name = (request.form.get('name') or '').strip()
        target_url_raw = request.form.get('target_url') or ''
        try:
            target_url = normalize_target_url(target_url_raw)
            token = secrets.token_urlsafe(12)
            random_param = secrets.token_hex(6)
            db.execute(
                'INSERT INTO qr_codes (name, target_url, token, random_param, created_at) VALUES (?, ?, ?, ?, ?)',
                (name or '시연용 QR', target_url, token, random_param, datetime.utcnow().isoformat())
            )
            db.commit()
            return redirect(url_for('index'))
        except ValueError as exc:
            error = str(exc)

    rows = db.execute(
        """
        SELECT q.*, COUNT(s.id) AS scan_count
        FROM qr_codes q
        LEFT JOIN scan_logs s ON q.id = s.qr_id
        GROUP BY q.id
        ORDER BY q.id DESC
        """
    ).fetchall()

    items = []
    for row in rows:
        scan_url = request.url_root.rstrip('/') + url_for('scan_qr', token=row['token']) + f"?r={row['random_param']}"
        items.append({
            'id': row['id'],
            'name': row['name'],
            'target_url': row['target_url'],
            'token': row['token'],
            'random_param': row['random_param'],
            'scan_count': row['scan_count'],
            'scan_url': scan_url,
            'qr_image': build_qr_base64(scan_url),
        })

    return render_template('index.html', items=items, error=error)


@app.route('/scan/<token>')
def scan_qr(token):
    random_param = (request.args.get('r') or '').strip()
    db = get_db()
    qr = db.execute(
        'SELECT * FROM qr_codes WHERE token = ? AND random_param = ?',
        (token, random_param)
    ).fetchone()

    if not qr:
        abort(404)

    current_count = db.execute('SELECT COUNT(*) AS cnt FROM scan_logs WHERE qr_id = ?', (qr['id'],)).fetchone()['cnt']
    new_count = current_count + 1

    db.execute(
        'INSERT INTO scan_logs (qr_id, scanned_at, ip_address, user_agent) VALUES (?, ?, ?, ?)',
        (
            qr['id'],
            datetime.utcnow().isoformat(),
            request.headers.get('X-Forwarded-For', request.remote_addr),
            request.headers.get('User-Agent')
        )
    )
    db.commit()

    template = 'genuine.html' if current_count == 0 else 'counterfeit.html'
    return render_template(
        template,
        qr=qr,
        scan_count=new_count,
        first_time=(current_count == 0)
    )


@app.route('/history/<token>')
def history(token):
    db = get_db()
    qr = db.execute('SELECT * FROM qr_codes WHERE token = ?', (token,)).fetchone()
    if not qr:
        abort(404)

    logs = db.execute(
        'SELECT * FROM scan_logs WHERE qr_id = ? ORDER BY id DESC',
        (qr['id'],)
    ).fetchall()
    return render_template('history.html', qr=qr, logs=logs)



init_db()


if __name__ == '__main__':
    app.run(host='0.0.0.0', port=int(os.getenv('PORT', '5000')), debug=True)

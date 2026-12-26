import json
import sqlite3
from datetime import datetime, timezone

from .config import DATABASE_PATH


def now_iso():
    return datetime.now(timezone.utc).isoformat()


def connect():
    DATABASE_PATH.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(DATABASE_PATH, timeout=30)
    connection.row_factory = sqlite3.Row
    connection.execute('PRAGMA journal_mode=WAL')
    connection.execute('PRAGMA foreign_keys=ON')
    return connection


def initialize():
    with connect() as connection:
        connection.execute('''
            CREATE TABLE IF NOT EXISTS jobs (
                id TEXT PRIMARY KEY,
                url TEXT NOT NULL,
                platform TEXT NOT NULL,
                format TEXT NOT NULL,
                resolution TEXT,
                download_directory TEXT,
                status TEXT NOT NULL,
                progress_json TEXT NOT NULL,
                result_path TEXT,
                error TEXT,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL,
                finished_at TEXT,
                expires_at TEXT
            )
        ''')
        columns = {row['name'] for row in connection.execute('PRAGMA table_info(jobs)')}
        if 'resolution' not in columns:
            connection.execute('ALTER TABLE jobs ADD COLUMN resolution TEXT')
        if 'download_directory' not in columns:
            connection.execute('ALTER TABLE jobs ADD COLUMN download_directory TEXT')
        connection.execute('CREATE TABLE IF NOT EXISTS settings (key TEXT PRIMARY KEY, value TEXT NOT NULL)')
        connection.execute('CREATE INDEX IF NOT EXISTS jobs_created_at_idx ON jobs(created_at DESC)')
        connection.execute(
            "UPDATE jobs SET status = 'interrupted', error = 'Backend restarted while job was active.', updated_at = ? "
            "WHERE status IN ('queued', 'running', 'cancelling')",
            (now_iso(),),
        )


def get_setting(key):
    with connect() as connection:
        row = connection.execute('SELECT value FROM settings WHERE key = ?', (key,)).fetchone()
    return row['value'] if row else None


def set_setting(key, value):
    with connect() as connection:
        connection.execute(
            'INSERT INTO settings (key, value) VALUES (?, ?) '
            'ON CONFLICT(key) DO UPDATE SET value = excluded.value',
            (key, value),
        )


def create_job(job):
    with connect() as connection:
        connection.execute(
            '''INSERT INTO jobs (
                id, url, platform, format, resolution, download_directory, status, progress_json, created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)''',
            (
                job['id'], job['url'], job['platform'], job['format'], job.get('resolution'),
                job.get('download_directory'), job['status'],
                json.dumps(job['progress']), job['created_at'], job['updated_at'],
            ),
        )


def update_job(job_id, **values):
    if 'progress' in values:
        values['progress_json'] = json.dumps(values.pop('progress'))
    values['updated_at'] = now_iso()
    columns = ', '.join(f'{name} = ?' for name in values)
    with connect() as connection:
        connection.execute(
            f'UPDATE jobs SET {columns} WHERE id = ?',
            (*values.values(), job_id),
        )


def get_job(job_id):
    with connect() as connection:
        row = connection.execute('SELECT * FROM jobs WHERE id = ?', (job_id,)).fetchone()
    return dict(row) if row else None


def list_jobs(limit=100):
    with connect() as connection:
        rows = connection.execute(
            'SELECT * FROM jobs ORDER BY created_at DESC LIMIT ?', (limit,)
        ).fetchall()
    return [dict(row) for row in rows]


def clear_terminal_jobs():
    with connect() as connection:
        cursor = connection.execute(
            "DELETE FROM jobs WHERE status IN ('completed', 'failed', 'interrupted')"
        )
    return cursor.rowcount


def decode_job(row):
    row['progress'] = json.loads(row.pop('progress_json'))
    return row

import asyncio
import json
import logging
import os
import signal
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import urlsplit

from . import database
from .config import DOWNLOAD_DIR, MAX_CONCURRENT_JOBS, MAX_URL_LENGTH, RESULT_RETENTION_DAYS

logger = logging.getLogger(__name__)

PLATFORM_HOSTS = {
    'YouTube': {'youtube.com', 'www.youtube.com', 'm.youtube.com', 'youtu.be', 'youtube-nocookie.com', 'www.youtube-nocookie.com'},
    'Instagram': {'instagram.com', 'www.instagram.com'},
    'Facebook': {'facebook.com', 'www.facebook.com', 'm.facebook.com', 'fb.watch'},
    'TikTok': {'tiktok.com', 'www.tiktok.com', 'm.tiktok.com', 'vm.tiktok.com', 'vt.tiktok.com'},
}
ACTIVE_PROCESSES = {}
JOB_TASKS = {}
JOB_SEMAPHORE = asyncio.Semaphore(MAX_CONCURRENT_JOBS)


def validate_url(url, platform):
    if len(url) > MAX_URL_LENGTH:
        raise ValueError('URL is too long.')
    try:
        parsed = urlsplit(url)
        hostname = (parsed.hostname or '').lower().rstrip('.')
        parsed.port
    except ValueError as error:
        raise ValueError('URL is invalid.') from error
    if parsed.scheme not in {'http', 'https'} or not hostname or parsed.username or parsed.password:
        raise ValueError('Use a public HTTP or HTTPS platform URL.')
    if hostname not in PLATFORM_HOSTS[platform]:
        raise ValueError(f'URL host is not supported for {platform}.')
    return url


def serialize(row):
    row = database.decode_job(row)
    row['result_available'] = bool(row.get('result_path') and Path(row['result_path']).is_file())
    row.pop('result_path', None)
    return row


def create_job(url, platform, media_format, resolution=None):
    validate_url(url, platform)
    job_id = str(uuid.uuid4())
    timestamp = database.now_iso()
    database.create_job({
        'id': job_id,
        'url': url,
        'platform': platform,
        'format': media_format,
        'resolution': resolution if media_format == 'mp4' else None,
        'status': 'queued',
        'progress': {'stage': 'queued', 'message': 'Waiting for a download worker.', 'downloaded_bytes': 0},
        'created_at': timestamp,
        'updated_at': timestamp,
    })
    JOB_TASKS[job_id] = asyncio.create_task(run_job(job_id))
    logger.info('Download job queued id=%s platform=%s format=%s', job_id, platform, media_format)
    return serialize(database.get_job(job_id))


async def run_job(job_id):
    process = None
    try:
        async with JOB_SEMAPHORE:
            row = database.get_job(job_id)
            if not row or row['status'] == 'cancelling':
                return
            DOWNLOAD_DIR.mkdir(parents=True, exist_ok=True)
            template = str(DOWNLOAD_DIR.resolve() / f'{job_id}.%(ext)s')
            command = ['yt-dlp', '--ignore-config', '--no-warnings', '--newline', '--retries', '3',
                       '--fragment-retries', '3', '--progress-template', 'download:PS_PROGRESS %(progress)j',
                       '--no-playlist', '--restrict-filenames']
            if row['format'] == 'mp3':
                command += ['--extract-audio', '--audio-format', 'mp3', '--audio-quality', '192K']
            else:
                if row['resolution'] == 'native':
                    format_selector = 'bestvideo*+bestaudio/best'
                else:
                    height = row['resolution']
                    format_selector = (
                        f'bestvideo[height<={height}]+bestaudio/'
                        f'best[height<={height}]/bestvideo[height<={height}]/best[height<={height}]'
                    )
                command += ['--format', format_selector, '--merge-output-format', 'mp4']
            command += ['--output', template, '--', row['url']]

            database.update_job(job_id, status='running', progress={
                'stage': 'starting', 'message': 'Starting media extraction.', 'downloaded_bytes': 0,
            })
            logger.info('Download job started id=%s platform=%s format=%s', job_id, row['platform'], row['format'])
            process = await asyncio.create_subprocess_exec(
                *command, stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.STDOUT,
                start_new_session=True,
            )
            ACTIVE_PROCESSES[job_id] = process
            output_task = asyncio.create_task(read_stdout(job_id, process.stdout))
            return_code = await process.wait()
            diagnostics = await output_task
            ACTIVE_PROCESSES.pop(job_id, None)

            current = database.get_job(job_id)
            if current and current['status'] == 'cancelling':
                cleanup_job_files(DOWNLOAD_DIR, job_id)
                database.update_job(job_id, status='interrupted', error='Cancelled by user.', finished_at=database.now_iso())
                logger.info('Download job interrupted id=%s', job_id)
                return
            if return_code != 0:
                error_detail = extract_download_error(diagnostics)
                raise RuntimeError(error_detail or f'yt-dlp exited with code {return_code}.')

            result_path = find_result(DOWNLOAD_DIR, job_id, row['format'])
            if not result_path:
                raise RuntimeError('Download completed but no output file was found.')
            now = datetime.now(timezone.utc)
            database.update_job(
                job_id, status='completed',
                progress={'stage': 'completed', 'message': 'Download is ready.', 'downloaded_bytes': result_path.stat().st_size},
                result_path=str(result_path), finished_at=now.isoformat(),
                expires_at=(now + timedelta(days=RESULT_RETENTION_DAYS)).isoformat(), error=None,
            )
            logger.info('Download job completed id=%s bytes=%s', job_id, result_path.stat().st_size)
    except asyncio.CancelledError:
        process = ACTIVE_PROCESSES.get(job_id)
        if process and process.returncode is None:
            terminate_process(process)
            await process.wait()
        cleanup_job_files(DOWNLOAD_DIR, job_id)
        database.update_job(job_id, status='interrupted', error='Cancelled by user.', finished_at=database.now_iso())
        logger.info('Download job interrupted id=%s', job_id)
        raise
    except Exception as error:
        ACTIVE_PROCESSES.pop(job_id, None)
        cleanup_job_files(DOWNLOAD_DIR, job_id)
        message = str(error).strip() or type(error).__name__
        database.update_job(job_id, status='failed', progress={'stage': 'failed', 'message': 'Download failed.'},
                            error=message[:2000], finished_at=database.now_iso())
        logger.exception('Download job failed id=%s error=%s', job_id, message[:500])
    finally:
        JOB_TASKS.pop(job_id, None)


def cleanup_job_files(output_dir, job_id):
    for path in output_dir.glob(f'{job_id}.*'):
        if path.is_file():
            try:
                path.unlink()
            except OSError:
                logger.warning('Could not remove partial output id=%s file=%s', job_id, path.name)


def find_result(output_dir, job_id, media_format):
    expected = output_dir / f'{job_id}.{media_format}'
    if expected.is_file():
        return expected
    matches = [path for path in output_dir.glob(f'{job_id}.*') if path.is_file() and path.suffix.lower() in {'.mp4', '.mp3'}]
    return matches[0] if len(matches) == 1 else None


def extract_download_error(diagnostics):
    lines = [line.strip() for line in diagnostics.splitlines() if line.strip()]
    errors = [line for line in lines if line.startswith('ERROR:')]
    return errors[-1] if errors else (lines[-1] if lines else '')


def parse_progress_line(line):
    prefix = 'PS_PROGRESS '
    if not line.startswith(prefix):
        return None
    try:
        data = json.loads(line[len(prefix):])
    except json.JSONDecodeError:
        return None
    total = data.get('total_bytes') or data.get('total_bytes_estimate')
    return {
        'stage': data.get('status', 'downloading'),
        'message': 'Downloading media.' if data.get('status') == 'downloading' else 'Processing media.',
        'downloaded_bytes': data.get('downloaded_bytes', 0),
        'total_bytes': total,
        'speed_bytes_per_second': data.get('speed'),
        'eta_seconds': data.get('eta'),
        'filename': Path(data['filename']).name if data.get('filename') else None,
    }


async def read_stdout(job_id, stream):
    diagnostics = []
    while line := await stream.readline():
        text = line.decode(errors='replace').strip()
        progress = parse_progress_line(text)
        if progress:
            database.update_job(job_id, progress=progress)
            continue
        if text:
            diagnostics.append(text)
            if len(diagnostics) > 80:
                diagnostics.pop(0)
    return '\n'.join(diagnostics)[-4000:]


def terminate_process(process):
    if process.returncode is None:
        try:
            os.killpg(process.pid, signal.SIGTERM)
        except ProcessLookupError:
            pass


def cancel_job(job_id):
    row = database.get_job(job_id)
    if not row:
        return None
    if row['status'] not in {'queued', 'running'}:
        return serialize(row)
    database.update_job(job_id, status='cancelling', progress={
        'stage': 'cancelling', 'message': 'Stopping download process.',
    })
    process = ACTIVE_PROCESSES.get(job_id)
    if process:
        terminate_process(process)
    else:
        task = JOB_TASKS.get(job_id)
        if task:
            task.cancel()
    return serialize(database.get_job(job_id))


def cleanup_expired_results():
    now = datetime.now(timezone.utc)
    with database.connect() as connection:
        rows = connection.execute(
            "SELECT id, result_path FROM jobs WHERE status = 'completed' AND expires_at IS NOT NULL AND expires_at <= ?",
            (now.isoformat(),),
        ).fetchall()
        for row in rows:
            path = Path(row['result_path']) if row['result_path'] else None
            if path and path.is_file():
                try:
                    if path.resolve().is_relative_to(DOWNLOAD_DIR.resolve()):
                        path.unlink()
                except OSError:
                    pass
            connection.execute('UPDATE jobs SET result_path = NULL, updated_at = ? WHERE id = ?',
                               (now.isoformat(), row['id']))


def get_job(job_id):
    row = database.get_job(job_id)
    return serialize(row) if row else None


def list_jobs(limit):
    return [serialize(row) for row in database.list_jobs(limit)]


def get_result_path(job_id):
    row = database.get_job(job_id)
    if not row or row['status'] != 'completed' or not row['result_path']:
        return None
    path = Path(row['result_path']).resolve()
    if not path.is_relative_to(DOWNLOAD_DIR.resolve()) or not path.is_file():
        return None
    if row['expires_at'] and datetime.fromisoformat(row['expires_at']) <= datetime.now(timezone.utc):
        return None
    return path

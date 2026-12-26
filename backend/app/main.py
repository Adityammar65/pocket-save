import asyncio
import logging
from contextlib import asynccontextmanager, suppress
from importlib.metadata import PackageNotFoundError, version

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from . import database, jobs
from .api import router
from .logging_config import configure_logging
from .config import DEFAULT_DOWNLOAD_DIR

logger = logging.getLogger(__name__)


async def cleanup_loop():
    while True:
        jobs.cleanup_expired_results()
        await asyncio.sleep(3600)


@asynccontextmanager
async def lifespan(app):
    configure_logging()
    logger.info('Backend startup')
    try:
        logger.info('yt-dlp version=%s', version('yt-dlp'))
    except PackageNotFoundError:
        logger.exception('yt-dlp package metadata unavailable')
    database.initialize()
    stored_download_directory = database.get_setting('download_directory')
    if stored_download_directory:
        try:
            jobs.apply_download_directory(jobs.validate_download_directory(stored_download_directory))
        except (OSError, ValueError):
            logger.exception('Stored download directory is invalid; using configured default')
            database.set_setting('download_directory', str(DEFAULT_DOWNLOAD_DIR))
            jobs.apply_download_directory(DEFAULT_DOWNLOAD_DIR)
    jobs.cleanup_expired_results()
    cleanup_task = asyncio.create_task(cleanup_loop())
    try:
        yield
    finally:
        cleanup_task.cancel()
    with suppress(asyncio.CancelledError):
        await cleanup_task
    logger.info('Backend shutdown')


app = FastAPI(title='Pocket Save API', lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=['http://localhost:14000', 'http://127.0.0.1:14000'],
    allow_methods=['GET', 'POST'],
    allow_headers=['Content-Type'],
)
app.include_router(router)


@app.get('/health')
def health():
    return {'status': 'ok'}

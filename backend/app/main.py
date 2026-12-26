import asyncio
import logging
from contextlib import asynccontextmanager, suppress
from importlib.metadata import PackageNotFoundError, version

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from . import database, jobs
from .api import router
from .logging_config import configure_logging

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

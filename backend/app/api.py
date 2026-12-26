import logging
from pathlib import Path

from fastapi import APIRouter, HTTPException, Query
from fastapi.responses import FileResponse

from . import jobs
from .config import LOG_PATH, MAX_LOG_LINES
from .database import clear_terminal_jobs
from .schemas import CreateJobRequest, DownloadDirectoryRequest, JobResponse

router = APIRouter(prefix='/api')
logger = logging.getLogger(__name__)


@router.post('/jobs', response_model=JobResponse, status_code=202)
async def create_job(payload: CreateJobRequest):
    try:
        job = jobs.create_job(payload.url, payload.platform, payload.format, payload.resolution)
        logger.info('Download job accepted id=%s platform=%s format=%s', job['id'], payload.platform, payload.format)
        return job
    except ValueError as error:
        logger.warning('Download job rejected platform=%s reason=%s', payload.platform, str(error))
        raise HTTPException(status_code=422, detail=str(error)) from error
    except Exception:
        logger.exception('Download job creation failed platform=%s', payload.platform)
        raise


@router.get('/jobs', response_model=list[JobResponse])
def list_jobs(limit: int = Query(default=100, ge=1, le=200)):
    return jobs.list_jobs(limit)


@router.get('/jobs/{job_id}', response_model=JobResponse)
def get_job(job_id: str):
    job = jobs.get_job(job_id)
    if not job:
        raise HTTPException(status_code=404, detail='Job not found.')
    return job


@router.post('/jobs/{job_id}/cancel', response_model=JobResponse)
async def cancel_job(job_id: str):
    job = jobs.cancel_job(job_id)
    if not job:
        raise HTTPException(status_code=404, detail='Job not found.')
    logger.info('Download cancellation requested id=%s status=%s', job_id, job['status'])
    return job


@router.get('/jobs/{job_id}/result')
def get_result(job_id: str):
    path = jobs.get_result_path(job_id)
    if not path:
        raise HTTPException(status_code=404, detail='Download result is unavailable or expired.')
    return FileResponse(path, filename=path.name, media_type='application/octet-stream')


@router.delete('/jobs/history')
def clear_history():
    deleted = clear_terminal_jobs()
    logger.info('Terminal download history cleared count=%s', deleted)
    return {'deleted': deleted}


@router.get('/logs')
def get_logs(limit: int = Query(default=200, ge=1, le=MAX_LOG_LINES)):
    try:
        with LOG_PATH.open('r', encoding='utf-8', errors='replace') as log_file:
            lines = log_file.readlines()[-limit:]
    except FileNotFoundError:
        lines = []
    except OSError:
        logger.exception('Could not read application log')
        raise HTTPException(status_code=500, detail='Could not read application log.')
    return {'lines': [line.rstrip('\n') for line in lines], 'limit': limit}


@router.get('/settings')
def get_settings():
    return {'download_directory': str(jobs.get_download_directory())}


@router.put('/settings')
def update_settings(payload: DownloadDirectoryRequest):
    try:
        directory = jobs.apply_download_directory(jobs.validate_download_directory(payload.download_directory))
    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error
    except OSError as error:
        logger.exception('Could not create download directory')
        raise HTTPException(status_code=422, detail='Download directory cannot be created or accessed.') from error
    logger.info('Download directory updated path=%s', directory)
    return {'download_directory': str(directory)}


@router.delete('/logs')
def clear_logs():
    try:
        with LOG_PATH.open('w', encoding='utf-8'):
            pass
    except OSError as error:
        logger.exception('Could not clear application log')
        raise HTTPException(status_code=500, detail='Could not clear application log.') from error
    logger.info('Application log cleared')
    return {'cleared': True}


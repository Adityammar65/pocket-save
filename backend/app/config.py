import os
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = Path(os.getenv('POCKET_SAVE_DATA_DIR', PROJECT_ROOT / 'data')).expanduser()
DEFAULT_DOWNLOAD_DIR = Path(os.getenv('POCKET_SAVE_DOWNLOAD_DIR', PROJECT_ROOT / 'downloads')).expanduser().resolve()
DOWNLOAD_DIR = DEFAULT_DOWNLOAD_DIR
DATABASE_PATH = DATA_DIR / 'pocket-save.sqlite3'
LOG_PATH = Path(os.getenv('POCKET_SAVE_LOG_PATH', PROJECT_ROOT / 'pocket-save.log')).expanduser()
RESULT_RETENTION_DAYS = int(os.getenv('POCKET_SAVE_RETENTION_DAYS', '7'))
MAX_CONCURRENT_JOBS = int(os.getenv('POCKET_SAVE_MAX_CONCURRENT_JOBS', '2'))
MAX_URL_LENGTH = 4096
MAX_LOG_LINES = 500

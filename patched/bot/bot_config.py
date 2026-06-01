from pathlib import Path
from decouple import Config, RepositoryEnv, Csv

ROOT_DIR = Path(__file__).resolve().parent.parent
ENV_PATH = ROOT_DIR / 'backend' / '.env'
if ENV_PATH.exists():
    config = Config(RepositoryEnv(str(ENV_PATH)))
else:
    from decouple import AutoConfig
    config = AutoConfig(search_path=ROOT_DIR)

BOT_TOKEN = config('TELEGRAM_BOT_TOKEN', default='')
ADMIN_IDS = [int(x) for x in config('TELEGRAM_ADMIN_IDS', default='', cast=Csv()) if str(x).strip().isdigit()]
WEB_PANEL_URL = config('WEB_PANEL_URL', default='')

REDIS_URL = config('REDIS_URL', default='redis://127.0.0.1:6379/3')

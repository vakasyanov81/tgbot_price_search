import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()


BASE_DIR = Path(__file__).resolve().parent
# systemd выставляет INVOCATION_ID только процессам своих юнитов: по нему бот понимает,
# чем перезапускаться — `systemctl --user restart` или через `just` (запуск nohup из justfile).
UNDER_SYSTEMD = bool(os.getenv('INVOCATION_ID'))
# Состояние бота между перезапусками: выбранный прайс для поиска и т.п.
STATE_FILE = BASE_DIR / 'bot_state.pickle'
TELEGRAM_BOT_TOKEN = os.getenv('TELEGRAM_BOT_TOKEN', '')
ALLOW_USER_LIST = os.getenv('ALLOW_USER_LIST', '')
ADMIN_USER_LIST = os.getenv('ADMIN_USER_LIST', '')

import os
from pathlib import Path
BASE_DIR = Path(__file__).resolve().parent
DATABASE = os.environ.get('COURIER_DATABASE', str(BASE_DIR / 'database' / 'courier.db'))
SECRET_KEY = os.environ.get('COURIER_SECRET_KEY', 'local-development-change-me')

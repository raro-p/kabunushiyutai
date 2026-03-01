import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
INSTANCE_DIR = BASE_DIR / 'instance'
INSTANCE_DIR.mkdir(exist_ok=True)

class Config:
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'dev-secret-key-change-in-production'
    SQLALCHEMY_DATABASE_URI = os.environ.get('DATABASE_URL') or \
        f'sqlite:///{INSTANCE_DIR / "kabunushiyutai.db"}'
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    # robots.txt チェックをスキップ（デフォルトTrue=スキップ。0/falseで厳格にチェック）
    SKIP_ROBOTS_CHECK = os.environ.get('SKIP_ROBOTS_CHECK', '1').lower() not in ('0', 'false', 'no')

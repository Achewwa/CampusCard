import os

class Config:
    SECRET_KEY = os.getenv('SECRET_KEY', '20251221')

    DB_HOST = os.getenv('DB_HOST', '127.0.0.1')
    DB_PORT = int(os.getenv('DB_PORT', '3306'))
    DB_USER = os.getenv('DB_USER', 'sys_admin')
    DB_PASSWORD = os.getenv('DB_PASSWORD', 'huangjihao040828')
    DB_NAME = os.getenv('DB_NAME', 'campus_card')

    LOG_DIR = os.getenv('LOG_DIR', 'logs')
    OP_LOG_PATH = os.getenv('OP_LOG_PATH', os.path.join(LOG_DIR, 'user_operation_log.txt'))
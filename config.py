import os

BASE_DIR = os.path.abspath(os.path.dirname(__file__))

# Support read-only serverless filesystems like Vercel
if os.environ.get('VERCEL') or os.environ.get('AWS_LAMBDA_FUNCTION_NAME'):
    DB_PATH = '/tmp/school.db'
    JSON_PATH = '/tmp/admissions.json'
else:
    DB_PATH = os.path.join(BASE_DIR, 'school.db')
    JSON_PATH = os.path.join(BASE_DIR, 'admissions.json')

class Config:
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'sharon_matric_super_secret_key_2026'
    DATABASE = DB_PATH
    JSON_BACKUP = JSON_PATH
    ADMIN_USERNAME = os.environ.get('ADMIN_USERNAME') or 'sampath'
    ADMIN_PASSWORD = os.environ.get('ADMIN_PASSWORD') or 'sharon123'

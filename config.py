import os

# Base directory of the project
BASE_DIR = os.path.abspath(os.path.dirname(__file__))

class Config:
    """Flask application configuration settings."""
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'fashion_tech_garment_tracking_secret_key_2026'

    # SQLite database path
    SQLITE_DATABASE_URI = f'sqlite:///{os.path.join(BASE_DIR, "garment_db.sqlite")}'

    # MySQL Database Settings
    MYSQL_USER = os.environ.get('MYSQL_USER', 'root')
    MYSQL_PASSWORD = os.environ.get('MYSQL_PASSWORD', 'password')
    MYSQL_HOST = os.environ.get('MYSQL_HOST', 'localhost')
    MYSQL_DB = os.environ.get('MYSQL_DB', 'garment_db')
    MYSQL_URI = f'mysql+pymysql://{MYSQL_USER}:{MYSQL_PASSWORD}@{MYSQL_HOST}/{MYSQL_DB}'

    # Select DB URI: Use DATABASE_URL if set, or test if MySQL port 3306 is active, else default to SQLite
    if os.environ.get('DATABASE_URL'):
        SQLALCHEMY_DATABASE_URI = os.environ.get('DATABASE_URL')
    elif os.environ.get('USE_MYSQL', '').lower() in ['1', 'true', 'yes']:
        SQLALCHEMY_DATABASE_URI = MYSQL_URI
    else:
        import socket
        try:
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.settimeout(0.5)
            res = sock.connect_ex((MYSQL_HOST, 3306))
            sock.close()
            if res == 0:
                SQLALCHEMY_DATABASE_URI = MYSQL_URI
            else:
                SQLALCHEMY_DATABASE_URI = SQLITE_DATABASE_URI
        except Exception:
            SQLALCHEMY_DATABASE_URI = SQLITE_DATABASE_URI

    SQLALCHEMY_TRACK_MODIFICATIONS = False

    # Directories for generated files
    QR_CODE_DIR = os.path.join(BASE_DIR, 'qr_codes')
    EXPORTS_DIR = os.path.join(BASE_DIR, 'exports')
    UPLOADS_DIR = os.path.join(BASE_DIR, 'uploads')

    # Department Sequential Flow Setup
    DEPARTMENTS_FLOW = ['Cutting', 'Sewing', 'Checking', 'Finishing', 'Packing']
    
    # Target operation completion time threshold in minutes (for delay warning alerts)
    TARGET_OPERATION_TIME_MINUTES = 60

# Ensure required storage directories exist
for folder in [Config.QR_CODE_DIR, Config.EXPORTS_DIR, Config.UPLOADS_DIR]:
    if not os.path.exists(folder):
        os.makedirs(folder, exist_ok=True)

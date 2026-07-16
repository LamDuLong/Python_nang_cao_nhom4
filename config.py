import os
import pymysql

class Config:
    # Flask configuration
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'credit-dss-secret-key-147258369'
    
    # Database Configuration: Mặc định dùng MySQL (qua PyMySQL). 
    # Nếu không kết nối được hoặc không có cấu hình, hệ thống sẽ tự động dùng SQLite dự phòng.
    DB_USER = os.environ.get('DB_USER', 'root')
    DB_PASSWORD = os.environ.get('DB_PASSWORD', '')
    DB_HOST = os.environ.get('DB_HOST', 'localhost')
    DB_NAME = os.environ.get('DB_NAME', 'credit_dss')
    
    mysql_uri = f"mysql+pymysql://{DB_USER}:{DB_PASSWORD}@{DB_HOST}/{DB_NAME}"
    sqlite_uri = "sqlite:///credit_dss.db"
    
    database_url = os.environ.get('DATABASE_URL')
    
    if database_url:
        # Chuẩn hóa postgres:// thành postgresql:// cho SQLAlchemy
        if database_url.startswith("postgres://"):
            database_url = database_url.replace("postgres://", "postgresql://", 1)
        SQLALCHEMY_DATABASE_URI = database_url
        print(">>> [Database] Su dung CSDL tu DATABASE_URL.")
    else:
        # Tự động kiểm tra kết nối và tạo CSDL MySQL nếu có thể. Nếu không, chuyển sang SQLite.
        try:
            conn = pymysql.connect(
                host=DB_HOST,
                user=DB_USER,
                password=DB_PASSWORD,
                connect_timeout=2
            )
            with conn.cursor() as cursor:
                cursor.execute(f"CREATE DATABASE IF NOT EXISTS {DB_NAME} CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci")
            conn.commit()
            conn.close()
            
            SQLALCHEMY_DATABASE_URI = mysql_uri
            print(">>> [Database] Ket noi MySQL thanh cong. Su dung CSDL MySQL.")
        except Exception as e:
            print(f">>> [Database] Khong the ket noi den MySQL ({e}).")
            print(">>> [Database] Tu dong chuyen sang su dung CSDL SQLite du phong (sqlite:///credit_dss.db)")
            SQLALCHEMY_DATABASE_URI = sqlite_uri
    
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    
    # Flask-Mail Configuration: Cấu hình gửi mail (Python Nâng Cao - Slide 7)
    MAIL_SERVER = os.environ.get('MAIL_SERVER', 'smtp.gmail.com')
    MAIL_PORT = int(os.environ.get('MAIL_PORT', '587'))
    MAIL_USE_TLS = os.environ.get('MAIL_USE_TLS', 'True') == 'True'
    MAIL_USERNAME = os.environ.get('MAIL_USERNAME')  # Thay bằng email thật khi chạy thử
    MAIL_PASSWORD = os.environ.get('MAIL_PASSWORD')  # App Password của Gmail
    MAIL_DEFAULT_SENDER = os.environ.get('MAIL_DEFAULT_SENDER', MAIL_USERNAME)
    
    # Gemini API Configuration for Generative AI
    GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY")
    GEMINI_MODEL = os.environ.get('GEMINI_MODEL', 'gemini-2.5-flash')


from flask import Flask
from config import Config
from app.models import db, User
from flask_mail import Mail
from flask_socketio import SocketIO
import os

mail = Mail()
socketio = SocketIO()

def create_app(config_class=Config):
    app = Flask(__name__)
    app.config.from_object(config_class)
    
    # Đăng ký template filter chuyển đổi tiền tệ VND kiểu Việt Nam
    @app.template_filter('format_vnd')
    def format_vietnamese_money(value_in_millions):
        if value_in_millions is None:
            return ""
        try:
            val = float(value_in_millions)
        except (ValueError, TypeError):
            return str(value_in_millions)
        
        if val >= 1000:
            tys = int(val // 1000)
            trieus = val % 1000
            if trieus == int(trieus):
                trieus = int(trieus)
            if trieus > 0:
                return f"{tys} tỷ {trieus} triệu"
            else:
                return f"{tys} tỷ"
        else:
            if val == int(val):
                val = int(val)
            return f"{val} triệu"
    
    # Khởi tạo database
    db.init_app(app)
    
    # Khởi tạo Flask-Mail
    mail.init_app(app)
    
    # Khởi tạo SocketIO
    socketio.init_app(app, cors_allowed_origins="*")
    
    # Đăng ký các Route
    with app.app_context():
        # Import routes để đăng ký các view
        from app import routes
        
        # Tự động tạo tài khoản Admin demo nếu CSDL trống
        try:
            db.create_all()
            
            # Tự động cập nhật cấu trúc bảng (Migration) để thêm các cột mới nếu chưa tồn tại
            try:
                from sqlalchemy import inspect
                inspector = inspect(db.engine)
                columns = [col['name'] for col in inspector.get_columns('loan_applications')]
                
                # Danh sách các cột mới cần kiểm tra và thêm động
                new_cols = {
                    'loan_purpose': "VARCHAR(50) DEFAULT 'Consumer'",
                    'rejection_reason': "TEXT",
                    'cccd_filename': "VARCHAR(255)",
                    'income_proof_filename': "VARCHAR(255)",
                    'savings_proof_filename': "VARCHAR(255)",
                    'document_verified': "BOOLEAN DEFAULT FALSE",
                    'rating': "INTEGER",
                    'feedback_text': "TEXT",
                    'loan_code': "VARCHAR(50)"
                }
                
                connection = db.engine.connect()
                for col, col_type in new_cols.items():
                    if col not in columns:
                        print(f">>> [Database Migration] Dang tu dong them cot '{col}' vao bang 'loan_applications'...")
                        connection.exec_driver_sql(f"ALTER TABLE loan_applications ADD COLUMN {col} {col_type}")
                        print(f">>> [Database Migration] Da them cot '{col}' thanh cong.")
                connection.close()
            except Exception as migrate_err:
                print(f">>> [Database Migration] Loi khi kiem tra hoac cap nhat bang: {migrate_err}")

            if not User.query.filter_by(username='admin').first():
                admin = User(username='admin', email='admin@smartcredit.com', role='admin')
                admin.set_password('admin123')
                db.session.add(admin)
                db.session.commit()
                print(">>> Đã tự động tạo tài khoản Admin dùng thử: admin / admin123")
        except Exception as e:
            # Ghi log lỗi nếu chưa có CSDL
            print(f"Lưu ý khởi tạo admin: {e}")
            
    return app

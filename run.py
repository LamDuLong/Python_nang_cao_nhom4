from app import create_app, db
import os

app = create_app()

if __name__ == '__main__':
    # Hỗ trợ tự động tạo thư mục database nếu dùng SQLite dự phòng
    with app.app_context():
        try:
            db.create_all()
            print("Đã khởi tạo các bảng cơ sở dữ liệu thành công.")
        except Exception as e:
            print(f"Lưu ý: Không thể kết nối MySQL ({e}).")
            print("Vui lòng đảm bảo MySQL server đang chạy và CSDL 'credit_dss' đã được tạo.")
            print("Bạn cũng có thể tạm đổi SQLALCHEMY_DATABASE_URI trong config.py sang 'sqlite:///credit_dss.db' để chạy offline.")

    from app import socketio
    host = os.environ.get('HOST', '127.0.0.1')
    socketio.run(app, debug=True, host=host, port=5000, allow_unsafe_werkzeug=True)

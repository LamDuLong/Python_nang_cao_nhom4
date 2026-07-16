# Sử dụng Python base image nhẹ và ổn định
FROM python:3.11-slim

# Thiết lập thư mục làm việc trong container
WORKDIR /app

# Cài đặt các gói hệ thống cơ bản cần thiết (build-essential để biên dịch nếu cần)
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

# Sao chép file requirements.txt trước để tận dụng cache của Docker
COPY requirements.txt .

# Cài đặt các thư viện Python
RUN pip install --no-cache-dir -r requirements.txt

# Sao chép toàn bộ mã nguồn của dự án vào container
COPY . .

# Thiết lập các biến môi trường
ENV FLASK_APP=run.py
ENV HOST=0.0.0.0
ENV PYTHONUNBUFFERED=1

# Mở cổng 5000 của container
EXPOSE 5000

# Chạy lệnh huấn luyện mô hình ML (đảm bảo luôn có file pkl) và khởi chạy Flask Web Server
CMD python train_ml.py && python run.py

-- Script khởi tạo Cơ sở dữ liệu MySQL cho Đồ án Smart Credit DSS
-- Bạn có thể chạy script này trong MySQL Workbench hoặc Command Line

-- 1. Tạo Database
CREATE DATABASE IF NOT EXISTS credit_dss CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;

USE credit_dss;

-- Lưu ý: Các bảng sẽ tự động được Flask-SQLAlchemy (db.create_all() trong run.py) tạo ra
-- khi chạy ứng dụng lần đầu tiên. Dưới đây là mô phỏng cấu trúc SQL thuần túy nếu bạn cần xem hoặc nộp báo cáo:

/*
-- Bảng Users
CREATE TABLE IF NOT EXISTS users (
    id INT AUTO_INCREMENT PRIMARY KEY,
    username VARCHAR(100) NOT NULL UNIQUE,
    password_hash VARCHAR(200) NOT NULL,
    email VARCHAR(120) NOT NULL UNIQUE,
    role VARCHAR(20) DEFAULT 'customer' NOT NULL
);

-- Bảng Customer Profiles
CREATE TABLE IF NOT EXISTS customer_profiles (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    full_name VARCHAR(100) NOT NULL,
    monthly_income DOUBLE NOT NULL,
    credit_history INT NOT NULL DEFAULT 1,
    savings_balance DOUBLE NOT NULL,
    age INT NOT NULL,
    employment_status INT NOT NULL,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);

-- Bảng Loan Applications
CREATE TABLE IF NOT EXISTS loan_applications (
    id INT AUTO_INCREMENT PRIMARY KEY,
    profile_id INT NOT NULL,
    requested_amount DOUBLE NOT NULL,
    requested_term INT NOT NULL,
    default_probability DOUBLE,
    approved_limit DOUBLE,
    approved_interest_rate DOUBLE,
    status VARCHAR(20) DEFAULT 'Pending' NOT NULL,
    ai_advisor_text TEXT,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (profile_id) REFERENCES customer_profiles(id) ON DELETE CASCADE
);
*/

-- Kiểm tra xem database đã được thiết lập thành công
SELECT "Database credit_dss setup script completed successfully!" AS Message;

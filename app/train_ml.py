import numpy as np
import pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.ensemble import RandomForestClassifier
import pickle
import os

# 1. Tạo thư mục chứa mô hình nếu chưa có
os.makedirs('models', exist_ok=True)

# 2. Tạo dữ liệu giả lập (Synthetic Data) cho 1000 khách hàng
np.random.seed(42)
n_samples = 1000

# Các đặc trưng:
# monthly_income (triệu VND): 5 -> 100
monthly_income = np.random.uniform(5, 100, n_samples)

# credit_history: 0 (xấu), 1 (tốt)
credit_history = np.random.choice([0, 1], size=n_samples, p=[0.2, 0.8])

# savings_balance (triệu VND): 0 -> 500
savings_balance = np.random.uniform(0, 500, n_samples)

# age: 18 -> 70
age = np.random.randint(18, 70, n_samples)

# employment_status: 0 (Thất nghiệp), 1 (Tự do), 2 (Đã đi làm)
employment_status = np.random.choice([0, 1, 2], size=n_samples, p=[0.1, 0.3, 0.6])

# Định nghĩa hàm tính xác suất nợ xấu thực tế (Ground Truth) để tạo nhãn
# Xác suất nợ xấu cao khi: thu nhập thấp, lịch sử tín dụng xấu, tiết kiệm ít, thất nghiệp.
log_odds = (
    2.0
    - 0.05 * monthly_income 
    - 2.5 * credit_history 
    - 0.01 * savings_balance 
    - 0.02 * (age - 35) 
    - 0.8 * employment_status
)
prob = 1 / (1 + np.exp(-log_odds))
default_status = np.random.binomial(1, prob)

# Tạo DataFrame
df = pd.DataFrame({
    'monthly_income': monthly_income,
    'credit_history': credit_history,
    'savings_balance': savings_balance,
    'age': age,
    'employment_status': employment_status,
    'default_status': default_status
})

print("Phân bổ nhãn nợ xấu (default_status):")
print(df['default_status'].value_counts())

# 3. Chia tập dữ liệu train/test
X = df[['monthly_income', 'credit_history', 'savings_balance', 'age', 'employment_status']]
y = df['default_status']
X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)

# 4. Huấn luyện mô hình Random Forest Classifier
# Chọn Random Forest vì không cần chuẩn hóa (scaling) dữ liệu đầu vào, giúp code triển khai đơn giản hơn.
model = RandomForestClassifier(n_estimators=100, random_state=42, max_depth=6)
model.fit(X_train, y_train)

# Đánh giá sơ bộ
train_acc = model.score(X_train, y_train)
test_acc = model.score(X_test, y_test)
print(f"Độ chính xác tập train: {train_acc:.2%}")
print(f"Độ chính xác tập test: {test_acc:.2%}")

# 5. Lưu mô hình vào file
model_path = os.path.join('models', 'credit_model.pkl')
with open(model_path, 'wb') as f:
    pickle.dump(model, f)

print(f"Đã lưu mô hình thành công tại: {model_path}")

# pyrefly: ignore [missing-import]
import numpy as np
import pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.ensemble import RandomForestClassifier, GradientBoostingClassifier, AdaBoostClassifier
from sklearn.tree import DecisionTreeClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score, roc_auc_score, confusion_matrix
import pickle
import os
import json
import sys

# Thiết lập chế độ UTF-8 cho stdout/stderr để hiển thị tiếng Việt trên Windows console
sys.stdout.reconfigure(encoding='utf-8')

# 1. Tạo thư mục chứa mô hình nếu chưa có
os.makedirs('models', exist_ok=True)

# Đường dẫn đến file dữ liệu thật Kaggle
base_dir = os.path.dirname(os.path.abspath(__file__))
csv_path = os.path.join(base_dir, 'Data', 'data_DA', 'data_DA', 'train.csv')

print(f"Đang kiểm tra tệp dữ liệu thật tại: {csv_path}")

# 2. Xử lý Dữ liệu lai (Hybrid Data Pipeline)
if os.path.exists(csv_path):
    print(">>> Phát hiện tệp dữ liệu Kaggle. Đang tải và áp dụng kỹ thuật Dữ liệu lai (Hybrid Data)...")
    try:
        # Đọc dữ liệu Kaggle
        df_kaggle = pd.read_csv(csv_path)
        
        # Xử lý khuyết thiếu cơ bản của Kaggle
        df_kaggle['MonthlyIncome'] = df_kaggle['MonthlyIncome'].fillna(df_kaggle['MonthlyIncome'].median())
        df_kaggle['NumberOfDependents'] = df_kaggle['NumberOfDependents'].fillna(0)
        
        # Chọn ngẫu nhiên 20,000 dòng để huấn luyện nhanh và hiệu quả
        df_kaggle = df_kaggle.sample(n=min(20000, len(df_kaggle)), random_state=42).reset_index(drop=True)
        
        # Quy đổi và gán các đặc trưng cốt lõi từ dữ liệu thật
        df = pd.DataFrame()
        df['default_status'] = df_kaggle['SeriousDlqin2yrs']
        df['age'] = df_kaggle['age']
        df['number_of_dependents'] = df_kaggle['NumberOfDependents'].astype(int)
        df['active_loans_count'] = df_kaggle['NumberOfOpenCreditLinesAndLoans'].astype(int)
        
        # Quy đổi thu nhập về đơn vị triệu VND (ví dụ: chia tỷ lệ sao cho tập trung từ 5 -> 120 triệu)
        df['monthly_income'] = (df_kaggle['MonthlyIncome'] * 0.02).clip(lower=5.0, upper=150.0)
        
        # Quy đổi tỷ lệ nợ DTI (DebtRatio) và chặn trên
        df['debt_to_income'] = df_kaggle['DebtRatio'].clip(lower=0.0, upper=1.5)
        
        # Tính toán nợ hàng tháng hiện tại = thu nhập * DTI
        df['existing_monthly_debt'] = (df['monthly_income'] * df['debt_to_income']).clip(lower=0.0, upper=30.0)
        
        # Quy đổi tỷ lệ sử dụng thẻ tín dụng từ hệ số sang phần trăm (0% - 100%)
        df['credit_utilization'] = (df_kaggle['RevolvingUtilizationOfUnsecuredLines'] * 100.0).clip(lower=0.0, upper=100.0)
        
        # --- Kỹ thuật tăng cường dữ liệu: Liên kết logic để sinh các biến còn thiếu ---
        np.random.seed(42)
        n_samples = len(df)
        
        # Lịch sử tín dụng CIC: Lấy từ số lần trễ hạn thực tế trong Kaggle
        late_payments = (df_kaggle['NumberOfTimes90DaysLate'] > 0) | \
                        (df_kaggle['NumberOfTime30-59DaysPastDueNotWorse'] > 1) | \
                        (df_kaggle['NumberOfTime60-89DaysPastDueNotWorse'] > 0)
        df['credit_history'] = np.where(late_payments, 0, 1)
        
        # Điểm lịch sử trả nợ (0-100%): Trừ điểm dựa trên số lần trễ hạn thật
        df['payment_history_score'] = 100.0 - (
            df_kaggle['NumberOfTimes90DaysLate'] * 15.0 + 
            df_kaggle['NumberOfTime30-59DaysPastDueNotWorse'] * 5.0 + 
            df_kaggle['NumberOfTime60-89DaysPastDueNotWorse'] * 10.0
        )
        df['payment_history_score'] = df['payment_history_score'].clip(lower=50.0, upper=100.0)
        
        # Số dư tiết kiệm: Tỷ lệ thuận với thu nhập, nhưng khách có nợ xấu (default) sẽ có tiết kiệm rất thấp
        base_savings = df['monthly_income'] * np.random.uniform(0.1, 5.0, size=n_samples)
        df['savings_balance'] = np.where(df['default_status'] == 1, base_savings * 0.2, base_savings)
        
        # Tình trạng việc làm: 0: Thất nghiệp, 1: Tự do, 2: Đã đi làm (dựa trên tuổi & thu nhập)
        job_probs = np.where(df['age'] < 22, 0, 2) # Trẻ dưới 22 đa số chưa đi làm ổn định
        # Tạo mảng ngẫu nhiên việc làm cho các trường hợp chung
        general_jobs = np.random.choice([0, 1, 2], p=[0.05, 0.2, 0.75], size=n_samples)
        df['employment_status'] = np.where(df['age'] < 22, np.random.choice([0, 1], p=[0.5, 0.5], size=n_samples), general_jobs)
        # Thu nhập rất thấp mặc định là thất nghiệp hoặc tự do
        df['employment_status'] = np.where(df['monthly_income'] < 10.0, np.random.choice([0, 1], p=[0.6, 0.4], size=n_samples), df['employment_status'])
        
        # Số tiền vay yêu cầu (Affordability logic): Khách thường vay từ 2 đến 10 lần thu nhập tháng
        df['requested_amount'] = (df['monthly_income'] * np.random.uniform(2, 10, size=n_samples)).clip(lower=10.0, upper=500.0)
        
        # Kỳ hạn vay (Tháng): Chọn ngẫu nhiên trong danh sách chuẩn của DSS
        df['requested_term'] = np.random.choice([3, 6, 12, 24, 36], size=n_samples)
        
        # Trạng thái nhà ở: 0: Thuê, 1: Riêng, 2: Trả góp (Tương quan theo độ tuổi)
        df['housing_status'] = np.where(
            df['age'] < 30, 
            np.random.choice([0, 2], p=[0.8, 0.2], size=n_samples),
            np.where(
                df['age'] > 50, 
                np.random.choice([1, 2], p=[0.7, 0.3], size=n_samples),
                np.random.choice([0, 1, 2], p=[0.3, 0.4, 0.3], size=n_samples)
            )
        )
        
        # Trình độ học vấn: 0: Trung học, 1: Đại học, 2: Sau đại học
        df['education_level'] = np.random.choice([0, 1, 2], p=[0.2, 0.6, 0.2], size=n_samples)

        print(f"Đã xử lý xong dữ liệu lai với {len(df)} mẫu.")
    except Exception as e:
        print(f"Lỗi khi xử lý dữ liệu Kaggle: {e}. Hệ thống tự động chuyển sang luồng giả lập dự phòng.")
        df = None
else:
    print(">>> Không tìm thấy tệp dữ liệu Kaggle tại đường dẫn quy định.")
    df = None

# Luồng dự phòng nếu không có tệp dữ liệu Kaggle hoặc gặp lỗi
if df is None:
    print(">>> Đang sử dụng luồng Giả lập dữ liệu (Synthetic Data) gốc...")
    np.random.seed(42)
    n_samples = 1000
    
    monthly_income = np.random.uniform(5, 100, n_samples)
    savings_balance = np.random.uniform(0, 500, n_samples)
    age = np.random.randint(18, 70, n_samples)
    employment_status = np.random.choice([0, 1, 2], size=n_samples, p=[0.1, 0.3, 0.6])
    credit_history = np.random.choice([0, 1], size=n_samples, p=[0.15, 0.85])
    requested_amount = np.random.uniform(10, 500, n_samples)
    requested_term = np.random.choice([3, 6, 12, 24, 36], size=n_samples)
    existing_monthly_debt = np.random.uniform(0, 30, n_samples)
    credit_utilization = np.random.uniform(0, 100, n_samples)
    payment_history_score = np.random.uniform(50, 100, n_samples)
    number_of_dependents = np.random.randint(0, 6, n_samples)
    active_loans_count = np.random.randint(0, 6, n_samples)
    housing_status = np.random.choice([0, 1, 2], size=n_samples, p=[0.3, 0.5, 0.2])
    education_level = np.random.choice([0, 1, 2], size=n_samples, p=[0.2, 0.6, 0.2])
    
    monthly_new_payment = requested_amount / requested_term
    debt_to_income = (existing_monthly_debt + monthly_new_payment) / monthly_income
    
    log_odds = (
        1.2
        - 0.02 * monthly_income 
        - 2.8 * credit_history 
        - 0.005 * savings_balance 
        - 0.01 * (age - 35) 
        - 0.7 * employment_status
        + 3.0 * debt_to_income
        + 1.5 * (credit_utilization / 100.0)
        - 3.0 * (payment_history_score / 100.0)
        + 0.35 * active_loans_count
        + 0.15 * number_of_dependents
        + 0.4 * np.where(housing_status == 0, 1, 0)
        - 0.25 * education_level
    )
    prob = 1 / (1 + np.exp(-log_odds))
    default_status = np.random.binomial(1, prob)
    
    df = pd.DataFrame({
        'monthly_income': monthly_income,
        'savings_balance': savings_balance,
        'age': age,
        'employment_status': employment_status,
        'credit_history': credit_history,
        'requested_amount': requested_amount,
        'requested_term': requested_term,
        'existing_monthly_debt': existing_monthly_debt,
        'debt_to_income': debt_to_income,
        'credit_utilization': credit_utilization,
        'payment_history_score': payment_history_score,
        'number_of_dependents': number_of_dependents,
        'active_loans_count': active_loans_count,
        'housing_status': housing_status,
        'education_level': education_level,
        'default_status': default_status
    })

print(f"Tổng số mẫu dữ liệu đưa vào huấn luyện: {len(df)}")
print("Phân bổ nhãn nợ xấu (default_status):")
print(df['default_status'].value_counts())
print("-" * 60)

# 3. Chia tập dữ liệu train/test
features_list = [
    'monthly_income', 'savings_balance', 'age', 'employment_status', 'credit_history',
    'requested_amount', 'requested_term', 'existing_monthly_debt', 'debt_to_income',
    'credit_utilization', 'payment_history_score', 'number_of_dependents',
    'active_loans_count', 'housing_status', 'education_level'
]

X = df[features_list]
y = df['default_status']
X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)

# 4. LUỒNG AUTOML THU NHỎ: So sánh nhiều mô hình
models = {
    'Random Forest': RandomForestClassifier(n_estimators=100, max_depth=6, random_state=42),
    'Gradient Boosting': GradientBoostingClassifier(n_estimators=100, max_depth=4, random_state=42),
    'AdaBoost': AdaBoostClassifier(n_estimators=50, random_state=42),
    'Decision Tree': DecisionTreeClassifier(max_depth=5, random_state=42),
    'Logistic Regression': LogisticRegression(max_iter=1000, random_state=42)
}

results = []

print("BẮT ĐẦU HUẤN LUYỆN VÀ SO SÁNH THUẬT TOÁN (AutoML Workflow)...")
print(f"{'Thuật toán':<25}{'Accuracy':<12}{'Precision':<12}{'Recall':<12}{'F1-Score':<12}{'ROC-AUC':<12}")
print("-" * 85)

for name, model in models.items():
    # Huấn luyện mô hình
    model.fit(X_train, y_train)
    
    # Dự đoán trên tập kiểm thử
    y_pred = model.predict(X_test)
    y_prob = model.predict_proba(X_test)[:, 1]
    
    # Tính toán các chỉ số đánh giá (Evaluation Metrics)
    acc = accuracy_score(y_test, y_pred)
    prec = precision_score(y_test, y_pred, zero_division=0)
    rec = recall_score(y_test, y_pred, zero_division=0)
    f1 = f1_score(y_test, y_pred, zero_division=0)
    auc = roc_auc_score(y_test, y_prob)
    
    print(f"{name:<25}{acc:<12.2%}{prec:<12.2%}{rec:<12.2%}{f1:<12.2%}{auc:<12.2%}")
    
    results.append({
        'name': name,
        'model': model,
        'f1': f1,
        'auc': auc,
        'accuracy': acc,
        'precision': prec,
        'recall': rec
    })

print("-" * 85)

# Lưu tệp JSON so sánh hiệu năng các mô hình
comparison_data = []
for r in results:
    comparison_data.append({
        'name': r['name'],
        'accuracy': float(r['accuracy']),
        'precision': float(r['precision']),
        'recall': float(r['recall']),
        'f1': float(r['f1']),
        'auc': float(r['auc'])
    })
comparison_path = os.path.join('models', 'model_comparison.json')
with open(comparison_path, 'w', encoding='utf-8') as f:
    json.dump(comparison_data, f, ensure_ascii=False, indent=4)
print(f"Đã lưu tệp so sánh hiệu năng các mô hình tại: {comparison_path}")

# 5. LỰA CHỌN MÔ HÌNH TỐT NHẤT (Ưu tiên theo F1-Score)
best_model_info = max(results, key=lambda x: x['f1'])
best_name = best_model_info['name']
best_model = best_model_info['model']

print(f"Thuật toán tối ưu được chọn: {best_name} (F1-Score = {best_model_info['f1']:.2%})")

# In Ma trận nhầm lẫn (Confusion Matrix) của mô hình tốt nhất
y_best_pred = best_model.predict(X_test)
cm = confusion_matrix(y_test, y_best_pred)
print("\nMa trận nhầm lẫn (Confusion Matrix) của mô hình tốt nhất:")
print(f"  Thực tế Bình thường (0) | Dự đoán Bình thường: {cm[0][0]:<5} | Dự đoán Nợ xấu: {cm[0][1]}")
print(f"  Thực tế Nợ xấu (1)     | Dự đoán Bình thường: {cm[1][0]:<5} | Dự đoán Nợ xấu: {cm[1][1]}")

# 6. Lưu mô hình tốt nhất kèm thông tin tên đặc trưng để suy luận
model_metadata = {
    'model': best_model,
    'model_name': best_name,
    'features': features_list
}

model_path = os.path.join('models', 'credit_model.pkl')
with open(model_path, 'wb') as f:
    pickle.dump(model_metadata, f)

print(f"\nĐã lưu mô hình tối ưu thành công tại: {model_path}")

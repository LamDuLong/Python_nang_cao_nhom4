import pickle
import os
import json
import numpy as np
import pandas as pd

def load_credit_policy():
    default_policy = {
        'max_risk_threshold': 0.40,
        'max_dti_limit': 0.45,
        'base_rate': 0.085
    }
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    config_path = os.path.join(base_dir, 'instance', 'credit_policy.json')
    if os.path.exists(config_path):
        try:
            with open(config_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
                return {
                    'max_risk_threshold': float(data.get('max_risk_threshold', 40.0)) / 100.0,
                    'max_dti_limit': float(data.get('max_dti_limit', 45.0)) / 100.0,
                    'base_rate': float(data.get('base_rate', 8.5)) / 100.0
                }
        except Exception as e:
            print(f"Error loading credit policy: {e}")
    return default_policy

class CreditDSSEngine:
    def __init__(self, model_path=None):
        if model_path is None:
            # Đường dẫn mặc định đến mô hình
            base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
            model_path = os.path.join(base_dir, 'models', 'credit_model.pkl')
        
        self.model_path = model_path
        self.model = None
        self.model_name = "Unknown"
        self.features_list = []
        self.load_model()

    def load_model(self):
        """Tải mô hình ML đã huấn luyện và metadata."""
        if os.path.exists(self.model_path):
            try:
                with open(self.model_path, 'rb') as f:
                    metadata = pickle.load(f)
                    if isinstance(metadata, dict) and 'model' in metadata:
                        self.model = metadata['model']
                        self.model_name = metadata.get('model_name', 'Unknown')
                        self.features_list = metadata.get('features', [])
                        print(f"Đã tải thành công mô hình {self.model_name} từ: {self.model_path}")
                    else:
                        self.model = metadata
                        self.model_name = "Legacy Model"
                        self.features_list = [
                            'monthly_income', 'credit_history', 'savings_balance', 'age', 'employment_status'
                        ]
                        print("Đã tải thành công mô hình Legacy từ: " + self.model_path)
            except Exception as e:
                print(f"Lỗi khi đọc file mô hình: {e}")
        else:
            print(f"Cảnh báo: Không tìm thấy mô hình tại {self.model_path}. Cần chạy train_ml.py trước.")

    def predict_default_probability(self, monthly_income, savings_balance, age, employment_status, credit_history,
                                   requested_amount, requested_term, existing_monthly_debt, debt_to_income,
                                   credit_utilization, payment_history_score, number_of_dependents,
                                   active_loans_count, housing_status, education_level):
        """
        Mô hình 1 (Predictive): Dự báo xác suất nợ xấu bằng mô hình ML (15 đặc trưng).
        """
        if self.model is None:
            # Dự phòng nếu mô hình chưa được tải (Sử dụng heuristic đơn giản)
            print("Sử dụng Heuristic dự phòng vì mô hình chưa load.")
            score = 0.5
            if credit_history == 1: score -= 0.2
            if monthly_income > 20: score -= 0.1
            if savings_balance > 100: score -= 0.1
            if debt_to_income > 0.45: score += 0.2
            return max(0.05, min(0.95, score))
        
        # Nếu mô hình cũ (legacy 5 đặc trưng), chỉ truyền 5 đặc trưng
        if len(self.features_list) == 5:
            features = [[
                float(monthly_income),
                int(credit_history),
                float(savings_balance),
                int(age),
                int(employment_status)
            ]]
            probabilities = self.model.predict_proba(features)
            return float(probabilities[0][1])
            
        # Tạo DataFrame đúng tên cột để suy luận (tránh các cảnh báo của scikit-learn)
        features_df = pd.DataFrame([[
            float(monthly_income),
            float(savings_balance),
            int(age),
            int(employment_status),
            int(credit_history),
            float(requested_amount),
            int(requested_term),
            float(existing_monthly_debt),
            float(debt_to_income),
            float(credit_utilization),
            float(payment_history_score),
            int(number_of_dependents),
            int(active_loans_count),
            int(housing_status),
            int(education_level)
        ]], columns=[
            'monthly_income', 'savings_balance', 'age', 'employment_status', 'credit_history',
            'requested_amount', 'requested_term', 'existing_monthly_debt', 'debt_to_income',
            'credit_utilization', 'payment_history_score', 'number_of_dependents',
            'active_loans_count', 'housing_status', 'education_level'
        ])
        
        probabilities = self.model.predict_proba(features_df)
        return float(probabilities[0][1])

    def calculate_loan_decision(self, monthly_income, savings_balance, age, employment_status, credit_history,
                                requested_amount, requested_term, existing_monthly_debt, credit_utilization,
                                payment_history_score, number_of_dependents, active_loans_count,
                                housing_status, education_level, loan_purpose='Consumer', vip_discount=0.0):
        """
        Mô hình 2 (Prescriptive): Tối ưu hóa điều kiện vay dựa trên khả năng chi trả (Affordability)
        của khách hàng và phòng ngừa rủi ro nợ xấu.
        """
        # Bước 1: Tính toán đặc trưng dẫn xuất DTI ban đầu
        monthly_new_payment_requested = float(requested_amount) / int(requested_term) if requested_term > 0 else 0
        debt_to_income_requested = (float(existing_monthly_debt) + monthly_new_payment_requested) / float(monthly_income) if monthly_income > 0 else 0
        
        # Bước 2: Tính xác suất nợ xấu từ mô hình Predictive (dựa trên các thông số ban đầu)
        p_default = self.predict_default_probability(
            monthly_income, savings_balance, age, employment_status, credit_history,
            requested_amount, requested_term, existing_monthly_debt, debt_to_income_requested,
            credit_utilization, payment_history_score, number_of_dependents,
            active_loans_count, housing_status, education_level
        )
        
        # Điều chỉnh xác suất nợ xấu dựa trên loại hình mục đích vay (Ý kiến chuyên gia - Cô giảng viên)
        # Bất động sản / Nhà ở (Home) có nguy cơ nợ xấu cao hơn trong bối cảnh thị trường
        if loan_purpose == 'Home':
            p_default = min(0.99, p_default * 1.25)
        elif loan_purpose == 'Business':
            p_default = min(0.99, p_default * 1.10)
        
        # Bước 3: Áp dụng thuật toán tối ưu hóa quyết định (Prescriptive Algorithm)
        policy = load_credit_policy()
        max_dti_limit = policy['max_dti_limit']
        max_risk_threshold = policy['max_risk_threshold']
        
        # 1. Từ chối nếu rủi ro nợ xấu từ mô hình ML vượt ngưỡng cho phép
        if p_default > max_risk_threshold:
            return {
                'status': 'Rejected',
                'default_probability': p_default,
                'approved_limit': 0.0,
                'approved_interest_rate': 0.0,
                'approved_term': 0,
                'reason': f'Xác suất rủi ro nợ xấu ({p_default:.1%}) vượt quá ngưỡng cho phép của ngân hàng ({max_risk_threshold:.1%}).'
            }
            
        # 2. Tính số tiền trả góp tháng tối đa khách hàng có thể chi trả (EMI Max)
        max_affordable_emi = (monthly_income * max_dti_limit) - existing_monthly_debt
        
        # Nếu DTI hiện tại của khách hàng đã vượt quá giới hạn trước khi vay
        if max_affordable_emi <= 0:
            return {
                'status': 'Rejected',
                'default_probability': p_default,
                'approved_limit': 0.0,
                'approved_interest_rate': 0.0,
                'approved_term': 0,
                'reason': f'Tỷ lệ nợ hiện tại quá cao. Khách hàng đã sử dụng hết hạn mức chi trả an toàn ({existing_monthly_debt/monthly_income:.1%} > {max_dti_limit:.0%}).'
            }
            
        # 3. Tính toán lãi suất đề xuất (Risk-based Pricing)
        # Lãi suất cơ bản + Phụ phí rủi ro nợ xấu + Chiết khấu việc làm và lịch sử đóng tiền
        base_rate = policy['base_rate']
        risk_premium = p_default * 0.10
        
        job_adjustment = 0.0
        if employment_status == 2:
            job_adjustment = -0.005 # Giảm 0.5% nếu đi làm ổn định
        elif employment_status == 0:
            job_adjustment = 0.01   # Tăng 1% nếu thất nghiệp
            
        payment_history_adjustment = 0.0
        if payment_history_score > 95.0:
            payment_history_adjustment = -0.005 # Giảm 0.5% nếu lịch sử đóng tiền tốt
            
        approved_interest_rate = base_rate + risk_premium + job_adjustment + payment_history_adjustment - (float(vip_discount) / 100.0)
        approved_interest_rate = max(0.055, min(0.20, approved_interest_rate))
        approved_interest_rate_percent = round(approved_interest_rate * 100, 2)
        
        # 4. Tối ưu hóa điều kiện vay (Hạn mức & Kỳ hạn)
        # TH 1: Khách hàng hoàn toàn có khả năng chi trả khoản vay yêu cầu
        if monthly_new_payment_requested <= max_affordable_emi:
            return {
                'status': 'Approved',
                'default_probability': p_default,
                'approved_limit': round(requested_amount, 2),
                'approved_interest_rate': approved_interest_rate_percent,
                'approved_term': requested_term,
                'reason': 'Hồ sơ đạt yêu cầu rủi ro tối thiểu và nằm trong giới hạn chi trả an toàn.'
            }
            
        # TH 2: Vượt khả năng chi trả. Tiến hành tối ưu hóa (restructure)
        # Thử kéo dài kỳ hạn vay (lên 24 hoặc 36 tháng) để giảm số tiền đóng hàng tháng (EMI)
        possible_terms = [24, 36]
        optimized_term = None
        for term in possible_terms:
            if term > requested_term:
                emi_under_term = requested_amount / term
                if emi_under_term <= max_affordable_emi:
                    optimized_term = term
                    break
                    
        if optimized_term is not None:
            return {
                'status': 'Approved',
                'default_probability': p_default,
                'approved_limit': round(requested_amount, 2),
                'approved_interest_rate': approved_interest_rate_percent,
                'approved_term': optimized_term,
                'reason': f'Khoản vay được duyệt có điều chỉnh kéo dài kỳ hạn lên {optimized_term} tháng để giảm áp lực tài chính hàng tháng phù hợp với thu nhập.'
            }
            
        # TH 3: Kéo dài kỳ hạn lên tối đa (36 tháng) vẫn vượt chi trả.
        # Buộc phải giảm hạn mức vay (Approved Limit) xuống mức tối đa khách hàng có thể trả trong 36 tháng
        optimized_limit = max_affordable_emi * 36
        # Giới hạn hạn mức cho vay tối thiểu là 10 triệu
        if optimized_limit >= 10.0:
            return {
                'status': 'Approved',
                'default_probability': p_default,
                'approved_limit': round(optimized_limit, 2),
                'approved_interest_rate': approved_interest_rate_percent,
                'approved_term': 36,
                'reason': f'Khoản vay yêu cầu vượt quá khả năng chi trả. Hệ thống điều chỉnh giảm hạn mức vay xuống {optimized_limit:.1f} triệu VND và kéo dài kỳ hạn lên 36 tháng để đảm bảo an toàn.'
            }
        else:
            return {
                'status': 'Rejected',
                'default_probability': p_default,
                'approved_limit': 0.0,
                'approved_interest_rate': 0.0,
                'approved_term': 0,
                'reason': 'Khả năng chi trả hàng tháng quá thấp, không đủ điều kiện giải ngân hạn mức tối thiểu (10 triệu VND).'
            }

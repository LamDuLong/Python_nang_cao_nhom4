from flask_sqlalchemy import SQLAlchemy
from datetime import datetime
from werkzeug.security import generate_password_hash, check_password_hash
import random
import string

db = SQLAlchemy()

def generate_loan_code():
    # Định dạng: SC-YYMMDD-XXXX (Ví dụ: SC-260702-A9F3)
    now = datetime.now()
    date_str = now.strftime("%y%m%d")
    random_str = ''.join(random.choices(string.ascii_uppercase + string.digits, k=4))
    return f"SC-{date_str}-{random_str}"


class User(db.Model):
    __tablename__ = 'users'
    
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(100), unique=True, nullable=False)
    password_hash = db.Column(db.String(200), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    role = db.Column(db.String(20), default='customer', nullable=False) # 'customer' hoặc 'admin'
    
    # Quan hệ
    profile = db.relationship('CustomerProfile', backref='user', uselist=False, cascade="all, delete-orphan")

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)


class CustomerProfile(db.Model):
    __tablename__ = 'customer_profiles'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='CASCADE'), nullable=False)
    full_name = db.Column(db.String(100), nullable=False)
    monthly_income = db.Column(db.Float, nullable=False) # triệu VND
    credit_history = db.Column(db.Integer, nullable=False, default=1) # 1: Tốt, 0: Nợ xấu/Xấu
    savings_balance = db.Column(db.Float, nullable=False) # triệu VND
    age = db.Column(db.Integer, nullable=False)
    employment_status = db.Column(db.Integer, nullable=False) # 0: Thất nghiệp, 1: Tự do, 2: Đã đi làm
    
    # Các đặc trưng tín dụng mở rộng mới
    existing_monthly_debt = db.Column(db.Float, nullable=False, default=0.0) # triệu VND
    credit_utilization = db.Column(db.Float, nullable=False, default=0.0)    # % (0 - 100)
    payment_history_score = db.Column(db.Float, nullable=False, default=100.0) # % (0 - 100)
    number_of_dependents = db.Column(db.Integer, nullable=False, default=0)   # số người phụ thuộc
    active_loans_count = db.Column(db.Integer, nullable=False, default=0)     # số khoản vay đang có
    housing_status = db.Column(db.Integer, nullable=False, default=1)         # 0: Thuê, 1: Nhà riêng, 2: Trả góp
    education_level = db.Column(db.Integer, nullable=False, default=1)        # 0: Trung học, 1: Đại học, 2: Sau đại học
    
    # Quan hệ
    applications = db.relationship('LoanApplication', backref='profile', cascade="all, delete-orphan")

    @property
    def employment_status_str(self):
        mapping = {0: "Thất nghiệp", 1: "Tự do", 2: "Đã đi làm"}
        return mapping.get(self.employment_status, "Không rõ")

    @property
    def housing_status_str(self):
        mapping = {0: "Thuê nhà", 1: "Sở hữu riêng", 2: "Đang trả góp"}
        return mapping.get(self.housing_status, "Không rõ")

    @property
    def education_level_str(self):
        mapping = {0: "Trung học", 1: "Đại học", 2: "Sau đại học"}
        return mapping.get(self.education_level, "Không rõ")

    @property
    def vip_tier(self):
        paid_loans_count = 0
        for app in self.applications:
            if app.status == 'Approved' and app.approved_limit:
                total_repaid = sum(log.amount_paid for log in app.repayments)
                if total_repaid >= (app.approved_limit * 1000000):
                    paid_loans_count += 1
        
        savings = self.savings_balance or 0.0
        if savings >= 300.0 and self.credit_history == 1:
            return 'Diamond'
        elif savings >= 150.0 or paid_loans_count >= 2:
            return 'Gold'
        elif savings >= 50.0 or paid_loans_count >= 1:
            return 'Silver'
        else:
            return 'Bronze'

    @property
    def vip_tier_str(self):
        mapping = {
            'Diamond': 'Kim cương',
            'Gold': 'Vàng',
            'Silver': 'Bạc',
            'Bronze': 'Đồng'
        }
        return mapping.get(self.vip_tier, 'Đồng')

    @property
    def vip_discount(self):
        mapping = {
            'Diamond': 1.2,
            'Gold': 0.7,
            'Silver': 0.3,
            'Bronze': 0.0
        }
        return mapping.get(self.vip_tier, 0.0)


class LoanApplication(db.Model):
    __tablename__ = 'loan_applications'
    
    id = db.Column(db.Integer, primary_key=True)
    profile_id = db.Column(db.Integer, db.ForeignKey('customer_profiles.id', ondelete='CASCADE'), nullable=False)
    requested_amount = db.Column(db.Float, nullable=False) # triệu VND
    requested_term = db.Column(db.Integer, nullable=False) # tháng
    
    loan_purpose = db.Column(db.String(50), default='Consumer', nullable=False) # 'Home', 'Car', 'Consumer', 'Business', 'Education'
    
    # Kết quả DSS
    default_probability = db.Column(db.Float, nullable=True) # Xác suất nợ xấu từ mô hình ML (Predictive)
    approved_limit = db.Column(db.Float, nullable=True)      # Hạn mức đề xuất tối đa (Prescriptive)
    approved_interest_rate = db.Column(db.Float, nullable=True) # Lãi suất hàng năm (%) (Prescriptive)
    approved_term = db.Column(db.Integer, nullable=True)         # Kỳ hạn vay được tối ưu hóa (Prescriptive)
    status = db.Column(db.String(20), default='Pending', nullable=False) # 'Pending', 'Approved', 'Rejected'
    rejection_reason = db.Column(db.Text, nullable=True)         # Lý do từ chối (bắt buộc nếu status='Rejected')
    rating = db.Column(db.Integer, nullable=True)                 # Đánh giá 1-5 sao từ khách hàng
    feedback_text = db.Column(db.Text, nullable=True)             # Nhận xét từ khách hàng
    
    # Tài liệu minh chứng đính kèm (Tính năng 9)
    cccd_filename = db.Column(db.String(255), nullable=True)
    income_proof_filename = db.Column(db.String(255), nullable=True)
    savings_proof_filename = db.Column(db.String(255), nullable=True)
    document_verified = db.Column(db.Boolean, default=False, nullable=False) # Trạng thái duyệt tài liệu
    loan_code = db.Column(db.String(50), unique=True, nullable=True) # Mã hồ sơ định dạng SC-YYMMDD-XXXX
    
    # Kết quả Generative AI
    ai_advisor_text = db.Column(db.Text, nullable=True) # Đoạn văn thư giải trình và lời khuyên
    
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    
    # Quan hệ
    repayments = db.relationship('RepaymentLog', backref='loan', cascade="all, delete-orphan")

    @property
    def display_code(self):
        return self.loan_code or f"L-{self.id}"

    @property
    def loan_purpose_str(self):
        mapping = {
            'Home': 'Mua nhà / Bất động sản',
            'Car': 'Mua xe ô tô',
            'Consumer': 'Tiêu dùng cá nhân',
            'Business': 'Kinh doanh / Khởi nghiệp',
            'Education': 'Học tập / Giáo dục'
        }
        return mapping.get(self.loan_purpose, 'Tiêu dùng cá nhân')



class RepaymentLog(db.Model):
    __tablename__ = 'repayment_logs'
    
    id = db.Column(db.Integer, primary_key=True)
    loan_id = db.Column(db.Integer, db.ForeignKey('loan_applications.id', ondelete='CASCADE'), nullable=False)
    payment_date = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    amount_paid = db.Column(db.Float, nullable=False) # VND
    payment_method = db.Column(db.String(50), nullable=False)
    transaction_code = db.Column(db.String(100), unique=True, nullable=False)


class AuditLog(db.Model):
    __tablename__ = 'audit_logs'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='CASCADE'), nullable=False)
    action = db.Column(db.String(100), nullable=False)
    details = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    
    # Quan hệ
    user = db.relationship('User', backref='audit_logs')


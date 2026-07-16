# pyrefly: ignore [missing-import]
from flask import render_template, redirect, url_for, request, session, flash, jsonify
# pyrefly: ignore [missing-import]
from flask import current_app as app
from app.models import db, User, CustomerProfile, LoanApplication, RepaymentLog
from app.ml_engine import CreditDSSEngine, load_credit_policy
from app.ai_agent import CreditAIAgent
# pyrefly: ignore [missing-import]
from flask_mail import Message
from app import mail
from functools import wraps
import os
import json
from datetime import datetime

# Khởi tạo động các engine của DSS
def get_dss_engine():
    return CreditDSSEngine()

def get_ai_agent():
    return CreditAIAgent(
        api_key=app.config.get('GEMINI_API_KEY'),
        model_name=app.config.get('GEMINI_MODEL', 'gemini-2.5-flash')
    )


# Helper function để gửi email thông báo
def send_decision_email(user_email, customer_name, decision_data, ai_text, loan_code=None):
    status = decision_data['status']
    approved_limit = decision_data['approved_limit']
    approved_rate = decision_data['approved_interest_rate']
    
    loan_suffix = f" {loan_code}" if loan_code else ""
    subject = f"[Smart Credit] Thông báo kết quả phê duyệt hồ sơ vay{loan_suffix} - {status}"
    
    if status == 'Approved':
        body = f"""Chào {customer_name},
        
Chúc mừng! Hồ sơ vay vốn của bạn đã được PHÊ DUYỆT.

* Mã hồ sơ vay: {loan_code if loan_code else 'N/A'}
* Hạn mức tín dụng được duyệt: {approved_limit} triệu VND
* Lãi suất áp dụng: {approved_rate}%/năm

--------------------------------------------------
THƯ TƯ VẤN TÀI CHÍNH TỪ TRỢ LÝ AI:
{ai_text}
--------------------------------------------------

Cảm ơn bạn đã sử dụng dịch vụ của chúng tôi!
Trân trọng,
Hệ thống Smart Credit DSS.
"""
    else:
        body = f"""Chào {customer_name},

Chúng tôi rất tiếc phải thông báo rằng yêu cầu vay vốn của bạn đã bị TỪ CHỐI tại thời điểm này.

* Mã hồ sơ vay: {loan_code if loan_code else 'N/A'}
* Lý do chính: Mức độ rủi ro chưa đáp ứng tiêu chuẩn của chúng tôi.

--------------------------------------------------
HƯỚNG DẪN CẢI THIỆN ĐIỂM TÍN DỤNG TỪ TRỢ LÝ AI:
{ai_text}
--------------------------------------------------

Bạn có thể nộp lại hồ sơ sau 90 ngày khi các chỉ số tài chính được cải thiện.
Trân trọng,
Hệ thống Smart Credit DSS.
"""
    try:
        # Chỉ gửi email nếu email cấu hình hợp lệ
        if app.config.get('MAIL_USERNAME'):
            msg = Message(
                subject=subject,
                recipients=[user_email],
                body=body
            )
            mail.send(msg)
            print(f"[Email] Gửi thư thành công tới {user_email}")
        else:
            print("[Email Mock] Mail server chưa cấu hình, in email ra console:")
            print(f"To: {user_email}\nSubject: {subject}\nBody: {body[:300]}...")
    except Exception as e:
        print(f"[Email Error] Lỗi gửi email: {e}")


# Decorator kiểm tra đăng nhập
def login_required(role=None):
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            if 'user_id' not in session:
                flash('Vui lòng đăng nhập để tiếp tục.', 'warning')
                return redirect(url_for('login'))
            
            # Kiểm tra xem user có thực sự tồn tại trong CSDL không (đề phòng reset CSDL nhưng cookie trình duyệt vẫn giữ session cũ)
            user = User.query.get(session['user_id'])
            if not user:
                session.clear()
                flash('Phiên làm việc hết hạn hoặc tài khoản đã bị xóa. Vui lòng đăng nhập lại.', 'warning')
                return redirect(url_for('login'))
                
            if role and session.get('role') != role:
                flash('Bạn không có quyền truy cập trang này.', 'danger')
                return redirect(url_for('dashboard' if session.get('role') == 'customer' else 'admin'))
            return f(*args, **kwargs)
        return decorated_function
    return decorator


# --- ROUTES ---

@app.route('/')
def index():
    if 'user_id' in session:
        return redirect(url_for('admin' if session['role'] == 'admin' else 'dashboard'))
    return redirect(url_for('login'))


@app.route('/login', methods=['GET', 'POST'])
def login():
    if 'user_id' in session and request.method == 'GET':
        return redirect(url_for('admin' if session.get('role') == 'admin' else 'dashboard'))
        
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        
        user = User.query.filter_by(username=username).first()
        if user and user.check_password(password):
            session['user_id'] = user.id
            session['username'] = user.username
            session['role'] = user.role
            flash(f'Chào mừng {username} quay trở lại!', 'success')
            return redirect(url_for('admin' if user.role == 'admin' else 'dashboard'))
        else:
            flash('Tên đăng nhập hoặc mật khẩu không đúng. Bạn đã chưa tạo tài khoản hay quên mật khẩu?', 'danger')
            
    return render_template('login.html')


@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form['username']
        email = request.form['email']
        password = request.form['password']
        
        if User.query.filter((User.username == username) | (User.email == email)).first():
            flash('Tên đăng nhập hoặc Email đã tồn tại.', 'danger')
            return redirect(url_for('register'))
            
        user = User(username=username, email=email, role='customer')
        user.set_password(password)
        db.session.add(user)
        db.session.commit()
        
        flash('Đăng ký tài khoản thành công! Hãy đăng nhập.', 'success')
        return redirect(url_for('login'))
        
    return render_template('register.html')


@app.route('/logout')
def logout():
    session.clear()
    flash('Đã đăng xuất thành công.', 'info')
    return redirect(url_for('login'))


@app.route('/forgot_password', methods=['GET', 'POST'])
def forgot_password():
    if 'user_id' in session and request.method == 'GET':
        return redirect(url_for('admin' if session.get('role') == 'admin' else 'dashboard'))
        
    if request.method == 'POST':
        email = request.form.get('email', '').strip()
        user = User.query.filter_by(email=email).first()
        
        if user:
            from itsdangerous import URLSafeTimedSerializer
            s = URLSafeTimedSerializer(app.config['SECRET_KEY'])
            token = s.dumps(user.email, salt='password-reset-salt')
            reset_url = url_for('reset_password', token=token, _external=True)
            
            subject = "[Smart Credit] Yeu cau dat lai mat khau cua ban"
            body = f"""Chao {user.username},
            
Chung toi nhan duoc yeu cau dat lai mat khau tu ban. Vui long click vao duong dan duoi day de doi mat khau (duong dan co hieu luc trong 30 phut):

{reset_url}

Neu ban khong thuc hien yeu cau nay, vui long bo qua email nay.
Tran trong,
He thong Smart Credit DSS.
"""
            try:
                if app.config.get('MAIL_USERNAME'):
                    msg = Message(
                        subject=subject,
                        recipients=[user.email],
                        body=body
                    )
                    mail.send(msg)
                    print(f"[Reset Password Email] Da gui link reset thanh cong toi {user.email}")
                else:
                    print("\n" + "="*80)
                    print("[MOCK RESET PASSWORD EMAIL] Mail server chua cau hinh, in ra terminal de test:")
                    print(f"Gui toi: {user.email}")
                    print(f"Tieu de: {subject}")
                    print(f"Duong dan reset mat khau (copy link nay dan vao trinh duyet de test):")
                    print(reset_url)
                    print("="*80 + "\n")
            except Exception as e:
                print(f"[Reset Password Email Error] Loi gui email reset: {e}")
                
            flash('Nếu email tồn tại trên hệ thống, một đường dẫn đặt lại mật khẩu đã được gửi đến email của bạn. (Nếu chạy thử local chưa cấu hình SMTP, hãy kiểm tra màn hình Terminal/Console để lấy link test nhé!)', 'info')
        else:
            flash('Nếu email tồn tại trên hệ thống, một đường dẫn đặt lại mật khẩu đã được gửi đến email của bạn.', 'info')
            
        return redirect(url_for('login'))
        
    return render_template('forgot_password.html')


@app.route('/reset_password/<token>', methods=['GET', 'POST'])
def reset_password(token):
    if 'user_id' in session and request.method == 'GET':
        return redirect(url_for('admin' if session.get('role') == 'admin' else 'dashboard'))
        
    from itsdangerous import URLSafeTimedSerializer
    s = URLSafeTimedSerializer(app.config['SECRET_KEY'])
    try:
        email = s.loads(token, salt='password-reset-salt', max_age=1800)
    except Exception:
        flash('Đường dẫn đặt lại mật khẩu không hợp lệ hoặc đã hết hạn.', 'danger')
        return redirect(url_for('forgot_password'))
        
    user = User.query.filter_by(email=email).first()
    if not user:
        flash('Không tìm thấy tài khoản tương ứng.', 'danger')
        return redirect(url_for('forgot_password'))
        
    if request.method == 'POST':
        password = request.form.get('password')
        if not password or len(password) < 6:
            flash('Mật khẩu mới phải từ 6 ký tự trở lên.', 'warning')
            return render_template('reset_password.html')
            
        user.set_password(password)
        db.session.commit()
        
        # Ghi log bao mat (Audit Log)
        try:
            from app.models import AuditLog
            audit = AuditLog(
                user_id=user.id,
                action='RESET_PASSWORD',
                details=f'Nguoi dung {user.username} da tu dat lai mat khau qua email.'
            )
            db.session.add(audit)
            db.session.commit()
        except Exception as audit_err:
            print(f"[Audit Log Error] Khong the ghi log reset password: {audit_err}")
            
        flash('Đặt lại mật khẩu thành công! Vui lòng đăng nhập bằng mật khẩu mới.', 'success')
        return redirect(url_for('login'))
        
    return render_template('reset_password.html')


@app.route('/dashboard')
@login_required(role='customer')
def dashboard():
    user = User.query.get(session['user_id'])
    profile = user.profile
    latest_app = None
    
    credit_score = 600
    health_status = "Trung bình"
    health_class = "warning"
    recommendations = ["Vui lòng hoàn thành thẩm định hồ sơ vay đầu tiên để nhận báo cáo phân tích sức khỏe tài chính."]
    
    if profile:
        latest_app = LoanApplication.query.filter_by(profile_id=profile.id).order_by(LoanApplication.created_at.desc()).first()
        
        # Giải thuật chấm điểm tín dụng FICO giả lập
        score = 600
        # 1. Điểm từ lịch sử tín dụng
        if profile.credit_history == 1:
            score += 120
        else:
            score -= 150
            
        # 2. Điểm từ tỷ lệ nợ DTI
        dti = 0.0
        if profile.monthly_income > 0:
            dti = profile.existing_monthly_debt / profile.monthly_income
            if dti <= 0.2:
                score += 50
            elif dti > 0.45:
                score -= 80
                
        # 3. Tiết kiệm dự phòng
        savings_ratio = 0.0
        if profile.monthly_income > 0:
            savings_ratio = profile.savings_balance / profile.monthly_income
            if savings_ratio >= 5.0:
                score += 50
            elif savings_ratio < 1.0:
                score -= 30
                
        # 4. Người phụ thuộc và khoản vay khác
        if profile.number_of_dependents == 0:
            score += 20
        elif profile.number_of_dependents >= 3:
            score -= 30
            
        if profile.active_loans_count == 0:
            score += 30
        elif profile.active_loans_count >= 2:
            score -= 40
            
        credit_score = max(300, min(850, score))
        
        # Xếp loại
        if credit_score >= 740:
            health_status = "Xuất sắc (Excellent)"
            health_class = "success"
        elif credit_score >= 670:
            health_status = "Tốt (Good)"
            health_class = "info"
        elif credit_score >= 580:
            health_status = "Trung bình (Fair)"
            health_class = "warning"
        else:
            health_status = "Yêu (Poor)"
            health_class = "danger"
            
        # Lập lời khuyên
        recommendations = []
        if profile.credit_history == 0:
            recommendations.append("Cần tập trung tất toán các khoản nợ xấu quá hạn lịch sử (CIC) để khôi phục điểm tín dụng.")
        if dti > 0.35:
            recommendations.append("Tỷ lệ nợ hàng tháng (DTI) đang ở mức cao. Hãy ưu tiên tất toán bớt thẻ tín dụng hoặc các khoản nợ cũ.")
        if savings_ratio < 2.0:
            recommendations.append("Quỹ tiết kiệm dự phòng khá mỏng. Hãy đặt mục tiêu tích lũy tiết kiệm tối thiểu bằng 2 tháng thu nhập.")
        if profile.active_loans_count >= 2:
            recommendations.append("Đang có nhiều khoản vay cùng hoạt động. Tránh mở thêm nợ mới để giảm áp lực tài chính.")
        if not recommendations:
            recommendations.append("Chỉ số tài chính lý tưởng! Hãy tiếp tục duy trì trả nợ đúng hạn để tích lũy điểm tối đa.")
            
    # Kiểm tra các khoản vay đang hoạt động và trạng thái đóng tiền tháng này (Tính năng Cảnh báo đáo hạn nợ)
    active_loans_info = []
    if profile:
        from datetime import datetime
        now = datetime.utcnow()
        active_loans = LoanApplication.query.filter_by(profile_id=profile.id, status='Approved').all()
        
        # Tối ưu hóa truy vấn: Lấy tất cả repayment logs của tháng này trong một câu lệnh duy nhất
        active_loan_ids = [l.id for l in active_loans]
        paid_loan_ids = set()
        if active_loan_ids:
            paid_logs = RepaymentLog.query.filter(
                RepaymentLog.loan_id.in_(active_loan_ids),
                db.extract('month', RepaymentLog.payment_date) == now.month,
                db.extract('year', RepaymentLog.payment_date) == now.year
            ).all()
            paid_loan_ids = {log.loan_id for log in paid_logs}
            
        for loan in active_loans:
            rate_monthly = (loan.approved_interest_rate / 12) / 100 if loan.approved_interest_rate else 0
            term = loan.approved_term or loan.requested_term
            if rate_monthly > 0:
                emi = (loan.approved_limit * 1000000) * (rate_monthly * ((1 + rate_monthly) ** term)) / (((1 + rate_monthly) ** term) - 1)
            else:
                emi = (loan.approved_limit * 1000000) / term if term > 0 else 0
                
            paid_this_month = loan.id in paid_loan_ids
            
            active_loans_info.append({
                'id': loan.id,
                'emi': round(emi, 0),
                'paid_this_month': paid_this_month,
                'next_due_date': f"28/{now.month:02d}/{now.year}",
                'loan_purpose_str': loan.loan_purpose_str
            })
            
    return render_template('dashboard.html', 
                           profile=profile, 
                           latest_app=latest_app,
                           credit_score=credit_score,
                           health_status=health_status,
                           health_class=health_class,
                           recommendations=recommendations,
                           active_loans_info=active_loans_info)


@app.route('/apply', methods=['GET', 'POST'])
@login_required(role='customer')
def apply():
    user = User.query.get(session['user_id'])
    
    if request.method == 'POST':
        # Thu thập thông tin từ Form
        full_name = request.form['full_name']
        monthly_income = float(request.form['monthly_income'])
        credit_history = int(request.form['credit_history'])
        savings_balance = float(request.form['savings_balance'])
        age = int(request.form['age'])
        employment_status = int(request.form['employment_status'])
        requested_amount = float(request.form['requested_amount'])
        requested_term = int(request.form['requested_term'])
        
        # Các thông tin mở rộng mới
        existing_monthly_debt = float(request.form.get('existing_monthly_debt', 0.0))
        credit_utilization = float(request.form.get('credit_utilization', 0.0))
        payment_history_score = float(request.form.get('payment_history_score', 100.0))
        number_of_dependents = int(request.form.get('number_of_dependents', 0))
        active_loans_count = int(request.form.get('active_loans_count', 0))
        housing_status = int(request.form.get('housing_status', 1))
        education_level = int(request.form.get('education_level', 1))
        loan_purpose = request.form.get('loan_purpose', 'Consumer')
        
        # 1. Lưu hoặc cập nhật Hồ sơ khách hàng
        profile = user.profile
        if not profile:
            profile = CustomerProfile(user_id=user.id)
            db.session.add(profile)
            
        profile.full_name = full_name
        profile.monthly_income = monthly_income
        profile.credit_history = credit_history
        profile.savings_balance = savings_balance
        profile.age = age
        profile.employment_status = employment_status
        
        profile.existing_monthly_debt = existing_monthly_debt
        profile.credit_utilization = credit_utilization
        profile.payment_history_score = payment_history_score
        profile.number_of_dependents = number_of_dependents
        profile.active_loans_count = active_loans_count
        profile.housing_status = housing_status
        profile.education_level = education_level
        db.session.commit()
        
        # Xử lý đính kèm tài liệu minh chứng (Tính năng 9)
        import time
        from werkzeug.utils import secure_filename
        
        upload_dir = os.path.join(app.instance_path, 'uploads')
        os.makedirs(upload_dir, exist_ok=True)
        
        def get_secure_name(user_id, prefix, file_obj):
            orig_name = file_obj.filename
            sec_name = secure_filename(orig_name)
            if not sec_name or sec_name.startswith('.'):
                ext = orig_name.split('.')[-1] if '.' in orig_name else 'dat'
                sec_name = f"doc_{int(time.time())}.{ext}"
            return f"{user_id}_{prefix}_{int(time.time())}_{sec_name}"
            
        cccd_filename = None
        income_proof_filename = None
        savings_proof_filename = None
        
        cccd_file = request.files.get('cccd_file')
        income_file = request.files.get('income_file')
        savings_file = request.files.get('savings_file')
        
        if cccd_file and cccd_file.filename != '':
            cccd_filename = get_secure_name(user.id, "cccd", cccd_file)
            cccd_file.save(os.path.join(upload_dir, cccd_filename))
            
        if income_file and income_file.filename != '':
            income_proof_filename = get_secure_name(user.id, "income", income_file)
            income_file.save(os.path.join(upload_dir, income_proof_filename))
            
        if savings_file and savings_file.filename != '':
            savings_proof_filename = get_secure_name(user.id, "savings", savings_file)
            savings_file.save(os.path.join(upload_dir, savings_proof_filename))
        
        # 2. Chạy DSS Engine (ML + Prescriptive)
        dss = get_dss_engine()
        decision_data = dss.calculate_loan_decision(
            monthly_income, savings_balance, age, employment_status, credit_history,
            requested_amount, requested_term, existing_monthly_debt, credit_utilization,
            payment_history_score, number_of_dependents, active_loans_count,
            housing_status, education_level, loan_purpose=loan_purpose,
            vip_discount=profile.vip_discount
        )
        
        # 3. Chạy AI Agent (Gemini) để sinh báo cáo tư vấn
        ai_agent = get_ai_agent()
        ai_advisory = ai_agent.generate_advisory(
            full_name, monthly_income, credit_history, savings_balance, requested_amount, decision_data
        )
        
        from app.models import generate_loan_code
        unique_code = generate_loan_code()
        while LoanApplication.query.filter_by(loan_code=unique_code).first():
            unique_code = generate_loan_code()

        # 4. Lưu đơn vay vào CSDL
        app_record = LoanApplication(
            profile_id=profile.id,
            requested_amount=requested_amount,
            requested_term=requested_term,
            loan_purpose=loan_purpose,
            default_probability=decision_data['default_probability'],
            approved_limit=decision_data['approved_limit'],
            approved_interest_rate=decision_data['approved_interest_rate'],
            approved_term=decision_data.get('approved_term', requested_term),
            status=decision_data['status'],
            cccd_filename=cccd_filename,
            income_proof_filename=income_proof_filename,
            savings_proof_filename=savings_proof_filename,
            document_verified=False,
            ai_advisor_text=ai_advisory,
            loan_code=unique_code
        )
        db.session.add(app_record)
        db.session.commit()
        
        # 5. Gửi email tự động thông báo kết quả (Python Nâng Cao - Slide 7)
        send_decision_email(user.email, full_name, decision_data, ai_advisory, app_record.display_code)
        
        flash('Nộp đơn vay và thẩm định hồ sơ thành công!', 'success')
        return redirect(url_for('dashboard'))
        
    return render_template('apply.html', profile=user.profile)


@app.route('/admin')
@login_required(role='admin')
def admin():
    # Xử lý lọc theo khoảng thời gian (Trend Analysis - Tính năng 6)
    from datetime import datetime, timedelta
    time_range = request.args.get('time_range', 'all')
    
    cutoff_date = None
    now_dt = datetime.utcnow()
    if time_range == '7days':
        cutoff_date = now_dt - timedelta(days=7)
    elif time_range == '30days':
        cutoff_date = now_dt - timedelta(days=30)
    elif time_range == 'quarter':
        cutoff_date = now_dt - timedelta(days=90)
    elif time_range == 'year':
        cutoff_date = now_dt - timedelta(days=365)

    def filter_query(query_obj, date_column):
        if cutoff_date:
            return query_obj.filter(date_column >= cutoff_date)
        return query_obj

    # Thống kê tổng hợp cho Executive Dashboard
    total_apps = filter_query(LoanApplication.query, LoanApplication.created_at).count()
    approved_apps = filter_query(LoanApplication.query.filter_by(status='Approved'), LoanApplication.created_at).count()
    rejected_apps = filter_query(LoanApplication.query.filter_by(status='Rejected'), LoanApplication.created_at).count()
    
    # Tính tổng tiền đã duyệt
    total_approved_limit_q = db.session.query(db.func.sum(LoanApplication.approved_limit)).filter_by(status='Approved')
    total_approved_limit = filter_query(total_approved_limit_q, LoanApplication.created_at).scalar() or 0.0
    
    # Tính xác suất nợ xấu trung bình
    avg_default_prob_q = db.session.query(db.func.avg(LoanApplication.default_probability))
    avg_default_prob = filter_query(avg_default_prob_q, LoanApplication.created_at).scalar() or 0.0
    
    # Danh sách đơn đăng ký
    applications_query = db.session.query(LoanApplication, CustomerProfile)\
        .join(CustomerProfile, LoanApplication.profile_id == CustomerProfile.id)
    all_applications = filter_query(applications_query, LoanApplication.created_at)\
        .order_by(LoanApplication.created_at.desc()).all()
        
    # Đọc chính sách tín dụng hiện tại
    policy = load_credit_policy()
    policy_display = {
        'max_risk_threshold': round(policy['max_risk_threshold'] * 100, 1),
        'max_dti_limit': round(policy['max_dti_limit'] * 100, 1),
        'base_rate': round(policy['base_rate'] * 100, 1)
    }

    # 1. Thống kê theo Mục đích vay (Loan Purpose Statistics)
    purpose_list = ['Home', 'Car', 'Consumer', 'Business', 'Education']
    purpose_stats = {}
    for p in purpose_list:
        total = filter_query(LoanApplication.query.filter_by(loan_purpose=p), LoanApplication.created_at).count()
        approved = filter_query(LoanApplication.query.filter_by(loan_purpose=p, status='Approved'), LoanApplication.created_at).count()
        app_rate = (approved / total * 100) if total > 0 else 0.0
        
        apps_p = filter_query(LoanApplication.query.filter_by(loan_purpose=p), LoanApplication.created_at).all()
        avg_risk = sum([a.default_probability for a in apps_p if a.default_probability is not None]) / len(apps_p) if apps_p else 0.0
        
        # Nợ xấu định nghĩa: xác suất nợ xấu > 0.3
        bad_debt = sum([1 for a in apps_p if a.default_probability is not None and a.default_probability > 0.3])
        bad_rate = (bad_debt / len(apps_p) * 100) if apps_p else 0.0
        
        purpose_stats[p] = {
            'name': {
                'Home': 'Mua nhà / Bất động sản',
                'Car': 'Mua xe ô tô',
                'Consumer': 'Tiêu dùng cá nhân',
                'Business': 'Kinh doanh / Khởi nghiệp',
                'Education': 'Học tập / Giáo dục'
            }[p],
            'total': total,
            'approved': approved,
            'app_rate': round(app_rate, 1),
            'avg_risk': round(avg_risk * 100, 1),
            'bad_rate': round(bad_rate, 1)
        }

    # 2. Dự báo dòng tiền (Cashflow Forecasting) & Danh sách nhắc nợ (Repayment Reminders)
    from datetime import datetime
    now = datetime.utcnow()
    from sqlalchemy.orm import joinedload
    approved_loans = LoanApplication.query.options(joinedload(LoanApplication.profile)).filter_by(status='Approved').all()
    total_emi_ideal = 0.0
    expected_loss = 0.0
    worst_case_loss = 0.0
    
    repayments_due = []
    
    # Tối ưu hóa truy vấn: Lấy tất cả repayment logs của tháng này trong một câu lệnh duy nhất
    loan_ids = [l.id for l in approved_loans]
    paid_loan_ids = set()
    if loan_ids:
        paid_logs = RepaymentLog.query.filter(
            RepaymentLog.loan_id.in_(loan_ids),
            db.extract('month', RepaymentLog.payment_date) == now.month,
            db.extract('year', RepaymentLog.payment_date) == now.year
        ).all()
        paid_loan_ids = {log.loan_id for log in paid_logs}
    
    for loan in approved_loans:
        rate_monthly = (loan.approved_interest_rate / 12) / 100 if loan.approved_interest_rate else 0
        term = loan.approved_term or loan.requested_term
        if rate_monthly > 0:
            emi = (loan.approved_limit * 1000000) * (rate_monthly * ((1 + rate_monthly) ** term)) / (((1 + rate_monthly) ** term) - 1)
        else:
            emi = (loan.approved_limit * 1000000) / term if term > 0 else 0
            
        total_emi_ideal += emi
        expected_loss += emi * (loan.default_probability or 0.0)
        if (loan.default_probability or 0.0) > 0.3:
            worst_case_loss += emi
            
        paid_this_month = loan.id in paid_loan_ids
        
        profile = loan.profile
        name = profile.full_name if profile else "Khách hàng ẩn danh"
        
        repayments_due.append({
            'id': loan.id,
            'loan_code': loan.display_code,
            'customer_name': name,
            'phone': '0912-XXX-XXX',
            'emi': round(emi, 0),
            'paid_this_month': paid_this_month,
            'due_date': f"28/{now.month:02d}/{now.year}",
            'default_probability': round((loan.default_probability or 0.0) * 100, 1),
            'loan_purpose_str': loan.loan_purpose_str
        })
        
    cashflow_forecast = {
        'best_case': round(total_emi_ideal, 0),
        'expected_loss': round(expected_loss, 0),
        'worst_case_loss': round(worst_case_loss, 0),
        'worst_case_recovery': round(total_emi_ideal - worst_case_loss, 0),
        'active_count': len(approved_loans)
    }
        
    # 3. Lịch sử hoạt động của Admin (Audit Log)
    from app.models import AuditLog
    audit_logs = AuditLog.query.order_by(AuditLog.created_at.desc()).limit(50).all()
    
    # 4. Tính toán Ma trận Nhiệt Rủi ro Danh mục (Portfolio Risk Heatmap)
    heatmap_data = {p: {'Low': 0, 'Medium': 0, 'High': 0} for p in purpose_list}
    for app_rec, _ in all_applications:
        p = app_rec.loan_purpose
        if p not in heatmap_data:
            continue
        prob = app_rec.default_probability or 0.0
        if prob < 0.15:
            heatmap_data[p]['Low'] += 1
        elif prob <= 0.30:
            heatmap_data[p]['Medium'] += 1
        else:
            heatmap_data[p]['High'] += 1

    # Tải dữ liệu so sánh mô hình ML (Tính năng 9)
    import json
    model_comparison = []
    comparison_path = os.path.join('models', 'model_comparison.json')
    if os.path.exists(comparison_path):
        try:
            with open(comparison_path, 'r', encoding='utf-8') as f:
                model_comparison = json.load(f)
        except Exception as e:
            print(f"Error loading model comparison: {e}")
            
    active_model_name = "Random Forest"
    model_path = os.path.join('models', 'credit_model.pkl')
    if os.path.exists(model_path):
        try:
            with open(model_path, 'rb') as f:
                import pickle
                metadata = pickle.load(f)
                if isinstance(metadata, dict):
                    active_model_name = metadata.get('model_name', 'Random Forest')
        except Exception as e:
            print(f"Error loading active model name: {e}")

    # Tải danh sách đánh giá từ khách hàng (Tính năng 6)
    feedback_list = LoanApplication.query.filter(LoanApplication.rating.isnot(None))\
        .order_by(LoanApplication.created_at.desc()).all()
    avg_rating_val = db.session.query(db.func.avg(LoanApplication.rating))\
        .filter(LoanApplication.rating.isnot(None)).scalar()
    average_rating = round(avg_rating_val, 1) if avg_rating_val is not None else 0.0

    return render_template('admin.html', 
                           total_apps=total_apps,
                           approved_apps=approved_apps,
                           rejected_apps=rejected_apps,
                           total_approved_limit=round(total_approved_limit, 2),
                           avg_default_prob=round(avg_default_prob * 100, 2),
                           all_applications=all_applications,
                           policy=policy_display,
                           purpose_stats=purpose_stats,
                           cashflow_forecast=cashflow_forecast,
                           repayments_due=repayments_due,
                           audit_logs=audit_logs,
                           heatmap_data=heatmap_data,
                           model_comparison=model_comparison,
                           active_model_name=active_model_name,
                           feedback_list=feedback_list,
                           average_rating=average_rating,
                           time_range=time_range)


# --- REST API (Python Network - Slide 9) ---
# Cho phép client bên ngoài gửi request JSON để thẩm định nhanh điểm tín dụng

@app.route('/api/check_credit', methods=['POST'])
def api_check_credit():
    data = request.get_json() or {}
    
    required_fields = ['monthly_income', 'credit_history', 'savings_balance', 'age', 'employment_status', 'requested_amount']
    if not all(field in data for field in required_fields):
        return jsonify({'error': 'Thiếu tham số bắt buộc.'}), 400
        
    try:
        # Lấy các tham số, có fallback cho tương thích ngược
        monthly_income = float(data['monthly_income'])
        credit_history = int(data['credit_history'])
        savings_balance = float(data['savings_balance'])
        age = int(data['age'])
        employment_status = int(data['employment_status'])
        requested_amount = float(data['requested_amount'])
        
        requested_term = int(data.get('requested_term', 12))
        existing_monthly_debt = float(data.get('existing_monthly_debt', 0.0))
        credit_utilization = float(data.get('credit_utilization', 0.0))
        payment_history_score = float(data.get('payment_history_score', 100.0))
        number_of_dependents = int(data.get('number_of_dependents', 0))
        active_loans_count = int(data.get('active_loans_count', 0))
        housing_status = int(data.get('housing_status', 1))
        education_level = int(data.get('education_level', 1))
        
        # Chạy công cụ quyết định
        dss = get_dss_engine()
        decision_data = dss.calculate_loan_decision(
            monthly_income=monthly_income,
            savings_balance=savings_balance,
            age=age,
            employment_status=employment_status,
            credit_history=credit_history,
            requested_amount=requested_amount,
            requested_term=requested_term,
            existing_monthly_debt=existing_monthly_debt,
            credit_utilization=credit_utilization,
            payment_history_score=payment_history_score,
            number_of_dependents=number_of_dependents,
            active_loans_count=active_loans_count,
            housing_status=housing_status,
            education_level=education_level
        )
        
        # Thêm mô tả trạng thái cho rõ ràng
        return jsonify({
            'status': 'success',
            'decision': decision_data['status'],
            'default_probability': round(decision_data['default_probability'], 4),
            'approved_limit_million_vnd': decision_data['approved_limit'],
            'approved_interest_rate_percent': decision_data['approved_interest_rate'],
            'approved_term_months': decision_data.get('approved_term', requested_term),
            'reason': decision_data.get('reason', '')
        })
    except Exception as e:
        return jsonify({'error': f'Lỗi tính toán: {str(e)}'}), 500


@app.route('/simulator')
def simulator():
    # Nhận các tham số tùy chọn từ URL để điền nhanh dữ liệu từ đơn vay được duyệt
    amount = request.args.get('amount', '')
    rate = request.args.get('rate', '')
    term = request.args.get('term', '')
    
    return render_template('simulator.html', amount=amount, rate=rate, term=term)


@app.route('/api/chat', methods=['POST'])
def api_chat():
    data = request.get_json() or {}
    message = data.get('message', '')
    history = data.get('history', [])
    
    if not message:
        return jsonify({'response': 'Tin nhắn trống.'}), 400
        
    try:
        user_id = session.get('user_id')
        ai_agent = get_ai_agent()
        reply = ai_agent.chat_response(message, history, user_id=user_id, role='customer')
        return jsonify({'response': reply})
    except Exception as e:
        return jsonify({'response': f'Lỗi hệ thống: {str(e)}'}), 500


@app.route('/admin/delete_loan/<int:loan_id>')
@login_required(role='admin')
def delete_loan(loan_id):
    loan = LoanApplication.query.get_or_404(loan_id)
    try:
        profile_id = loan.profile_id
        requested_amount = loan.requested_amount
        db.session.delete(loan)
        db.session.commit()
        
        # Ghi nhận hoạt động vào Audit Log
        log_admin_activity("Xóa đơn đăng ký vay", f"Đã xóa vĩnh viễn đơn vay ID #{loan_id} của hồ sơ khách hàng ID #{profile_id} (Số tiền: {requested_amount} Tr VND).")
        
        flash('Đã xóa hồ sơ đăng ký vay thành công!', 'success')
    except Exception as e:
        db.session.rollback()
        flash(f'Lỗi khi xóa hồ sơ vay: {e}', 'danger')
    return redirect(url_for('admin'))


@app.route('/payment')
@login_required(role='customer')
def payment():
    user = User.query.get(session['user_id'])
    profile = user.profile
    approved_loans = []
    repayment_logs = []
    if profile:
        approved_loans = LoanApplication.query.filter_by(profile_id=profile.id, status='Approved').order_by(LoanApplication.created_at.desc()).all()
        # Lấy lịch sử giao dịch thật của các khoản vay này từ CSDL
        loan_ids = [l.id for l in approved_loans]
        if loan_ids:
            from app.models import RepaymentLog
            repayment_logs = RepaymentLog.query.filter(RepaymentLog.loan_id.in_(loan_ids)).order_by(RepaymentLog.payment_date.desc()).all()
            
    return render_template('payment.html', approved_loans=approved_loans, repayment_logs=repayment_logs)


@app.route('/payment/pay/<int:loan_id>', methods=['POST'])
@login_required(role='customer')
def pay_loan(loan_id):
    import random
    import string
    loan = LoanApplication.query.get_or_404(loan_id)
    user = User.query.get(session['user_id'])
    
    if not user.profile or loan.profile_id != user.profile.id:
        flash('Không tìm thấy thông tin khoản vay hợp lệ.', 'danger')
        return redirect(url_for('payment'))
        
    try:
        amount = float(request.form.get('amount', 0.0))
        payment_method = request.form.get('payment_method', 'VietQR')
        
        # Sinh mã giao dịch ngẫu nhiên TXNxxxxxxxxxx
        txn_code = "TXN" + "".join(random.choices(string.digits, k=10))
        
        from app.models import RepaymentLog
        log = RepaymentLog(
            loan_id=loan.id,
            amount_paid=amount,
            payment_method=payment_method,
            transaction_code=txn_code
        )
        db.session.add(log)
        db.session.commit()
        
        flash(f'Ghi nhận giao dịch thành công! Mã chuẩn chi: {txn_code}. Cảm ơn bạn đã thực hiện thanh toán.', 'success')
    except Exception as e:
        db.session.rollback()
        flash(f'Lỗi khi xử lý giao dịch thanh toán: {str(e)}', 'danger')
        
    return redirect(url_for('payment'))


@app.route('/payment/contract/<int:loan_id>')
@login_required(role='customer')
def print_contract(loan_id):
    loan = LoanApplication.query.get_or_404(loan_id)
    user = User.query.get(session['user_id'])
    
    if not user.profile or loan.profile_id != user.profile.id:
        flash('Không tìm thấy thông tin hợp đồng tín dụng hợp lệ.', 'danger')
        return redirect(url_for('dashboard'))
        
    # Tính số tiền góp hàng tháng (EMI) phục vụ in ấn
    active_term = loan.approved_term if loan.approved_term else loan.requested_term
    r = (loan.approved_interest_rate / 12) / 100
    emi = 0
    if r > 0:
        emi = (loan.approved_limit * 1000000) * (r * ((1 + r)**active_term)) / (((1 + r)**active_term) - 1)
    else:
        emi = (loan.approved_limit * 1000000) / active_term
        
    return render_template('contract.html', loan=loan, profile=user.profile, emi=round(emi), term=active_term)


@app.route('/admin/policy', methods=['POST'])
@login_required(role='admin')
def admin_policy():
    try:
        max_risk_threshold = float(request.form['max_risk_threshold'].replace(',', '.'))
        max_dti_limit = float(request.form['max_dti_limit'].replace(',', '.'))
        base_rate = float(request.form['base_rate'].replace(',', '.'))
        
        # Tạo thư mục instance nếu chưa có
        instance_dir = os.path.join(app.root_path, '..', 'instance')
        os.makedirs(instance_dir, exist_ok=True)
        config_path = os.path.join(instance_dir, 'credit_policy.json')
        
        policy_data = {
            'max_risk_threshold': max_risk_threshold,
            'max_dti_limit': max_dti_limit,
            'base_rate': base_rate
        }
        
        with open(config_path, 'w', encoding='utf-8') as f:
            json.dump(policy_data, f, ensure_ascii=False, indent=4)
            
        # Ghi nhận hoạt động vào Audit Log
        log_admin_activity("Cập nhật Chính sách Tín dụng", f"Cấu hình mới: Ngưỡng rủi ro tối đa -> {max_risk_threshold}%, Giới hạn DTI tối đa -> {max_dti_limit}%, Lãi suất cơ bản -> {base_rate}%.")
            
        flash('Cập nhật chính sách tín dụng DSS thành công!', 'success')
    except Exception as e:
        flash(f'Lỗi khi lưu chính sách tín dụng: {str(e)}', 'danger')
        
    return redirect(url_for('admin'))


def log_admin_activity(action, details):
    user_id = session.get('user_id')
    if user_id:
        try:
            from app.models import AuditLog
            log_record = AuditLog(user_id=user_id, action=action, details=details)
            db.session.add(log_record)
            db.session.commit()
        except Exception as e:
            print(f"[Audit Log Error] Không thể ghi nhật ký hoạt động: {e}")

@app.route('/admin/override_loan/<int:loan_id>', methods=['POST'])
@login_required(role='admin')
def override_loan(loan_id):
    loan = LoanApplication.query.get_or_404(loan_id)
    try:
        status = request.form['status']
        approved_limit = float(request.form['approved_limit'].replace(',', '.'))
        approved_interest_rate = float(request.form['approved_interest_rate'].replace(',', '.'))
        approved_term = int(request.form['approved_term'])
        admin_note = request.form.get('admin_note', '').strip()
        rejection_reason = request.form.get('rejection_reason', '').strip()
        
        # Bắt buộc điền lý do từ chối nếu chuyển sang từ chối (Rejected)
        if status == 'Rejected' and not rejection_reason:
            flash('Bắt buộc phải nhập lý do từ chối hồ sơ vay!', 'danger')
            return redirect(url_for('admin'))
            
        loan.status = status
        loan.approved_limit = approved_limit
        loan.approved_interest_rate = approved_interest_rate
        loan.approved_term = approved_term
        
        if status == 'Rejected':
            loan.rejection_reason = rejection_reason
        else:
            loan.rejection_reason = None
        
        if admin_note:
            prefix = f"*** Ghi chú phê duyệt thủ công từ Admin ({datetime.utcnow().strftime('%d/%m/%Y')} UTC): ***\n- {admin_note}\n\n"
            loan.ai_advisor_text = prefix + (loan.ai_advisor_text or "")
            
        db.session.commit()
        
        try:
            from app import socketio
            customer_profile = loan.profile
            if customer_profile and customer_profile.user_id:
                room_name = f"user_{customer_profile.user_id}"
                socketio.emit('loan_update', {
                    'loan_id': loan.id,
                    'loan_code': loan.display_code,
                    'status': status,
                    'approved_limit': approved_limit,
                    'rejection_reason': rejection_reason if status == 'Rejected' else None
                }, room=room_name)
                print(f"[SocketIO] Da phat su kien loan_update toi phong: {room_name}")
        except Exception as socket_err:
            print(f"[SocketIO Error] Khong the gui thong bao real-time: {socket_err}")
            
        # Ghi nhận hoạt động vào Audit Log
        details = f"Đơn #{loan.display_code}: Đổi trạng thái -> {status}, Hạn mức -> {approved_limit} Tr, Lãi suất -> {approved_interest_rate}%, Kỳ hạn -> {approved_term} th."
        if status == 'Rejected':
            details += f" Lý do từ chối: {rejection_reason}"
        log_admin_activity("Ghi đè phê duyệt thủ công (Manual Override)", details)
        
        flash('Ghi đè quyết định và cập nhật hồ sơ thành công!', 'success')
    except Exception as e:
        db.session.rollback()
        flash(f'Lỗi khi ghi đè quyết định: {str(e)}', 'danger')
        
    return redirect(url_for('admin'))


@app.route('/api/whatif', methods=['POST'])
@login_required(role='customer')
def api_whatif():
    data = request.get_json() or {}
    scenarios = data.get('scenarios', [])
    if not scenarios:
        return jsonify({'status': 'error', 'message': 'Không có kịch bản nào được gửi.'}), 400
        
    user = User.query.get(session['user_id'])
    profile = user.profile
    if not profile:
        return jsonify({'status': 'error', 'message': 'Không tìm thấy hồ sơ cá nhân của bạn.'}), 400
        
    dss = get_dss_engine()
    results = []
    
    for idx, sc in enumerate(scenarios):
        try:
            req_amount = float(sc.get('requested_amount', 0))
            req_term = int(sc.get('requested_term', 12))
            loan_purpose = sc.get('loan_purpose', 'Consumer')
            
            decision = dss.calculate_loan_decision(
                monthly_income=profile.monthly_income,
                savings_balance=profile.savings_balance,
                age=profile.age,
                employment_status=profile.employment_status,
                credit_history=profile.credit_history,
                requested_amount=req_amount,
                requested_term=req_term,
                existing_monthly_debt=profile.existing_monthly_debt,
                credit_utilization=profile.credit_utilization,
                payment_history_score=profile.payment_history_score,
                number_of_dependents=profile.number_of_dependents,
                active_loans_count=profile.active_loans_count,
                housing_status=profile.housing_status,
                education_level=profile.education_level,
                loan_purpose=loan_purpose,
                vip_discount=profile.vip_discount
            )
            
            rate = decision.get('approved_interest_rate', 0.0)
            emi = 0.0
            total_interest = 0.0
            if decision['status'] == 'Approved':
                limit = decision['approved_limit']
                term = decision['approved_term']
                r_m = (rate / 12) / 100
                if r_m > 0:
                    emi = (limit * 1000000) * (r_m * ((1 + r_m) ** term)) / (((1 + r_m) ** term) - 1)
                else:
                    emi = (limit * 1000000) / term
                total_payment = emi * term
                total_interest = total_payment - (limit * 1000000)
            else:
                # Nếu từ chối, tính giả định lãi suất 10.5% trên số tiền gốc yêu cầu để so sánh
                r_m = (10.5 / 12) / 100
                emi = (req_amount * 1000000) * (r_m * ((1 + r_m) ** req_term)) / (((1 + r_m) ** req_term) - 1)
                total_interest = (emi * req_term) - (req_amount * 1000000)
                
            results.append({
                'scenario_index': idx,
                'status': decision['status'],
                'default_probability': round(decision['default_probability'] * 100, 1),
                'approved_limit': decision.get('approved_limit', 0.0),
                'approved_term': decision.get('approved_term', 0),
                'approved_interest_rate': rate,
                'emi': round(emi, 0),
                'total_interest': round(total_interest, 0),
                'reason': decision.get('reason', '')
            })
        except Exception as ex:
            results.append({
                'scenario_index': idx,
                'status': 'Error',
                'reason': str(ex)
            })
            
    return jsonify({'status': 'success', 'results': results})


@app.route('/loan/<int:loan_id>/download_pdf')
@login_required(role='customer')
def download_pdf(loan_id):
    loan = LoanApplication.query.get_or_404(loan_id)
    user = User.query.get(session['user_id'])
    if not user.profile or loan.profile_id != user.profile.id:
        flash("Bạn không có quyền tải báo cáo này.", "danger")
        return redirect(url_for('dashboard'))
        
    from reportlab.lib.pagesizes import letter
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib import colors
    from io import BytesIO
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    
    font_name = 'Helvetica'
    font_bold_name = 'Helvetica-Bold'
    
    arial_path = r"C:\Windows\Fonts\Arial.ttf"
    arial_bold_path = r"C:\Windows\Fonts\Arialbd.ttf"
    if os.path.exists(arial_path):
        try:
            pdfmetrics.registerFont(TTFont('Arial', arial_path))
            font_name = 'Arial'
            if os.path.exists(arial_bold_path):
                pdfmetrics.registerFont(TTFont('Arial-Bold', arial_bold_path))
                font_bold_name = 'Arial-Bold'
            else:
                font_bold_name = 'Arial'
        except Exception as e:
            print(f"Error registering Arial font: {e}")
            
    buffer = BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=letter,
                            rightMargin=40, leftMargin=40,
                            topMargin=40, bottomMargin=40)
    story = []
    
    styles = getSampleStyleSheet()
    
    title_style = ParagraphStyle(
        'DocTitle',
        parent=styles['Heading1'],
        fontName=font_bold_name,
        fontSize=16,
        textColor=colors.HexColor('#e11d48'),
        alignment=1,
        spaceAfter=10
    )
    
    section_style = ParagraphStyle(
        'DocSection',
        parent=styles['Heading2'],
        fontName=font_bold_name,
        fontSize=11,
        textColor=colors.HexColor('#e11d48'),
        spaceBefore=12,
        spaceAfter=6
    )
    
    body_style = ParagraphStyle(
        'DocBody',
        parent=styles['Normal'],
        fontName=font_name,
        fontSize=9,
        leading=13,
        textColor=colors.HexColor('#334155'),
        spaceAfter=6
    )
    
    header_style = ParagraphStyle(
        'DocHeader',
        parent=styles['Normal'],
        fontName=font_bold_name,
        fontSize=9,
        textColor=colors.white
    )
    
    cell_style = ParagraphStyle(
        'DocCell',
        parent=styles['Normal'],
        fontName=font_name,
        fontSize=9,
        textColor=colors.HexColor('#334155')
    )

    story.append(Paragraph("SMART CREDIT DSS - HỆ THỐNG QUYẾT ĐỊNH TÍN DỤNG", title_style))
    story.append(Paragraph("BÁO CÁO THẨM ĐỊNH VÀ PHÊ DUYỆT TÍN DỤNG CHÍNH THỨC", ParagraphStyle('Sub', parent=title_style, fontSize=11, textColor=colors.HexColor('#475569'))))
    story.append(Spacer(1, 10))
    
    story.append(Paragraph("I. THÔNG TIN KHÁCH HÀNG & HỒ SƠ CÁ NHÂN", section_style))
    profile = loan.profile
    personal_data = [
        [Paragraph("Họ và tên:", cell_style), Paragraph(profile.full_name, cell_style), Paragraph("Mã khoản vay:", cell_style), Paragraph(f"#L-{loan.id}", cell_style)],
        [Paragraph("Tuổi:", cell_style), Paragraph(f"{profile.age} tuổi", cell_style), Paragraph("Tình trạng việc làm:", cell_style), Paragraph(profile.employment_status_str, cell_style)],
        [Paragraph("Thu nhập hàng tháng:", cell_style), Paragraph(f"{profile.monthly_income} Tr VND", cell_style), Paragraph("Số dư tiết kiệm:", cell_style), Paragraph(f"{profile.savings_balance} Tr VND", cell_style)],
        [Paragraph("Nhà ở:", cell_style), Paragraph(profile.housing_status_str, cell_style), Paragraph("Học vấn:", cell_style), Paragraph(profile.education_level_str, cell_style)]
    ]
    t1 = Table(personal_data, colWidths=[120, 150, 120, 130])
    t1.setStyle(TableStyle([
        ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor('#cbd5e1')),
        ('BACKGROUND', (0,0), (0,-1), colors.HexColor('#f1f5f9')),
        ('BACKGROUND', (2,0), (2,-1), colors.HexColor('#f1f5f9')),
        ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
        ('BOTTOMPADDING', (0,0), (-1,-1), 5),
        ('TOPPADDING', (0,0), (-1,-1), 5),
    ]))
    story.append(t1)
    
    story.append(Paragraph("II. KẾT QUẢ THẨM ĐỊNH TÍN DỤNG (DSS DECISION)", section_style))
    status_text = "ĐƯỢC PHÊ DUYỆT (Approved)" if loan.status == 'Approved' else "BỊ TỪ CHỐI (Rejected)"
    status_color = colors.HexColor('#10b981') if loan.status == 'Approved' else colors.HexColor('#f43f5e')
    
    decision_data = [
        [Paragraph("Chỉ Số Đánh Giá", header_style), Paragraph("Kết Quả Thẩm Định", header_style)],
        [Paragraph("Trạng Thái Hồ Sơ:", cell_style), Paragraph(f"<b><font color='{status_color.hexval()}'>{status_text}</font></b>", cell_style)],
        [Paragraph("Xác Suất Nợ Xấu Dự Báo (ML):", cell_style), Paragraph(f"{round((loan.default_probability or 0.0) * 100, 2)}%", cell_style)],
        [Paragraph("Hạn Mức Vay Được Phê Duyệt:", cell_style), Paragraph(f"{loan.approved_limit or 0.0} Tr VND", cell_style)],
        [Paragraph("Lãi Suất Áp Dụng (Cố định):", cell_style), Paragraph(f"{loan.approved_interest_rate or 0.0}% / năm", cell_style)],
        [Paragraph("Kỳ Hạn Vay Tối Ưu Hóa:", cell_style), Paragraph(f"{loan.approved_term or loan.requested_term} tháng", cell_style)]
    ]
    if loan.status == 'Rejected' and loan.rejection_reason:
        decision_data.append([Paragraph("Lý Do Từ Chối Tín Dụng:", cell_style), Paragraph(loan.rejection_reason, cell_style)])
        
    t2 = Table(decision_data, colWidths=[180, 340])
    t2.setStyle(TableStyle([
        ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor('#cbd5e1')),
        ('BACKGROUND', (0,0), (-1,0), colors.HexColor('#12131a')),
        ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
        ('BOTTOMPADDING', (0,0), (-1,-1), 5),
        ('TOPPADDING', (0,0), (-1,-1), 5),
    ]))
    story.append(t2)
    
    story.append(Paragraph("III. BÁO CÁO THẨM ĐỊNH & THƯ TƯ VẤN TÀI CHÍNH TỪ AI", section_style))
    ai_text = loan.ai_advisor_text or "Không có thư tư vấn AI cho hồ sơ này."
    ai_text = ai_text.replace('**', '').replace('###', '').replace('##', '').replace('*', '•')
    story.append(Paragraph(ai_text.replace('\n', '<br/>'), body_style))
    story.append(Spacer(1, 10))
    
    sig_data = [
        [Paragraph("", body_style), Paragraph("<b>ĐẠI DIỆN HỘI ĐỒNG TÍN DỤNG</b>", ParagraphStyle('SigTitle', parent=body_style, fontName=font_bold_name, alignment=1))],
        [Paragraph("", body_style), Paragraph("<br/><br/><br/>(Đã ký số tự động hệ thống)", ParagraphStyle('SigSign', parent=body_style, alignment=1, textColor=colors.HexColor('#94a3b8')))],
        [Paragraph("", body_style), Paragraph("<b>SMART CREDIT DSS CORP</b>", ParagraphStyle('SigCorp', parent=body_style, fontName=font_bold_name, alignment=1, textColor=colors.HexColor('#e11d48')))]
    ]
    t3 = Table(sig_data, colWidths=[300, 220])
    story.append(t3)
    
    doc.build(story)
    buffer.seek(0)
    
    from flask import send_file
    return send_file(buffer, as_attachment=True, download_name=f"SmartCredit_Report_L-{loan.id}.pdf", mimetype='application/pdf')


@app.route('/loan/<int:app_id>/feedback', methods=['POST'])
@login_required(role='customer')
def submit_feedback(app_id):
    loan = LoanApplication.query.get_or_404(app_id)
    user = User.query.get(session['user_id'])
    if not user.profile or loan.profile_id != user.profile.id:
        flash("Bạn không có quyền đánh giá đơn vay này.", "danger")
        return redirect(url_for('dashboard'))
    
    rating = request.form.get('rating')
    feedback_text = request.form.get('feedback_text', '').strip()
    
    if not rating:
        flash("Vui lòng chọn số sao đánh giá.", "warning")
        return redirect(url_for('dashboard'))
    
    try:
        loan.rating = int(rating)
        loan.feedback_text = feedback_text
        db.session.commit()
        flash("Cảm ơn bạn đã gửi đánh giá phản hồi dịch vụ!", "success")
    except Exception as e:
        db.session.rollback()
        flash(f"Lỗi khi lưu đánh giá: {e}", "danger")
    return redirect(url_for('dashboard'))


@app.route('/admin/verify_documents/<int:loan_id>', methods=['POST'])
@login_required(role='admin')
def verify_documents(loan_id):
    loan = LoanApplication.query.get_or_404(loan_id)
    try:
        loan.document_verified = True
        db.session.commit()
        log_admin_activity("Xác minh tài liệu", f"Đã xác duyệt tài liệu minh chứng cho đơn vay #{loan_id} của hồ sơ ID #{loan.profile_id}.")
        flash(f"Đã duyệt và xác minh tài liệu minh chứng của đơn #{loan_id} thành công!", "success")
    except Exception as e:
        db.session.rollback()
        flash(f"Lỗi khi xác minh tài liệu: {e}", "danger")
    return redirect(url_for('admin'))


@app.route('/admin/uploads/<filename>')
@login_required(role='admin')
def admin_view_upload(filename):
    upload_dir = os.path.join(app.instance_path, 'uploads')
    from flask import send_from_directory
    return send_from_directory(upload_dir, filename)


@app.route('/admin/send_reminders')
@login_required(role='admin')
def send_reminders():
    from datetime import datetime
    now = datetime.utcnow()
    approved_loans = LoanApplication.query.filter_by(status='Approved').all()
    sent_count = 0
    
    for loan in approved_loans:
        paid_this_month = RepaymentLog.query.filter(
            RepaymentLog.loan_id == loan.id,
            db.extract('month', RepaymentLog.payment_date) == now.month,
            db.extract('year', RepaymentLog.payment_date) == now.year
        ).first() is not None
        
        if not paid_this_month:
            profile = loan.profile
            if profile and profile.user:
                rate_monthly = (loan.approved_interest_rate / 12) / 100 if loan.approved_interest_rate else 0
                term = loan.approved_term or loan.requested_term
                if rate_monthly > 0:
                    emi = (loan.approved_limit * 1000000) * (rate_monthly * ((1 + rate_monthly) ** term)) / (((1 + rate_monthly) ** term) - 1)
                else:
                    emi = (loan.approved_limit * 1000000) / term if term > 0 else 0
                    
                subject = f"[Smart Credit] Cảnh báo đáo hạn nợ tháng {now.month} - Khoản vay #{loan.display_code}"
                body = f"""Kính gửi {profile.full_name},
                
Đây là thông báo nhắc nhở tự động từ hệ thống Smart Credit DSS.
Khoản vay #{loan.display_code} của quý khách có kỳ đóng tiền hàng tháng sẽ đáo hạn vào ngày 28/{now.month:02d}/{now.year}.

- Số tiền cần thanh toán kỳ này: {emi:,.0f} VND
- Trạng thái hiện tại: Chưa thanh toán

Vui lòng truy cập Cổng thanh toán tại địa chỉ: http://127.0.0.1:5000/payment để hoàn thành nghĩa vụ thanh toán đúng hạn, giúp duy trì điểm tín dụng FICO tốt và tránh phát sinh nhóm nợ xấu trên hệ thống CIC.

Trân trọng,
Hệ thống Smart Credit DSS"""
                
                try:
                    msg = Message(subject=subject, recipients=[profile.user.email], body=body)
                    mail.send(msg)
                except Exception as email_err:
                    print(f"[Email Mock Reminder] To: {profile.user.email} - Subject: {subject} - Body: {body[:150]}...")
                sent_count += 1
                
    log_admin_activity("Gửi mail nhắc nợ", f"Đã quét và gửi thông báo nhắc nợ kỳ {now.month}/{now.year} tới {sent_count} khách hàng chưa thanh toán.")
    flash(f"Đã thực hiện gửi {sent_count} thư nhắc nợ tự động thành công!", "success")
    return redirect(url_for('admin'))


@app.route('/admin/send_weekly_report')
@login_required(role='admin')
def send_weekly_report():
    user = User.query.get(session['user_id'])
    total_apps = LoanApplication.query.count()
    approved_apps = LoanApplication.query.filter_by(status='Approved').count()
    avg_default_prob = db.session.query(db.func.avg(LoanApplication.default_probability)).scalar() or 0.0
    
    subject = "[Smart Credit DSS] Báo cáo rủi ro danh mục tuần tự động"
    body = f"""Kính gửi Quản trị viên,

Hệ thống Smart Credit DSS tự động tổng hợp báo cáo rủi ro danh mục tuần này:

- Tổng số hồ sơ đăng ký nhận được: {total_apps}
- Số hồ sơ được phê duyệt: {approved_apps} (Tỷ lệ duyệt: { (approved_apps / total_apps * 100) if total_apps > 0 else 0.0:.1f}%)
- Chỉ số rủi ro nợ xấu bình quân toàn hệ thống: {avg_default_prob * 100:.2f}%

Hệ thống hoạt động ổn định và chính sách tín dụng hiện hành đang được áp dụng chính xác.

Trân trọng,
Smart Credit DSS Engine"""
    
    try:
        msg = Message(subject=subject, recipients=[user.email], body=body)
        mail.send(msg)
    except Exception as email_err:
        print(f"[Email Mock Report] To: {user.email} - Subject: {subject} - Body: {body[:250]}...")
        
    log_admin_activity("Gửi báo cáo tuần", f"Đã lập và gửi báo cáo rủi ro hàng tuần cho Admin ({user.email}).")
    flash("Báo cáo tuần đã được gửi thành công!", "success")
    return redirect(url_for('admin'))


@app.route('/admin/chat_advisor', methods=['POST'])
@login_required(role='admin')
def chat_advisor():
    data = request.get_json() or {}
    message = data.get('message', '')
    history = data.get('history', [])
    
    if not message:
        return jsonify({'response': 'Tin nhắn trống.'}), 400
        
    try:
        user_id = session.get('user_id')
        ai_agent = get_ai_agent()
        reply = ai_agent.chat_response(message, history, user_id=user_id, role='admin')
        return jsonify({'response': reply})
    except Exception as e:
        return jsonify({'response': f'Lỗi cố vấn AI: {str(e)}'}), 500


@app.route('/public_check', methods=['GET', 'POST'])
def public_check():
    result = None
    if request.method == 'POST':
        try:
            monthly_income = float(request.form['monthly_income'])
            savings_balance = float(request.form['savings_balance'])
            age = int(request.form['age'])
            employment_status = int(request.form['employment_status'])
            credit_history = int(request.form['credit_history'])
            requested_amount = float(request.form['requested_amount'])
            requested_term = int(request.form['requested_term'])
            existing_monthly_debt = float(request.form.get('existing_monthly_debt', 0.0))
            credit_utilization = float(request.form.get('credit_utilization', 0.0))
            payment_history_score = float(request.form.get('payment_history_score', 100.0))
            number_of_dependents = int(request.form.get('number_of_dependents', 0))
            active_loans_count = int(request.form.get('active_loans_count', 0))
            housing_status = int(request.form.get('housing_status', 1))
            education_level = int(request.form.get('education_level', 1))
            loan_purpose = request.form.get('loan_purpose', 'Consumer')
            
            dss = get_dss_engine()
            decision_data = dss.calculate_loan_decision(
                monthly_income, savings_balance, age, employment_status, credit_history,
                requested_amount, requested_term, existing_monthly_debt, credit_utilization,
                payment_history_score, number_of_dependents, active_loans_count,
                housing_status, education_level, loan_purpose=loan_purpose
            )
            
            score = 600
            if credit_history == 1: score += 120
            else: score -= 150
            dti = existing_monthly_debt / monthly_income if monthly_income > 0 else 0.0
            if dti <= 0.2: score += 50
            elif dti > 0.45: score -= 80
            
            credit_score = max(300, min(850, score))
            
            if credit_score >= 670:
                health_status = "Có khả năng vay cao (Khuyến khích)"
                health_class = "success"
            elif credit_score >= 580:
                health_status = "Có thể xem xét (Yêu cầu tài liệu chứng minh)"
                health_class = "warning"
            else:
                health_status = "Không khuyến khích (Rủi ro cao)"
                health_class = "danger"
                
            result = {
                'decision': decision_data['status'],
                'default_probability': round(decision_data['default_probability'] * 100, 1),
                'approved_limit': decision_data['approved_limit'],
                'approved_interest_rate': decision_data['approved_interest_rate'],
                'approved_term': decision_data.get('approved_term', requested_term),
                'credit_score': credit_score,
                'health_status': health_status,
                'health_class': health_class
            }
        except Exception as e:
            flash(f'Lỗi tính toán tra cứu: {e}', 'danger')
            
    return render_template('public_check.html', result=result)


@app.route('/admin/export_csv')
@login_required(role='admin')
def export_csv():
    import csv
    from io import StringIO
    from flask import Response
    
    all_apps = db.session.query(LoanApplication, CustomerProfile)\
        .join(CustomerProfile, LoanApplication.profile_id == CustomerProfile.id)\
        .order_by(LoanApplication.created_at.desc()).all()
        
    si = StringIO()
    si.write('\ufeff') # UTF-8 BOM
    
    cw = csv.writer(si, delimiter=',', quotechar='"', quoting=csv.QUOTE_MINIMAL)
    cw.writerow(['ID', 'Khách hàng', 'Tuổi', 'Thu nhập (Tr)', 'Mục đích vay', 'Yêu cầu (Tr)', 'Kỳ hạn yêu cầu (Tháng)', 'Xác suất nợ xấu (%)', 'Hạn mức duyệt (Tr)', 'Lãi suất duyệt (%)', 'Kỳ hạn duyệt (Tháng)', 'Trạng thái', 'Lý do từ chối', 'Xác minh tài liệu', 'Ngày nộp'])
    
    for app_rec, profile in all_apps:
        cw.writerow([
            app_rec.id,
            profile.full_name,
            profile.age,
            profile.monthly_income,
            app_rec.loan_purpose_str,
            app_rec.requested_amount,
            app_rec.requested_term,
            round((app_rec.default_probability or 0.0) * 100, 2),
            app_rec.approved_limit or 0.0,
            app_rec.approved_interest_rate or 0.0,
            app_rec.approved_term or 0,
            app_rec.status,
            app_rec.rejection_reason or '',
            'Đã xác minh' if app_rec.document_verified else 'Chưa xác minh',
            app_rec.created_at.strftime('%d/%m/%Y %H:%M')
        ])
        
    output = Response(si.getvalue(), mimetype='text/csv')
    output.headers["Content-Disposition"] = "attachment; filename=danh_sach_don_vay.csv"
    return output


# --- SocketIO Real-time Events (Tính năng 1) ---
from flask_socketio import join_room
from app import socketio

@socketio.on('join_room')
def handle_join_room(data):
    room = data.get('room')
    if room:
        join_room(room)
        print(f"[SocketIO] Client joined room: {room}")



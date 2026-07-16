import requests
import json

def test_credit_api(monthly_income, savings_balance, age, employment_status, credit_history,
                    requested_amount, requested_term=12, existing_monthly_debt=0.0,
                    credit_utilization=0.0, payment_history_score=100.0,
                    number_of_dependents=0, active_loans_count=0,
                    housing_status=1, education_level=1):
    """
    Gửi thông tin hồ sơ khách hàng tới Server Flask thông qua REST API để nhận quyết định tín dụng.
    Phiên bản nâng cấp hỗ trợ đầy đủ 15 đặc trưng tài chính.
    """
    url = "http://127.0.0.1:5000/api/check_credit"
    
    # Chuẩn bị dữ liệu JSON đầy đủ
    payload = {
        "monthly_income": monthly_income,
        "savings_balance": savings_balance,
        "age": age,
        "employment_status": employment_status,
        "credit_history": credit_history,
        "requested_amount": requested_amount,
        "requested_term": requested_term,
        "existing_monthly_debt": existing_monthly_debt,
        "credit_utilization": credit_utilization,
        "payment_history_score": payment_history_score,
        "number_of_dependents": number_of_dependents,
        "active_loans_count": active_loans_count,
        "housing_status": housing_status,
        "education_level": education_level
    }
    
    headers = {
        "Content-Type": "application/json"
    }
    
    print(f"\n[Client] Đang gửi yêu cầu thẩm định lên Server: {url}")
    print(f"[Client] Dữ liệu gửi đi: {json.dumps(payload, indent=2)}")
    
    try:
        # Gửi request POST
        response = requests.post(url, json=payload, headers=headers)
        
        # Kiểm tra mã trạng thái HTTP
        if response.status_code == 200:
            result = response.json()
            print("[Client] Nhận phản hồi từ Server thành công!")
            print(f"[Client] Kết quả thẩm định: {json.dumps(result, indent=2)}")
        else:
            print(f"[Client Error] Server trả về mã lỗi: {response.status_code}")
            print(f"[Client Error] Nội dung: {response.text}")
    except Exception as e:
        print(f"[Client Connection Error] Không thể kết nối tới Server Flask: {e}")
        print("[Client Hint] Đảm bảo Server Flask (run.py) đang hoạt động tại địa chỉ http://127.0.0.1:5000")

if __name__ == "__main__":
    print("=" * 60)
    print("DEMO LẬP TRÌNH MẠNG PYTHON: CLIENT TRUY VẤN DSS SERVER (15 FEATURES)")
    print("=" * 60)
    
    # Trường hợp 1: Khách hàng tốt -> Dự kiến: Approved
    print("\n--- TEST TRƯỜNG HỢP 1: Khách hàng có hồ sơ tốt ---")
    test_credit_api(
        monthly_income=30.0,
        savings_balance=150.0,
        age=32,
        employment_status=2,      # Đã đi làm
        credit_history=1,         # Tín dụng tốt
        requested_amount=100.0,
        requested_term=12,
        existing_monthly_debt=2.0, # Nợ hàng tháng hiện tại: 2 triệu
        credit_utilization=25.0,   # Sử dụng 25% hạn mức thẻ
        payment_history_score=98.5, # Thanh toán đúng hạn 98.5%
        number_of_dependents=1,    # 1 người phụ thuộc
        active_loans_count=1,      # 1 khoản vay đang hoạt động
        housing_status=1,          # Sở hữu riêng
        education_level=1          # Đại học
    )
    
    # Trường hợp 2: Khách hàng rủi ro cao -> Dự kiến: Rejected
    print("\n--- TEST TRƯỜNG HỢP 2: Khách hàng rủi ro cao (Nợ xấu, nợ hiện tại cao, trẻ tuổi) ---")
    test_credit_api(
        monthly_income=8.0,
        savings_balance=5.0,
        age=20,
        employment_status=1,      # Freelancer
        credit_history=0,         # Từng chậm thanh toán CIC
        requested_amount=250.0,    # Yêu cầu vay cao: 250 triệu
        requested_term=12,
        existing_monthly_debt=4.5, # Nợ hiện tại đã là 4.5 triệu (quá cao so với thu nhập 8 triệu)
        credit_utilization=90.0,   # Sử dụng 90% hạn mức thẻ
        payment_history_score=60.0, # Chỉ thanh toán đúng hạn 60%
        number_of_dependents=3,    # 3 người phụ thuộc
        active_loans_count=3,      # 3 khoản vay đang hoạt động
        housing_status=0,          # Nhà thuê
        education_level=0          # Trung học
    )

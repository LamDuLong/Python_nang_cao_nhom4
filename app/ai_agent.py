# -*- coding: utf-8 -*-
import google.generativeai as genai
import os

class CreditAIAgent:
    def __init__(self, api_key=None, model_name='gemini-2.5-flash'):
        # Lấy API Key từ tham số hoặc từ biến môi trường
        self.api_key = api_key or os.environ.get("GEMINI_API_KEY")
        self.enabled = False
        
        if self.api_key:
            try:
                genai.configure(api_key=self.api_key)
                self.model = genai.GenerativeModel(model_name)
                self.enabled = True
                print(f"Đã cấu hình thành công Gemini API với mô hình: {model_name}")
            except Exception as e:
                print(f"Lỗi cấu hình Gemini API với mô hình {model_name}: {e}. Hệ thống sẽ sử dụng phản hồi mẫu.")
        else:
            print("Cảnh báo: Chưa cấu hình GEMINI_API_KEY. Hệ thống sẽ sử dụng phản hồi mẫu.")

    def generate_advisory(self, customer_name, monthly_income, credit_history, savings_balance, 
                          requested_amount, decision_data):
        """
        Tạo báo cáo giải trình duyệt vay & lời khuyên tài chính cá nhân hóa cho khách hàng.
        """
        status = decision_data['status']
        p_default = decision_data['default_probability']
        approved_limit = decision_data['approved_limit']
        approved_rate = decision_data['approved_interest_rate']
        
        credit_history_str = "Tốt" if credit_history == 1 else "Có nợ xấu trước đó hoặc chưa tốt"
        
        # Nếu không có API Key, sử dụng thuật toán sinh văn bản mẫu (Rule-based template)
        if not self.enabled:
            return self._generate_fallback_advisory(
                customer_name, monthly_income, credit_history_str, savings_balance, 
                requested_amount, status, p_default, approved_limit, approved_rate
            )
            
        # Tạo prompt chi tiết cho Gemini
        prompt = f"""
Bạn là một chuyên viên Chăm sóc khách hàng (CSKH) và Cố vấn tài chính chuyên nghiệp của Ngân hàng số Smart Credit.
Nhiệm vụ của bạn là viết một thư phản hồi và tư vấn tài chính cá nhân hóa gửi tới khách hàng, dựa trên kết quả thẩm định tự động từ hệ thống DSS của chúng tôi.

HÃY TUÂN THỦ NGHIÊM NGẶT CÁC QUY TẮC PHONG CÁCH SAU:
1. GIỌNG VĂN: Ấm áp, niềm nở, lịch sự, tận tình và chuyên nghiệp của một người đại diện chăm sóc khách hàng thực thụ. X xưng hô thân thiện (ví dụ: "Chào Anh/Chị [Tên khách hàng]", "Chúng tôi", "Ngân hàng số Smart Credit").
2. ĐỊNH DẠNG DANH SÁCH: TUYỆT ĐỐI KHÔNG sử dụng ký tự dấu sao (*) để tạo gạch đầu dòng hay danh sách (ví dụ: không dùng * dòng 1, * dòng 2). Thay vào đó, hãy sử dụng các số thứ tự rõ ràng (ví dụ: "1.", "2.", "3.") hoặc sử dụng các biểu tượng emoji thân thiện (như 🔹, ✔️, 📌) làm ký tự phân tách đầu dòng.
3. KHÔNG sử dụng các ký tự Markdown thô như ** để bôi đậm từ ngữ nếu nó nằm cạnh dấu gạch đầu dòng thô. Hãy viết đoạn văn tự nhiên, ngắt dòng rõ ràng bằng các phím xuống dòng để giao diện hiển thị thoáng đãng, dễ đọc.

THÔNG TIN KHÁCH HÀNG:
- Họ tên khách hàng: {customer_name}
- Thu nhập hàng tháng: {monthly_income} triệu VND
- Lịch sử tín dụng: {credit_history_str}
- Số dư tiết kiệm hiện tại: {savings_balance} triệu VND
- Số tiền yêu cầu vay: {requested_amount} triệu VND

KẾT QUẢ THẨM ĐỊNH TỰ ĐỘNG (DSS):
- Trạng thái phê duyệt: {status} (Approved - Duyệt / Rejected - Từ chối)
- Xác suất rủi ro nợ xấu: {p_default:.2%}
- Hạn mức được duyệt tối đa: {approved_limit} triệu VND
- Lãi suất đề xuất hàng năm: {approved_rate}%

YÊU CẦU NỘI DUNG SOẠN THẢO:
1. Nếu hồ sơ được Duyệt (Approved):
   - Chúc mừng khách hàng nồng nhiệt. Giải thích lý do hồ sơ của họ được duyệt một cách dễ hiểu (ví dụ: nhờ họ duy trì lịch sử tín dụng sạch và nguồn thu nhập ổn định).
   - Đưa ra 3 lời khuyên tài chính thiết thực về cách quản trị khoản vay này (vạch ra kế hoạch trả nợ hàng tháng, cân nhắc chi tiêu hợp lý, trích lập tiết kiệm).
2. Nếu hồ sơ bị Từ chối (Rejected):
   - Gửi lời xin lỗi chân thành. Giải thích lý do hồ sơ chưa đạt chuẩn một cách khéo léo và tích cực (do chỉ số rủi ro tín dụng hiện tại chưa tối ưu).
   - Đưa ra 3 lời khuyên cụ thể giúp họ cải thiện điểm tín dụng (như cơ cấu lại các khoản nợ cũ, tích lũy thêm tiết kiệm, chứng minh dòng tiền ổn định) và khuyến khích họ gửi lại yêu cầu sau 3 tháng.
"""
        try:
            response = self.model.generate_content(prompt)
            return response.text
        except Exception as e:
            print(f"Lỗi khi gọi Gemini API: {e}. Đang chuyển sang phản hồi mẫu.")
            return self._generate_fallback_advisory(
                customer_name, monthly_income, credit_history_str, savings_balance, 
                requested_amount, status, p_default, approved_limit, approved_rate
            )

    def _generate_fallback_advisory(self, customer_name, monthly_income, credit_history_str, savings_balance, 
                                    requested_amount, status, p_default, approved_limit, approved_rate):
        """
        Sinh thư tư vấn mẫu chất lượng cao phòng trường hợp không có API Key của Gemini.
        """
        if status == 'Approved':
            return f"""Chào Anh/Chị {customer_name},

Chúng tôi rất vui mừng thông báo rằng hồ sơ đăng ký vay vốn của Anh/Chị đã được phê duyệt thành công bởi Hệ thống hỗ trợ ra quyết định tự động của Ngân hàng số Smart Credit.

Chi tiết khoản vay được duyệt gửi đến Anh/Chị:
🔹 Hạn mức tối đa được duyệt: {approved_limit} triệu VND (Số tiền yêu cầu vay: {requested_amount} triệu VND)
🔹 Lãi suất đề xuất hàng năm: {approved_rate}% / năm
🔹 Chỉ số rủi ro hồ sơ (mô hình ML): {p_default:.2%} (Nằm trong ngưỡng an toàn)

Lý do phê duyệt:
Anh/Chị sở hữu nguồn thu nhập hàng tháng ổn định ({monthly_income} triệu VND) kết hợp với lịch sử tín dụng {credit_history_str} và có số dư tích lũy khả quan ({savings_balance} triệu VND). Đây là nền tảng tài chính rất lành mạnh để đảm bảo khả năng hoàn trả khoản vay đúng hạn.

Để hỗ trợ quản lý tài chính tốt nhất, dưới đây là 3 lời khuyên từ Trợ lý Tài chính AI:
1. Lập ngân sách trả nợ ưu tiên: Hãy trích ra khoảng 20% - 30% thu nhập hàng tháng ngay sau khi nhận lương để chuẩn bị cho khoản thanh toán định kỳ, tránh rơi vào trạng thái trễ hạn.
2. Sử dụng khoản vay đúng mục đích: Chỉ sử dụng số tiền được duyệt đúng như mục tiêu ban đầu để tạo ra giá trị bền vững hoặc giải quyết nhu cầu cấp thiết, hạn chế chi tiêu tiêu dùng phát sinh.
3. Tích lũy quỹ dự phòng: Trong thời gian trả nợ, Anh/Chị nên duy trì và tích lũy thêm số dư tiết kiệm để làm bệ đỡ tài chính cho các tình huống phát sinh ngoài ý muốn.

Cảm ơn Anh/Chị đã tin tưởng dịch vụ của chúng tôi. Hướng dẫn giải ngân chi tiết sẽ được gửi tới Anh/Chị trong ít phút.

Trân trọng,
Đội ngũ Chăm sóc khách hàng Ngân hàng số Smart Credit."""
        else:
            return f"""Chào Anh/Chị {customer_name},
 
Chúng tôi rất tiếc phải thông báo rằng yêu cầu vay vốn trị giá {requested_amount} triệu VND của Anh/Chị chưa thể được phê duyệt tại thời điểm này.
 
Lý do từ chối:
Dựa trên phân tích tự động từ mô hình học máy (ML Pipeline), chỉ số rủi ro nợ xấu của hồ sơ ở mức {p_default:.2%} (vượt quá ngưỡng quy định). Các yếu tố ảnh hưởng chính bao gồm lịch sử tín dụng {credit_history_str} và tỷ lệ số dư tích lũy hiện tại ({savings_balance} triệu VND) chưa đủ để bù đắp các biến động rủi ro tài chính khi phát sinh thêm khoản nợ.
 
Dưới đây là 3 lời khuyên cải thiện điểm tín dụng từ Trợ lý Tài chính AI giúp Anh/Chị chuẩn bị tốt hơn:
1. Cơ cấu lại các khoản nợ cũ: Anh/Chị nên kiểm tra lại các khoản thanh toán trễ hạn ở các tổ chức tín dụng khác (nếu có) và tất toán chúng hoàn toàn để làm sạch lịch sử CIC.
2. Tích lũy thêm tài sản: Cố gắng nâng cao số dư tài khoản tiết kiệm của mình để tạo dựng niềm tin về khả năng tự chủ tài chính dự phòng trong tương lai.
3. Đăng ký lại sau 90 ngày: Tiếp tục duy trì nguồn thu nhập ổn định và cải thiện hai yếu tố trên. Hệ thống của chúng tôi luôn sẵn sàng đánh giá lại hồ sơ của Anh/Chị khi các chỉ số tài chính tốt lên.
 
Chúc Anh/Chị sớm tối ưu hóa được tình hình tài chính của mình và sớm quay lại với Smart Credit.
 
Trân trọng,
Đội ngũ Chăm sóc khách hàng Ngân hàng số Smart Credit."""

    def _get_customer_context(self, user_id):
        if not user_id:
            return "Không có thông tin định danh khách hàng."
        
        try:
            from flask import current_app
            from app.models import db, User, CustomerProfile, LoanApplication
            
            with current_app.app_context():
                user = User.query.get(user_id)
                if not user:
                    return "Không tìm thấy thông tin tài khoản người dùng."
                
                profile = user.profile
                if not profile:
                    return f"Tài khoản: {user.username} (Chưa tạo hồ sơ tài chính cá nhân)."
                
                context = f"""=== THÔNG TIN KHÁCH HÀNG THỰC TẾ (DATABASE) ===
- Họ và tên: {profile.full_name}
- Tuổi: {profile.age}
- Trình độ học vấn: {profile.education_level_str}
- Tình trạng việc làm: {profile.employment_status_str}
- Thu nhập hàng tháng: {profile.monthly_income} triệu VND
- Tiền tiết kiệm tích lũy: {profile.savings_balance} triệu VND
- Lịch sử tín dụng: {"Tốt (CIC Sạch)" if profile.credit_history == 1 else "Từng có nợ xấu/CIC chưa tốt"}
- Gánh nặng nợ hiện tại hàng tháng: {profile.existing_monthly_debt} triệu VND
- Tỷ lệ sử dụng hạn mức tín dụng: {profile.credit_utilization}%
- Số người phụ thuộc: {profile.number_of_dependents}
- Xếp hạng VIP hiện tại: Hạng {profile.vip_tier_str} (Giảm {profile.vip_discount}% lãi suất năm)

=== DANH SÁCH HỒ SƠ VAY CỦA BẠN ===
"""
                apps = LoanApplication.query.filter_by(profile_id=profile.id).order_by(LoanApplication.created_at.desc()).all()
                if not apps:
                    context += "Bạn chưa nộp bất kỳ đơn đăng ký vay nào trên hệ thống.\n"
                else:
                    for idx, app in enumerate(apps, 1):
                        context += f"{idx}. Đơn vay #{app.display_code}:\n"
                        context += f"   - Ngày tạo: {app.created_at.strftime('%d/%m/%Y %H:%M')}\n"
                        context += f"   - Số tiền yêu cầu: {app.requested_amount} triệu VND trong {app.requested_term} tháng\n"
                        context += f"   - Mục đích vay: {app.loan_purpose_str}\n"
                        context += f"   - Trạng thái duyệt: {app.status}\n"
                        if app.status == 'Approved':
                            context += f"     * Hạn mức duyệt: {app.approved_limit} triệu VND\n"
                            context += f"     * Lãi suất duyệt: {app.approved_interest_rate}%/năm\n"
                            context += f"     * Kỳ hạn duyệt: {app.approved_term} tháng\n"
                        elif app.status == 'Rejected':
                            context += f"     * Lý do từ chối: {app.rejection_reason}\n"
                        
                        # Trả nợ
                        repayments = app.repayments
                        if repayments:
                            total_paid = sum(r.amount_paid for r in repayments)
                            total_paid_str = f"{total_paid:,.0f}"
                            context += f"   - Lịch sử đóng tiền: Đã thanh toán tổng cộng {total_paid_str} VND\n"
                            for rep in repayments:
                                amt_str = f"{rep.amount_paid:,.0f}"
                                context += f"     + Ngày {rep.payment_date.strftime('%d/%m/%Y')}: Đã đóng {amt_str} VND ({rep.payment_method})\n"
                        else:
                            if app.status == 'Approved':
                                context += "   - Lịch sử đóng tiền: Chưa có khoản đóng nào\n"
                        context += "\n"
                return context
        except Exception as e:
            return f"Không thể kết xuất thông tin khách hàng từ DB: {str(e)}"

    def _get_admin_context(self):
        try:
            from flask import current_app
            from app.models import db, LoanApplication, RepaymentLog, CustomerProfile
            from app.ml_engine import load_credit_policy
            
            with current_app.app_context():
                policy = load_credit_policy()
                total_apps = LoanApplication.query.count()
                approved_apps = LoanApplication.query.filter_by(status='Approved').count()
                rejected_apps = LoanApplication.query.filter_by(status='Rejected').count()
                pending_apps = LoanApplication.query.filter_by(status='Pending').count()
                
                # Thống kê giải ngân
                loans_approved = LoanApplication.query.filter_by(status='Approved').all()
                total_disbursed = sum((app.approved_limit or 0) for app in loans_approved) # triệu VND
                
                # Thống kê thu hồi
                total_repaid = db.session.query(db.func.sum(RepaymentLog.amount_paid)).scalar() or 0.0 # VND
                
                # Lấy 3 đơn mới nhất
                recent_apps = LoanApplication.query.order_by(LoanApplication.created_at.desc()).limit(3).all()
                
                max_risk_pct = policy['max_risk_threshold'] * 100
                max_dti_pct = policy['max_dti_limit'] * 100
                base_rate_pct = policy['base_rate'] * 100
                
                total_repaid_str = f"{total_repaid:,.0f}"
                
                context = f"""=== CHÍNH SÁCH TÍN DỤNG NỘI BỘ ===
- Ngưỡng rủi ro nợ xấu tối đa cho phép: {round(max_risk_pct, 1)}%
- Giới hạn tỷ lệ nợ trên thu nhập (DTI) tối đa: {round(max_dti_pct, 1)}%
- Lãi suất cơ bản hàng năm: {round(base_rate_pct, 1)}%

=== BÁO CÁO THỐNG KÊ TOÀN HỆ THỐNG THỜI GIAN THỰC (DATABASE) ===
- Tổng số đơn đăng ký vay đã tiếp nhận: {total_apps} đơn
- Số lượng đơn đã được Phê duyệt (Approved): {approved_apps} đơn
- Số lượng đơn đã bị Từ chối (Rejected): {rejected_apps} đơn
- Số lượng đơn đang chờ duyệt (Pending): {pending_apps} đơn
- Tổng số tiền đề xuất giải ngân: {total_disbursed} triệu VND
- Tổng số tiền nợ đã thu hồi được (thanh toán kỳ nợ): {total_repaid_str} VND

=== 3 ĐƠN ĐĂNG KÝ VAY MỚI NHẤT TRÊN HỆ THỐNG ===
"""
                if not recent_apps:
                    context += "Không có đơn vay nào gần đây.\n"
                else:
                    for idx, app in enumerate(recent_apps, 1):
                        profile = app.profile
                        name = profile.full_name if profile else "Không rõ"
                        prob_str = f"{app.default_probability:.2%}" if app.default_probability is not None else 'N/A'
                        context += f"{idx}. Đơn #{app.display_code} - Khách hàng: {name}:\n"
                        context += f"   - Số tiền yêu cầu: {app.requested_amount} triệu VND ({app.status})\n"
                        context += f"   - Điểm FICO dự đoán rủi ro (ML): {prob_str}\n"
                        context += f"   - Ngày gửi: {app.created_at.strftime('%d/%m/%Y %H:%M')}\n\n"
                        
                return context
        except Exception as e:
            return f"Không thể kết xuất báo cáo thống kê từ DB: {str(e)}"

    def chat_response(self, user_message, chat_history, user_id=None, role='customer'):
        """
        Xử lý hội thoại chat trực tuyến sử dụng GenAI Gemini tích hợp RAG.
        """
        # 1. Truy xuất Ngữ cảnh dựa theo Vai trò (Retrieval)
        if role == 'admin':
            retrieved_context = self._get_admin_context()
        else:
            retrieved_context = self._get_customer_context(user_id)

        # Nếu không có API Key, sử dụng bộ trả lời tự động dựa trên quy tắc từ khóa (đã thông minh hóa bằng RAG)
        if not self.enabled:
            return self._generate_fallback_chat_reply(user_message, retrieved_context, role)
            
        # Xây dựng chuỗi lịch sử hội thoại dạng văn bản
        history_text = ""
        for msg in chat_history:
            role_val = msg.get("sender") or msg.get("role")
            content_val = msg.get("text") or msg.get("content")
            
            sender = "Khách hàng" if role_val in ["user", "customer"] else "Trợ lý CSKH"
            if content_val:
                history_text += f"{sender}: {content_val}\n"

        # Thiết lập prompt động theo vai trò người chat
        if role == 'admin':
            prompt = f"""
Bạn là Trợ lý AI cố vấn chính sách và nghiệp vụ nội bộ của ngân hàng Smart Credit.
Dưới đây là BÁO CÁO THỐNG KÊ THỜI GIAN THỰC từ cơ sở dữ liệu hệ thống (RAG Context):
{retrieved_context}

Nhiệm vụ của bạn là hỗ trợ nhân viên/Admin phân tích dữ liệu, trả lời các thắc mắc về tình hình vận hành của hệ thống, hoặc tư vấn quy chế tín dụng nội bộ.
Hãy trả lời chuyên nghiệp, chính xác, ngắn gọn bằng tiếng Việt.

LỊCH SỬ CUỘC TRÒ CHUYỆN:
{history_text}
Khách hàng: {user_message}
Trợ lý CSKH:
"""
        else:
            prompt = f"""
Bạn là một nhân viên Chăm sóc Khách hàng (CSKH) AI thông minh và tận tâm của ngân hàng số Smart Credit DSS.
Dưới đây là THÔNG TIN THỰC TẾ của Khách hàng hiện tại được truy xuất an toàn từ cơ sở dữ liệu (RAG Context):
{retrieved_context}

Nhiệm vụ của bạn là sử dụng thông tin trên để hỗ trợ khách hàng. 
Ví dụ: 
- Nếu họ hỏi về tình trạng đơn vay, hãy kiểm tra danh sách đơn vay phía trên để trả lời rõ trạng thái, mã đơn vay, hạn mức, lãi suất.
- Nếu họ hỏi về ưu đãi VIP, hãy lấy hạng VIP hiện tại để trả lời mức giảm lãi suất tương ứng.
Hãy trả lời lịch sự, thân thiện, chuyên nghiệp, ngắn gọn và chính xác bằng tiếng Việt.

LỊCH SỬ CUỘC TRÒ CHUYỆN:
{history_text}
Khách hàng: {user_message}
Trợ lý CSKH:
"""
        try:
            response = self.model.generate_content(prompt)
            return response.text
        except Exception as e:
            print(f"Lỗi gọi Gemini trong Chatbot RAG: {e}")
            return self._generate_fallback_chat_reply(user_message, retrieved_context, role)
            
    def _generate_fallback_chat_reply(self, user_message, retrieved_context, role='customer'):
        """
        Sinh câu trả lời mẫu chất lượng cao dựa trên từ khóa kết hợp RAG ngữ cảnh.
        """
        msg = user_message.lower()
        
        if role == 'admin':
            if "hồ sơ" in msg or "đơn vay" in msg or "thống kê" in msg:
                return f"Báo cáo nhanh từ hệ thống:\n{retrieved_context}\nBạn cần hỗ trợ xử lý đơn vay cụ thể nào không?"
            elif "tiền" in msg or "thanh toán" in msg or "thu hồi" in msg:
                return f"Thống kê tài chính hiện tại:\n{retrieved_context}\nHãy kiểm tra bảng Repayments để xem danh sách chi tiết."
            else:
                return "Chào Admin. Tôi là Trợ lý cố vấn nội bộ. Hệ thống DSS đang vận hành ổn định. Các thông số thống kê mới nhất:\n" + retrieved_context
        
        # Khách hàng
        if "lãi suất" in msg or "lai suat" in msg:
            if "VIP" in retrieved_context or "Hạng" in retrieved_context:
                vip_line = [line for line in retrieved_context.split('\n') if "VIP" in line]
                vip_str = vip_line[0] if vip_line else ""
                return f"Dựa trên hồ sơ của bạn: {vip_str}. Hệ thống đề xuất mức lãi suất ưu đãi dao động từ 5.5% đến 20% hàng năm tùy thuộc vào điểm rủi ro và hạng VIP của bạn."
            return "Dự án Smart Credit DSS đề xuất mức lãi suất ưu đãi dao động từ 5.5% đến 20% hàng năm, được tính toán tự động dựa trên mức độ rủi ro tín dụng của hồ sơ bạn."
        elif "thủ tục" in msg or "quy trình" in msg or "vay thế nào" in msg:
            return "Để đăng ký vay, bạn vui lòng chọn mục 'Nộp Hồ Sơ Vay' trên thanh Menu, điền đầy đủ 15 thông tin tài chính cá nhân. Hệ thống DSS sẽ duyệt tự động trong 3 giây!"
        elif "điểm tín dụng" in msg or "nợ xấu" in msg:
            return "Để cải thiện điểm tín dụng, bạn nên thanh toán đúng hạn các khoản vay cũ, giảm tỷ lệ sử dụng thẻ tín dụng dưới 30% và tích lũy thêm số dư tiết kiệm."
        elif "chức năng" in msg or "làm được gì" in msg:
            return "Hệ thống Smart Credit DSS cung cấp 3 chức năng chính: 1. Thẩm định phê duyệt hồ sơ vay tự động; 2. Quản lý danh mục khoản vay & dư nợ; 3. Giả lập kế hoạch trả nợ (EMI) bằng biểu đồ khấu hao."
        elif "duyệt" in msg or "trạng thái" in msg or "hồ sơ của tôi" in msg or "đơn vay của tôi" in msg or "mã" in msg:
            if "=== DANH SÁCH HỒ SƠ VAY CỦA BẠN ===" in retrieved_context:
                parts = retrieved_context.split("=== DANH SÁCH HỒ SƠ VAY CỦA BẠN ===")
                if len(parts) > 1 and parts[1].strip() and "Bạn chưa nộp" not in parts[1]:
                    return f"Dưới đây là thông tin các đơn vay của bạn được tìm thấy trong hệ thống:\n{parts[1].strip()}"
            return "Bạn chưa nộp bất kỳ đơn đăng ký vay nào trên hệ thống hoặc hồ sơ chưa được cập nhật. Bạn có thể chọn mục 'Nộp Hồ Sơ Vay' để đăng ký nhé."
        else:
            name = "bạn"
            for line in retrieved_context.split('\n'):
                if "Họ và tên:" in line:
                    name = line.split("Họ và tên:")[1].strip()
                    break
            return f"Xin chào {name}! Tôi là Trợ lý CSKH AI của Smart Credit. Tôi có thể giúp gì cho bạn hôm nay? Bạn có thể hỏi về tình trạng hồ sơ vay, hạng VIP ưu đãi, lãi suất hoặc cách thức trả nợ."

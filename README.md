# Smart Credit DSS - Hệ Thống Hỗ Trợ Quyết Định Tín Dụng Thông Minh

Dự án này là hệ thống hỗ trợ ra quyết định tín dụng tự động (Decision Support System - DSS) tích hợp công nghệ Học Máy (AutoML - lựa chọn Gradient Boosting/Random Forest) để đánh giá rủi ro nợ xấu, tối ưu hóa hạn mức vay & lãi suất (Prescriptive Model) kết hợp Trợ lý Generative AI (Gemini) để tư vấn tài chính cá nhân hóa và tự động hóa gửi thông báo qua Email (Flask-Mail). Giao diện tối ưu hóa theo phong cách hiện đại Glassmorphism và Dark Mode, tương thích hoàn hảo trên các thiết bị di động.



---

## 🛠️ Công Nghệ Sử Dụng

1. **Backend**: Flask Web Framework (Python 3.14+).
2. **Database**: MySQL (kết nối qua SQLAlchemy & PyMySQL) - Tích hợp hệ thống tự động phát hiện và chuyển đổi sang SQLite dự phòng (`sqlite:///credit_dss.db`) kèm khả năng tự di cư (Migration) cấu trúc cột động khi cập nhật.
3. **Machine Learning**: Scikit-Learn (Gradient Boosting, Random Forest, AdaBoost, Decision Tree, Logistic Regression), Pandas, NumPy, Matplotlib, Seaborn.
4. **Generative AI**: Google Gemini AI API SDK (`google-generativeai`).
5. **Email Service**: Flask-Mail (gửi thông báo kèm thư tư vấn, nhắc nợ tự động và báo cáo danh mục qua SMTP).
6. **Frontend**: Bootstrap 5, FontAwesome 6, Chart.js (vẽ biểu đồ thống kê đa chiều), Custom CSS (Glassmorphism, Dark Mode, Light Mode Theme Switcher).

---

## 📂 Cấu Trúc Thư Mục Dự Án

```text
Project/
├── .venv/                      # Môi trường ảo Python (Virtual Environment)
├── app/                        # Thư mục chứa mã nguồn ứng dụng web Flask
│   ├── static/                 # Tài nguyên tĩnh
│   │   └── css/
│   │       └── style.css       # File định kiểu giao diện hiện đại (Dark-mode & Light-mode)
│   ├── templates/              # Các giao diện HTML (Jinja2 Templates)
│   │   ├── admin.html          # Dashboard quản trị tích hợp biểu đồ Chart.js, Heatmap & Cố vấn AI
│   │   ├── apply.html          # Form khách hàng đăng ký vay vốn đính kèm tài liệu minh chứng
│   │   ├── base.html           # Khung layout chung tích hợp công tắc chuyển đổi màu theme
│   │   ├── dashboard.html      # Dashboard khách hàng hiển thị FICO, Lịch sử vay và Lý do từ chối
│   │   ├── login.html          # Trang đăng nhập
│   │   ├── public_check.html   # Công cụ tự tra cứu hạn mức & rủi ro tín dụng công khai
│   │   └── register.html       # Trang đăng ký tài khoản mới
│   ├── __init__.py             # Khởi tạo ứng dụng Flask, cấu hình mail, db, tự động di cư
│   ├── ai_agent.py             # Lớp tích hợp Gemini AI sinh thư tư vấn tài chính cá nhân hóa
│   ├── ml_engine.py            # Lớp xử lý ML dự báo rủi ro & thuật toán quyết định hạn mức
│   ├── models.py               # Khai báo các bảng CSDL SQLAlchemy (User, Profile, Application, Repayment, AuditLog) & sinh mã hồ sơ vay tự động
│   └── routes.py               # Xử lý luồng nghiệp vụ, view điều hướng & REST API endpoint
├── Báo cáo/                    # Thư mục lưu tài liệu báo cáo thuyết minh (.docx)
├── CodeDemo/                   # Các file code ví dụ, tham khảo trong quá trình làm
├── Data/                       # Thư mục lưu dữ liệu phục vụ nghiên cứu
├── instance/
│   └── uploads/                # Thư mục lưu trữ tài liệu ảnh/PDF đính kèm bảo mật của khách hàng
├── models/                     # Thư mục chứa file credit_model.pkl sau khi train
├── client_demo.py              # Script giả lập Client gọi REST API của Server
├── config.py                   # Cấu hình tham số hệ thống (DB, Mail, API Key)
├── database_setup.sql          # Script khởi tạo cơ sở dữ liệu MySQL ban đầu
├── requirements.txt            # Danh sách các thư viện Python cần cài đặt
├── run.py                      # File khởi chạy ứng dụng chính (Entry Point)
├── train_ml.py                 # Script huấn luyện mô hình ML trên dữ liệu giả lập
└── train_credit_model.ipynb    # Jupyter Notebook huấn luyện mô hình học máy trực quan
```

---

## 🚀 Hướng Dẫn Cài Đặt và Khởi Chạy Dự Án

### ⚡ Cách nhanh nhất: Chạy tự động bằng 1-Click
Trong thư mục dự án đã có sẵn file tự động [run_project.bat](file:///d:/Filepersonal/Project/run_project.bat). Bạn chỉ cần:
1. Nhấp đúp chuột (Double-click) vào file **`run_project.bat`**.
2. File script sẽ tự động kích hoạt môi trường ảo `.venv`, kiểm tra và tự động huấn luyện mô hình (nếu chưa có file model) và khởi động Web Server Flask.
3. Sau đó, mở trình duyệt và truy cập **[http://127.0.0.1:5000](http://127.0.0.1:5000)**.

---

### 🛠️ Cách thủ công từng bước

### Bước 1: Kích hoạt môi trường ảo Python (`venv`)
Mở **PowerShell** hoặc **Command Prompt** tại thư mục dự án và chạy lệnh:
*   **Trong PowerShell:**
    ```powershell
    .venv\Scripts\Activate.ps1
    ```
*   **Trong Command Prompt:**
    ```cmd
    .venv\Scripts\activate.bat
    ```

### Bước 2: Cài đặt các thư viện cần thiết
```bash
pip install -r requirements.txt
```

### Bước 3: Thiết lập Cơ sở dữ liệu MySQL
1. Mở phần mềm quản lý MySQL tạo mới một CSDL có tên là `credit_dss`:
   ```sql
   CREATE DATABASE credit_dss CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
   ```
2. Cập nhật tài khoản MySQL của bạn vào file [config.py](file:///d:/Filepersonal/Project/config.py) (dòng 10 - 11) nếu tài khoản khác mặc định.

*(Lưu ý: Hệ thống đã thiết lập cơ chế dự phòng tự động chuyển đổi sang SQLite cục bộ `credit_dss.db` nếu kết nối MySQL thất bại, giúp ứng dụng chạy Offline ngay lập tức).*

### Bước 4: Huấn luyện mô hình Học Máy
```bash
python train_ml.py
```

### Bước 5: Khởi chạy Ứng dụng Web Flask
```bash
python run.py
```
*   Tài khoản Admin quản trị mặc định: **`admin`** / **`admin123`**

---

### 🐳 Cách 3: Đóng gói và chạy bằng Docker (Khuyên dùng khi báo cáo đồ án)
Đóng gói Docker giúp dự án chạy độc lập trong "container" biệt lập, tự động thiết lập Python, cài đặt thư viện và khởi tạo cơ sở dữ liệu MySQL mà không cần cài đặt thủ công bất kỳ thứ gì trên máy chủ vật lý (tránh hoàn toàn lỗi xung đột môi trường "Works on my machine").

**Yêu cầu:** Máy tính đã cài đặt **Docker Desktop** và đang hoạt động.

**Các bước thực hiện:**
1. Mở terminal tại thư mục dự án và chạy lệnh build & khởi chạy hệ thống:
   ```bash
   docker-compose up --build
   ```
2. Docker sẽ tự động:
   * Tải ảnh hệ điều hành rút gọn Python & MySQL.
   * Cài đặt toàn bộ thư viện trong `requirements.txt`.
   * Tự động huấn luyện mô hình học máy `train_ml.py` bên trong container.
   * Khởi chạy cơ sở dữ liệu MySQL bảo mật và liên kết ứng dụng web Flask vào cổng `5000`.
3. Truy cập trình duyệt tại địa chỉ: **[http://127.0.0.1:5000](http://127.0.0.1:5000)**.
4. Để dừng ứng dụng, nhấn tổ hợp phím `Ctrl + C` trên cửa sổ terminal hoặc chạy lệnh:
   ```bash
   docker-compose down
   ```

---

## 🧪 Hướng Dẫn Kiểm Thử REST API (Network Client-Server)
1. Đảm bảo ứng dụng web Flask vẫn đang chạy.
2. Mở một terminal mới (đã kích hoạt môi trường ảo `.venv`).
3. Khởi chạy file client giả lập:
   ```bash
   python client_demo.py
   ```

---

## 📉 Các Chức Năng & Nâng Cấp Vượt Trội Của Hệ Thống (Trọn Bộ 10+)

Hệ thống được phát triển tích hợp đầy đủ các chức năng hỗ trợ ra quyết định thông minh toàn diện, giao diện mượt mà và các tính năng bổ trợ chuyên nghiệp:

### 1. 🔔 Thông báo tín dụng Real-time (WebSocket)
*   Tích hợp `Flask-SocketIO` thiết lập kênh kết nối hai chiều thời gian thực.
*   Khi Admin thay đổi trạng thái hồ sơ (Phê duyệt/Từ chối), khách hàng nhận thông báo nổi Pop-up Toast tức thì tại trang cá nhân mà không cần F5 tải lại trang.

### 📄 2. Xuất báo cáo PDF thẩm định chuyên nghiệp
*   Sử dụng thư viện `ReportLab` kết xuất báo cáo thẩm định chính thức định dạng PDF chất lượng cao.
*   Báo cáo hỗ trợ font tiếng Việt Unicode đầy đủ, chứa thông số điểm FICO, hạn mức duyệt, lãi suất, kỳ hạn tối ưu, thư tư vấn tài chính sinh ra từ AI và chữ ký số xác nhận tự động của ngân hàng.

### 📊 3. Phân tích kịch bản "What-If" (Simulator nâng cao)
*   Cho phép khách hàng giả định đồng thời 3 kịch bản vay khác nhau để so sánh song song.
*   Tính toán thời gian thực các chỉ số: Số tiền đóng mỗi kỳ (EMI), Tổng số lãi phải trả, Điểm xác suất rủi ro nợ xấu từ ML và đề xuất an toàn từ hệ thống DSS.

### 🌐 4. Hỗ trợ đa ngôn ngữ động (VI / EN)
*   Thêm công tắc chuyển đổi ngôn ngữ Việt / Anh ngay trên Navbar chính.
*   Dịch chuyển đổi tức thì toàn bộ thanh điều hướng, tiêu đề và menu bằng từ điển client-side lưu trữ trong `localStorage` mà không làm tải lại trang.

### 📈 5. Dashboard lọc thống kê theo thời gian (Trend Analysis)
*   Admin có thể lựa chọn khoảng thời gian phân tích dữ liệu (7 ngày, 30 ngày, quý này, năm nay, toàn bộ thời gian).
*   Toàn bộ biểu đồ Chart.js (Donut, Bar, Line), báo cáo danh số giải ngân và ma trận nhiệt rủi ro tự động cập nhật khớp với mốc thời gian đã chọn.

### ⭐ 6. Đánh giá & Phản hồi chất lượng dịch vụ (CSAT)
*   Khách hàng có thể chấm điểm 1-5 sao và viết nhận xét sau khi nhận quyết định phê duyệt/từ chối tín dụng.
*   Hệ thống tự động tính điểm hài lòng trung bình (CSAT) hiển thị trực quan kèm danh sách nhận xét mới nhất trên trang quản trị.

### 🏷️ 7. Phân hạng VIP tự động (Customer VIP Tiers)
*   Tự động xếp hạng khách hàng: Đồng (Bronze), Bạc (Silver), Vàng (Gold), Kim cương (Diamond) dựa trên số dư tiết kiệm hoặc lịch sử thanh toán nợ đúng hạn.
*   Áp dụng giảm trừ lãi suất ưu đãi trực tiếp khi duyệt hồ sơ tín dụng (-0.3% cho hạng Bạc, -0.7% cho hạng Vàng, và -1.2% cho hạng Kim cương).

### 📱 8. Tích hợp mã VietQR động thanh toán 1-Click
*   Khi khách hàng chọn khoản vay cần thanh toán, hệ thống gọi API `img.vietqr.io` sinh mã QR VietQR động.
*   Mã QR tự động chứa sẵn Ngân hàng nhận (Vietcombank), số tài khoản, số tiền đóng (EMI) chính xác và nội dung chuyển khoản tự động (Ví dụ: `PAY LOAN 1`).

### 🧠 9. So sánh đa mô hình học máy (Model Comparison & AutoML)
*   Huấn luyện đồng thời 5 mô hình ML: Random Forest, Gradient Boosting, AdaBoost, Decision Tree, Logistic Regression.
*   Hiển thị bảng so sánh hiệu năng chi tiết (F1-Score, Accuracy, Precision, Recall, AUC-ROC) để chứng minh và giải trình thuật toán tối ưu đã chọn cho DSS.

### 10. Jupyter Notebook minh họa trực quan (`train_credit_model.ipynb`)
*   File notebook trình chiếu chi tiết từng bước: Khai báo thư viện, Xây dựng dữ liệu lai (Hybrid Data) từ Kaggle, Phân tích khám phá dữ liệu (EDA), Đánh giá các mô hình ML và vẽ ma trận nhầm lẫn (Confusion Matrix), thuận tiện để thuyết minh báo cáo đồ án.

### 🆔 11. Mã hồ sơ vay tự động (Loan Code Generator)
*   Mỗi đơn vay khi được tạo sẽ tự động sinh **mã hồ sơ duy nhất** theo định dạng `SC-YYMMDD-XXXX` (Ví dụ: `SC-260702-A9F3`).
*   Mã hồ sơ được hiển thị xuyên suốt hệ thống: Dashboard khách hàng, bảng quản trị Admin, Hợp đồng tín dụng PDF, Email thông báo phê duyệt/từ chối, Email nhắc nợ và thông báo Real-time (SocketIO).
*   Mã được lưu trong cột `loan_code` (UNIQUE) của bảng `loan_applications`, đảm bảo không trùng lặp nhờ cơ chế kiểm tra và sinh lại tự động.

### ✍️ 12. Ghi đè quyết định của hệ thống (Manual Decision Override)
*   Hỗ trợ cơ chế kiểm soát "Human-in-the-loop" của ngân hàng số. Admin có quyền phủ quyết (override) kết quả phê duyệt hoặc từ chối tự động của mô hình học máy.
*   Admin có thể tự điều chỉnh hạn mức thực tế, thay đổi lãi suất áp dụng, kỳ hạn cho vay và thêm ghi chú phê duyệt thủ công (ghi chú này sẽ tự động đính kèm vào nội dung thư tư vấn tài chính gửi khách hàng).

### 📄 13. Hợp đồng tín dụng trực tuyến & Chữ ký số (Digital Contract)
*   Tự động biên soạn hợp đồng tín dụng trực tuyến chi tiết dạng văn bản số khi hồ sơ được duyệt thành công.
*   Tính toán thời gian thực lịch đóng tiền hàng tháng (EMI) phục vụ in ấn.
*   Hợp đồng tích hợp sẵn chữ ký số xác nhận tự động của hệ thống ngân hàng số `SMART CREDIT DSS CORP` và hỗ trợ in ấn/tải xuống tiện lợi.

### 📁 14. Xác minh hồ sơ & Tài liệu đính kèm (Document Verification)
*   Cho phép Admin trực tiếp xem và duyệt các tài liệu minh chứng (CCCD, sao kê lương, sổ tiết kiệm) được tải lên từ phía khách hàng.
*   Khi Admin xác nhận tính hợp lệ, hệ thống cập nhật trạng thái đã xác minh và cập nhật bảng hồ sơ khách hàng.

### 📥 15. Xuất dữ liệu báo cáo ra CSV (Export to CSV)
*   Hỗ trợ Admin xuất báo cáo danh sách toàn bộ hồ sơ đăng ký vay trên hệ thống ra tệp `.csv`.
*   Tích hợp sẵn bộ lọc UTF-8 BOM (`\ufeff`) giúp tệp tin hiển thị chính xác hoàn toàn tiếng Việt Unicode khi mở bằng Microsoft Excel.

### 🖥️ 16. REST API & Script giả lập Client (Python Network)
*   Cung cấp endpoint REST API `/api/check_credit` cho phép các đối tác thứ ba gửi dữ liệu tài chính dạng JSON để thẩm định rủi ro tín dụng nhanh.
*   Tích hợp sẵn file script [client_demo.py](file:///d:/Filepersonal/Project/client_demo.py) kiểm thử gọi API qua mạng, thể hiện rõ mô hình lập trình mạng Client - Server.

### 17. Các tính năng cốt lõi & nâng cấp mới bổ sung:
*   **🇻🇳 Bộ định dạng tiền tệ VND thông minh (format_vnd & formatVndJs):** Tự động chuyển đổi các giá trị hạn mức dạng triệu đồng thô thành định dạng chuẩn tài chính Việt Nam trực quan (Ví dụ: `1296.0` thành **`1 tỷ 296 triệu`**, `100.0` thành **`100 triệu`**) trên toàn bộ hệ thống (Client, Admin, Simulator, SocketIO real-time toast, QR Code).
*   **💬 Tối ưu hóa phản hồi trợ lý AI (CSKH Style):** Tinh chỉnh Prompt chỉ dẫn cho Gemini AI xưng hô chuyên nghiệp, thân thiện dạng chăm sóc khách hàng lịch sự. Hệ thống tự động lọc bỏ các ký tự dấu sao `*` / `**` thô kệch, thay bằng danh sách có cấu trúc đẹp mắt kèm biểu tượng cảm xúc sinh động (`🔹`, `✔️`, `📌`).
*   **🛡️ Phân loại mức rủi ro mục đích vay động (Dynamic Risk Leveling):** Thay vì viết cứng nhãn rủi ro của từng danh mục, hệ thống tự động đánh giá và gán nhãn rủi ro (Thấp, Trung bình, Cao) dựa trên điểm số rủi ro trung bình thực tế của các hồ sơ trong CSDL, giúp bảng thống kê Admin và biểu đồ đường Chart.js phản ánh chuẩn xác 100% dữ liệu thực tế.
*   **💎 Thiết kế màu sắc phân hạng VIP chân thực:** Tùy biến CSS thẻ phân hạng thành viên trong trang cá nhân khớp với tên gọi thực tế: Diamond (Xanh ngọc sáng/Icy Blue), Gold (Vàng kim), Silver (Bạc ánh kim), Bronze (Đồng đỏ/Cam đất) thay vì sử dụng màu đỏ mặc định.
*   **🔑 Hệ thống phục hồi mật khẩu (Forget Password):** Cho phép người dùng lấy lại mật khẩu nhanh chóng thông qua việc nhập tên tài khoản/email để nhận mã khôi phục/mật khẩu mới tự động qua email.
*   **📁 Đơn giản hóa thủ tục chạy thử nghiệm (Optional Documents):** Thiết lập trạng thái các trường tải lên tài liệu minh chứng (CCCD, sao kê lương, sổ tiết kiệm) là tùy chọn (optional) giúp việc đăng ký và chấm điểm thử nghiệm đồ án diễn ra nhanh gọn mà không bắt buộc chuẩn bị tệp minh chứng phức tạp.
*   **🧠 Trợ lý AI kết hợp RAG (Retrieval-Augmented Generation):** Trợ lý CSKH và Cố vấn nội bộ tự động truy vấn dữ liệu thực tế từ Database (thông tin tài chính, trạng thái đơn vay, số dư tích lũy, các mốc thanh toán kỳ nợ, tổng số đơn xử lý toàn hệ thống) để đưa vào context trước khi gửi Gemini AI, đảm bảo trả lời chính xác 100% theo dữ liệu thật của dự án.
*   **✨ Bộ định dạng Markdown động (Chat UI Rich Formatting):** Tự động phân tích cú pháp Markdown từ AI trên giao diện chat (bold text, dividers, bullet points, headers) giúp hiển thị câu trả lời rõ ràng, trực quan, có cấu trúc gọn gàng và thẩm mỹ cao.
*   **📂 Duyệt tài liệu minh chứng đính kèm:** Tải và xem trực tiếp tài liệu gốc CCCD, sao kê lương, sổ tiết kiệm và phê duyệt xác thực.
*   **⏰ Gửi email nhắc nợ & báo cáo tuần:** Gửi thông báo định kỳ tự động qua SMTP Mail Server.
*   **📋 Nhật ký thao tác Admin (Audit Log):** Ghi nhật ký bảo mật mọi hành động quản trị của Admin.

---

## 🧠 Các Mô Hình Sử Dụng Trong Hệ Thống (Models Architecture)

Hệ thống kết hợp tổng cộng **7 mô hình** được chia thành **3 nhóm vai trò** cốt lõi nhằm giải quyết bài toán hỗ trợ ra quyết định tín dụng toàn diện:

### 1. Nhóm Mô Hình Học Máy Dự Báo (Predictive ML Models)
*   **Mục tiêu**: Dự báo xác suất rủi ro nợ xấu ($P_{\text{default}}$) của khách hàng dựa trên 15 đặc trưng tài chính, nhân khẩu học và lịch sử tín dụng.
*   **Nguồn dữ liệu (Hybrid Data & Data Augmentation)**: Để tối ưu hóa hiệu năng, dự án áp dụng kỹ thuật **Dữ liệu lai**. Hệ thống tự động kiểm tra và nạp dữ liệu thật từ tệp [train.csv](file:///d:/Filepersonal/Project/Data/data_DA/data_DA/train.csv) (bộ dữ liệu nổi tiếng *Give Me Some Credit* của Kaggle) để lấy các chỉ số thực tế như Tuổi, Thu nhập, Tỷ lệ nợ DTI, Số khoản vay hiện tại và Số lần trễ hạn. Đối với các cột thiếu của Kaggle (để tương thích với 15 trường nhập liệu của Flask app), hệ thống tự động sinh dữ liệu giả lập có logic ràng buộc thực tế (ví dụ: Số dư tiết kiệm tương quan với thu nhập và nhãn nợ xấu; Lịch sử tín dụng và điểm trả nợ suy ra trực tiếp từ các cột trễ hạn thực tế).
*   **Các mô hình thử nghiệm**: Trong quá trình huấn luyện và so sánh (được triển khai tại [train_credit_model.ipynb](file:///d:/Filepersonal/Project/train_credit_model.ipynb) và [train_ml.py](file:///d:/Filepersonal/Project/train_ml.py)), hệ thống huấn luyện đồng thời **5 thuật toán**:
    1.  **Random Forest** (`RandomForestClassifier`)
    2.  **Gradient Boosting** (`GradientBoostingClassifier`)
    3.  **AdaBoost** (`AdaBoostClassifier`)
    4.  **Decision Tree** (`DecisionTreeClassifier`)
    5.  **Logistic Regression** (`LogisticRegression`)
*   **Triển khai**: Mô hình có điểm F1-Score cao nhất sẽ được đóng gói lưu trữ thành [credit_model.pkl](file:///d:/Filepersonal/Project/models/credit_model.pkl) để làm động cơ suy luận thời gian thực cho Web Server.


### 2. Mô Hình Tối Ưu Hóa Quyết Định (Prescriptive Model)
*   **Mục tiêu**: Đưa ra quyết định phê duyệt cuối cùng và đề xuất điều kiện vay tối ưu dựa trên khả năng chi trả của khách hàng nhằm giảm thiểu tỷ lệ nợ xấu.
*   **Triển khai**: Triển khai tại hàm `calculate_loan_decision` trong [ml_engine.py](file:///d:/Filepersonal/Project/app/ml_engine.py).
*   **Cơ chế hoạt động**:
    *   Kiểm tra tỷ lệ nợ trên thu nhập (DTI - Debt to Income) và so sánh với ngưỡng quy định của ngân hàng.
    *   Tự động tính toán lãi suất đề xuất dựa trên mức độ rủi ro (Risk-based Pricing) kết hợp ưu đãi theo phân hạng VIP của khách hàng.
    *   Tự động thực hiện **tối ưu cấu trúc khoản vay (Restructuring)**: Nếu khoản vay vượt quá khả năng trả nợ hàng tháng, hệ thống sẽ tự động kéo dài kỳ hạn vay (lên 24 hoặc 36 tháng) hoặc giảm hạn mức giải ngân để giữ tỷ lệ trả nợ luôn nằm trong vùng an toàn.

### 3. Mô Hình Trí Tuệ Nhân Tạo Tạo Sinh (Generative AI Model + RAG)
*   **Mục tiêu**: Tự động hóa tư vấn tài chính cá nhân hóa và giải trình quyết định duyệt vay cho khách hàng bằng ngôn ngữ tự nhiên thân thiện, chuyên nghiệp. Đồng thời làm trợ lý hội thoại (Chatbot) nội bộ và chăm sóc khách hàng trực tuyến qua cơ chế **RAG (Retrieval-Augmented Generation)** để truy vấn dữ liệu thực tế từ Database.
*   **Triển khai**: Triển khai tại lớp `CreditAIAgent` trong [ai_agent.py](file:///d:/Filepersonal/Project/app/ai_agent.py).
*   **Mô hình sử dụng**: Mặc định cấu hình sử dụng **Gemini 2.5 Flash** (`gemini-2.5-flash`) thông qua Google Generative AI SDK. Bạn có thể dễ dàng thay đổi phiên bản mô hình (ví dụ: `gemini-2.5-pro` để phù hợp với tài nguyên hoặc độ phức tạp của bài toán) bằng cách chỉnh sửa cấu hình `GEMINI_MODEL` trong file [config.py](file:///d:/Filepersonal/Project/config.py).


---

## 📊 Trường Dữ Liệu Trong Hệ Thống

### 1. Các Trường Đầu Vào Đánh Giá Tín Dụng (ML/DSS Inputs)
Hệ thống sử dụng **16 trường dữ liệu** đầu vào để chấm điểm tín dụng FICO và dự báo rủi ro:
*   `full_name`: Họ và tên khách hàng (Chuỗi)
*   `age`: Tuổi của bạn (Số nguyên, từ 18 - 70 tuổi)
*   `education_level`: Trình độ học vấn (0: Trung học, 1: Đại học, 2: Sau đại học)
*   `number_of_dependents`: Số người phụ thuộc (Số nguyên)
*   `employment_status`: Tình trạng việc làm (0: Thất nghiệp, 1: Tự do, 2: Đã đi làm)
*   `housing_status`: Trạng thái nhà ở (0: Thuê nhà, 1: Sở hữu riêng, 2: Đang trả góp)
*   `monthly_income`: Thu nhập hàng tháng (Triệu VND - Số thực)
*   `savings_balance`: Số dư tài khoản tiết kiệm (Triệu VND - Số thực)
*   `existing_monthly_debt`: Số tiền trả nợ hàng tháng hiện tại (Triệu VND - Số thực)
*   `credit_utilization`: Tỷ lệ sử dụng thẻ tín dụng (0% - 100%)
*   `payment_history_score`: Tỷ lệ thanh toán đúng hạn lịch sử (0% - 100%)
*   `active_loans_count`: Số khoản vay đang hoạt động (Số nguyên)
*   `credit_history`: Lịch sử nợ xấu CIC (1: Tốt, 0: Từng nợ xấu)
*   `requested_amount`: Số tiền yêu cầu vay (Triệu VND - Số thực)
*   `requested_term`: Kỳ hạn yêu cầu vay (Tháng - Số nguyên)
*   `loan_purpose`: Mục đích sử dụng khoản vay (Home, Car, Consumer, Business, Education)

### 2. Cấu Trúc Các Bảng Trong Cơ Sở Dữ Liệu (Database Schema)
CSDL hệ thống gồm **5 bảng** chính:
*   **Bảng `users` (Tài khoản người dùng - 5 trường):** `id` (Khóa chính), `username`, `password_hash`, `email`, `role` (`customer`/`admin`).
*   **Bảng `customer_profiles` (Hồ sơ tài chính - 15 trường):** `id` (Khóa chính), `user_id` (Khóa ngoại), cùng toàn bộ 13 trường đặc trưng tài chính ở trên.
*   **Bảng `loan_applications` (Đơn đăng ký vay - 20 trường):** `id` (Khóa chính), `profile_id` (Khóa ngoại), `requested_amount`, `requested_term`, `loan_purpose`, `default_probability`, `approved_limit`, `approved_interest_rate`, `approved_term`, `status`, `rejection_reason`, `rating`, `feedback_text`, `cccd_filename`, `income_proof_filename`, `savings_proof_filename`, `document_verified`, `loan_code` (Mã hồ sơ vay duy nhất SC-YYMMDD-XXXX, UNIQUE), `ai_advisor_text`, `created_at`.
*   **Bảng `repayment_logs` (Lịch sử đóng tiền nợ - 6 trường):** `id` (Khóa chính), `loan_id` (Khóa ngoại), `payment_date`, `amount_paid`, `payment_method`, `transaction_code`.
*   **Bảng `audit_logs` (Nhật ký hành động Admin - 5 trường):** `id` (Khóa chính), `user_id` (Khóa ngoại), `action`, `details`, `created_at`.

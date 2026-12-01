# Back-end Ôn Thi ĐGNL (Python, FastAPI)

Web services REST cho hệ thống ôn thi Đánh giá năng lực của nhóm 40: đăng ký, đăng nhập, ngân hàng câu hỏi,
bộ đề, ôn tập, thi thử có giờ do máy chủ giữ, chấm bài, lịch sử, thống kê, quản lý người dùng và ảnh Cloudinary.
27 API trong 6 router; dữ liệu trên SQL Server Express (6 bảng).

## Cấu trúc (Clean Architecture)

```text
back-end-python/
  domain/entities/    # User, Question, Exam, ExamSession, ExamAttempt, AnswerRecord (không phụ thuộc tầng nào)
  application/        # rules.py (luật dùng chung), dto, interfaces, use_cases
  infrastructure/     # SQL Server (pyodbc), JWT, băm PBKDF2, khóa đăng nhập, Cloudinary
  presentation/       # routers, dependencies (container.py ghép các tầng, auth.py), middleware
  main.py             # tạo ứng dụng, CORS, đăng ký router, xử lý lỗi chung
```

Chiều phụ thuộc: presentation -> application -> domain; infrastructure cài đặt `application.interfaces`.
Chỉ `presentation/dependencies/container.py` biết lớp cụ thể nào được dùng.

## Cài đặt và chạy

```powershell
database\CaiDatCSDL.bat
cd back-end-python
pip install -r requirements.txt
copy .env.example .env
python -m uvicorn main:app --host 127.0.0.1 --port 8000
```

Tài liệu API: http://127.0.0.1:8000/docs. Giao diện: chạy `run-all.bat` ở thư mục gốc rồi mở
http://localhost:5500/presentation/pages/index.html.

## Cấu hình (.env, không đưa lên GitHub)

| Biến | Ý nghĩa |
|---|---|
| DB_CONNECTION_STRING | Chuỗi kết nối ODBC; mặc định `localhost\SQLEXPRESS` |
| JWT_SECRET_KEY | Khóa ký token, tối thiểu 32 ký tự; để trống thì tạo khóa tạm mỗi lần chạy |
| JWT_EXPIRE_MINUTES | Thời hạn token, mặc định 480 phút |
| CORS_ORIGINS | Địa chỉ giao diện được gọi API (cách nhau dấu phẩy); mặc định máy này và mạng LAN, cổng 5500 |
| CLOUDINARY_CLOUD_NAME, CLOUDINARY_API_KEY, CLOUDINARY_API_SECRET, CLOUDINARY_FOLDER | Lưu ảnh câu hỏi |

## Tài khoản mẫu (chỉ dùng cục bộ)

`database/OnThiDGNL_DB.sql` tạo tài khoản quản trị và học sinh mẫu, mật khẩu lưu dạng băm. Đổi mật khẩu trước khi
đưa hệ thống ra ngoài máy cá nhân.

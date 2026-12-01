# Bộ kiểm thử (nhóm 40)

Chạy khi back-end ở http://127.0.0.1:8000, front-end ở http://localhost:5500 và CSDL OnThiDGNL_DB đã cài bằng
`database\CaiDatCSDL.bat`. Cài thư viện kiểm thử: `pip install coverage hypothesis playwright PyJWT pyodbc`.

| Tệp | Nội dung | Kết quả ngày 01/12/2026 |
|---|---|---|
| apitest_full.py | TC01–TC31 chức năng, đo thời gian phản hồi | 31/31 |
| apitest_extra.py | TC32–TC39 các lỗi cũ | 8/8 |
| kiemthu_hopden.py | Phân vùng tương đương, giá trị biên, bảng quyết định, đoán lỗi | 30/30 |
| kiemthu_v8.py | Lịch sử, thống kê, bộ đề, người dùng, Cloudinary | 56/57 (CL03 chưa đạt vì máy chưa có khóa Cloudinary thật) |
| kiemthu_v12.py | Ôn tập, phân quyền theo CSDL, lượt thi, độ dài, mật khẩu, upload, CORS, ràng buộc | 44/44 |
| kiemthu_thuoctinh.py | Thuộc tính (Hypothesis, 100 mẫu mỗi thuộc tính) | 5/5 |
| kiemthu_giaodien.py | Giao diện đầu cuối (Playwright, Edge) | 18/18 |
| kiemthu_tai.py | 10, 25, 50 người dùng đồng thời | 850 yêu cầu, 0 lỗi |
| kiemthu_hoptrang.py | 7 đường cơ sở của register, độ phủ (coverage.py) | 7/7, độ phủ 93% |
| postman/OnThiDGNL.postman_collection.json | `npx newman run tests/postman/OnThiDGNL.postman_collection.json` | 19 request, 30 kiểm tra, 0 lỗi |

`chung.py` chứa phần dùng chung (địa chỉ API, chuỗi kết nối, hàm gọi API), không chạy trực tiếp.
`kiemthu_hoptrang.py` tự khởi động back-end riêng ở cổng 8000: tắt back-end đang chạy trước khi chạy tệp này.
Các tệp `*.result.json` là kết quả lưu từ các lần đo.

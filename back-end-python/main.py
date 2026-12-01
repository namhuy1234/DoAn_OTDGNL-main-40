"""Entry point - Clean Architecture bootstrap."""
# Nạp .env trước khi import các tầng dưới (JWT_SECRET_KEY, chuỗi kết nối, khóa Cloudinary).
from dotenv import load_dotenv

load_dotenv()

import logging
import os

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import PlainTextResponse

from presentation.middleware.path import LowercasePathMiddleware
from presentation.routers.auth import router as auth_router
from presentation.routers.exam import router as exam_router
from presentation.routers.exams import router as exams_router
from presentation.routers.questions import router as questions_router
from presentation.routers.upload import router as upload_router
from presentation.routers.users import router as users_router

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
log = logging.getLogger("onthidgnl")

app = FastAPI(
    title="OnThiDGNL API (Python - Clean Architecture)",
    description="API hệ thống ôn thi ĐGNL: đăng nhập, ngân hàng câu hỏi, bộ đề, ôn tập và thi thử có giờ do máy chủ "
                "giữ, chấm bài, lịch sử và thống kê, quản lý người dùng, ảnh câu hỏi lưu trên Cloudinary.",
    version="4.0.0",
)

# CORS: chỉ cho giao diện của hệ thống gọi API. Mặc định nhận localhost, 127.0.0.1 và máy trong mạng LAN
# (192.168.x.x, 10.x.x.x) ở cổng 5500; muốn khác thì đặt CORS_ORIGINS (cách nhau dấu phẩy) trong .env.
_origins = [o.strip() for o in os.getenv("CORS_ORIGINS", "").split(",") if o.strip()]
app.add_middleware(
    CORSMiddleware,
    allow_origins=_origins,
    allow_origin_regex=None if _origins else r"http://(localhost|127\.0\.0\.1|192\.168\.\d{1,3}\.\d{1,3}|10\.\d{1,3}\.\d{1,3}\.\d{1,3}):5500",
    allow_credentials=False,  # dùng token trong header Authorization, không dùng cookie
    allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type"],
)
app.add_middleware(LowercasePathMiddleware)

app.include_router(auth_router, prefix="/api")
app.include_router(questions_router, prefix="/api")
app.include_router(exam_router, prefix="/api")
app.include_router(exams_router, prefix="/api")
app.include_router(users_router, prefix="/api")
app.include_router(upload_router, prefix="/api")


@app.exception_handler(Exception)
async def unexpected_error(request: Request, exc: Exception):
    # Lỗi ngoài dự kiến (ví dụ mất kết nối CSDL): ghi đầy đủ vào nhật ký, chỉ trả thông báo chung cho người dùng.
    log.exception("Lỗi không mong đợi khi xử lý %s %s", request.method, request.url.path)
    return PlainTextResponse("Máy chủ gặp lỗi khi xử lý yêu cầu. Vui lòng thử lại sau.", status_code=500)


@app.get("/")
def root():
    return {"message": "OnThiDGNL Python API (Clean Architecture) is running", "docs": "/docs"}

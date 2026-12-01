"""Presentation: Upload router (tải ảnh minh họa câu hỏi lên Cloudinary, chỉ admin)."""
import logging
import os

from fastapi import APIRouter, Depends, File, UploadFile
from fastapi.responses import PlainTextResponse

from application.interfaces.image_storage import IImageStorage
from presentation.dependencies.auth import require_admin
from presentation.dependencies.container import image_storage

router = APIRouter(prefix="/upload", tags=["Upload"])
log = logging.getLogger("onthidgnl.upload")

MAX_BYTES = 5 * 1024 * 1024
ALLOWED = {"image/png", "image/jpeg", "image/gif", "image/webp"}


def image_kind(data: bytes) -> str:
    """Nhận diện ảnh theo vài byte đầu của tệp (không tin Content-Type do trình duyệt khai báo)."""
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        return "png"
    if data.startswith(b"\xff\xd8\xff"):
        return "jpeg"
    if data[:6] in (b"GIF87a", b"GIF89a"):
        return "gif"
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return "webp"
    return ""


@router.get("/status")
async def upload_status(storage: IImageStorage = Depends(image_storage)):
    """Cho trang quản lý biết Cloudinary đã được cấu hình hay chưa (không trả về khóa)."""
    return {"Provider": "Cloudinary", "Configured": storage.is_configured(), "CloudName": storage.cloud_name()}


@router.post("/image", status_code=201)
async def upload_image(file: UploadFile = File(...), admin_user: dict = Depends(require_admin),
                       storage: IImageStorage = Depends(image_storage)):
    if not storage.is_configured():
        return PlainTextResponse(
            content="Chưa cấu hình Cloudinary: thêm CLOUDINARY_CLOUD_NAME, CLOUDINARY_API_KEY, CLOUDINARY_API_SECRET vào back-end-python/.env.",
            status_code=503,
        )
    if file.content_type not in ALLOWED:
        return PlainTextResponse(content="Chỉ nhận ảnh PNG, JPG, GIF hoặc WEBP.", status_code=400)
    # Đọc tối đa MAX_BYTES + 1 byte: tệp lớn hơn bị từ chối ngay, không nạp cả tệp vào bộ nhớ.
    data = await file.read(MAX_BYTES + 1)
    if not data:
        return PlainTextResponse(content="Tệp ảnh rỗng.", status_code=400)
    if len(data) > MAX_BYTES:
        return PlainTextResponse(content="Ảnh vượt quá 5 MB.", status_code=413)
    if not image_kind(data):
        return PlainTextResponse(content="Nội dung tệp không phải ảnh PNG, JPG, GIF hoặc WEBP.", status_code=400)
    try:
        res = storage.upload(data, os.path.splitext(file.filename or "anh")[0][:80])
    except Exception:  # lỗi mạng hoặc khóa sai: ghi chi tiết vào nhật ký máy chủ, không trả ra ngoài
        log.exception("Tải ảnh lên Cloudinary thất bại")
        return PlainTextResponse(content="Không tải được ảnh lên dịch vụ lưu ảnh. Vui lòng thử lại sau.", status_code=502)
    return {"Url": res["url"], "PublicId": res["public_id"], "Width": res["width"], "Height": res["height"], "Bytes": res["bytes"]}

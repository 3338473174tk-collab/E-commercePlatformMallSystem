"""文件上传 API（图片）。"""
from __future__ import annotations

import uuid
from datetime import datetime
from pathlib import Path

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile

from app.dependencies import require_permission
from app.schemas.common import success

router = APIRouter(prefix="/upload", tags=["文件上传"], dependencies=[Depends(require_permission("product:edit"))])

# 允许的图片 MIME 类型
ALLOWED_MIMES = {"image/jpeg", "image/png", "image/webp", "image/gif", "image/svg+xml"}
# 最大 5MB
MAX_SIZE = 5 * 1024 * 1024


@router.post("")
async def upload_image(file: UploadFile = File(...)):
    """上传单张图片，返回可访问的 URL。"""
    # 校验类型
    if file.content_type not in ALLOWED_MIMES:
        raise HTTPException(status_code=400, detail=f"仅支持 {', '.join(sorted(ALLOWED_MIMES))}")

    # 读文件 + 校验大小
    data = await file.read()
    if len(data) > MAX_SIZE:
        raise HTTPException(status_code=400, detail="图片不能超过 5MB")

    # 根据 MIME 取扩展名
    ext_map = {"image/jpeg": "jpg", "image/png": "png", "image/webp": "webp",
               "image/gif": "gif", "image/svg+xml": "svg"}
    ext = ext_map.get(file.content_type, "png")

    # 按日期组织：uploads/20250909/uuid.ext
    date_folder = datetime.utcnow().strftime("%Y%m%d")
    static_root = Path(__file__).parent.parent.parent.parent / "static"
    upload_dir = static_root / "uploads" / date_folder
    upload_dir.mkdir(parents=True, exist_ok=True)

    filename = f"{uuid.uuid4().hex}.{ext}"
    save_path = upload_dir / filename
    save_path.write_bytes(data)

    url = f"/static/uploads/{date_folder}/{filename}"
    return success({"url": url, "filename": filename, "size": len(data)}, "上传成功")

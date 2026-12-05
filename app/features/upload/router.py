from fastapi import APIRouter
from app.features.auth.dependence import access_token_bearer
from typing import Annotated
from fastapi import File, UploadFile
import shutil
import uuid
from pathlib import Path
from app.core.config import settings


# dependencies=[access_token_bearer]先不做权限验证
upload_router = APIRouter(prefix="/upload", )


LOCAL_UPLOAD_DIR = Path(__file__).resolve().parents[2] / "static"
@upload_router.post("/image", summary="上传图片")
async def upload_image(file: Annotated[UploadFile, File()]):
    # 上传图片到存储
    suffix = Path(file.filename).suffix
    safe_name = f"{uuid.uuid4().hex}{suffix}"

    file_path = LOCAL_UPLOAD_DIR / safe_name
    
    with open(file_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)
    
    return {
                "errno": 0,
                "data": {
                    "url": f"{settings.UPLOAD_DIR}/static/{safe_name}",
                    "alt": file.filename,
                    "href": f"/static/{safe_name}"
                }
            }
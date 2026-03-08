from fastapi import APIRouter, Depends, HTTPException, UploadFile, File
from fastapi.staticfiles import StaticFiles
from sqlalchemy.orm import Session
import os
import uuid
from datetime import datetime
from typing import Optional

# 分别导入所需的模块
import schemas
import models
import database
from core.security import get_current_user
from utils.response import success_response, error_response

router = APIRouter(prefix="/uploads", tags=["上传模块"])

# 确保上传目录存在
UPLOAD_DIR = "static/uploads"
os.makedirs(UPLOAD_DIR, exist_ok=True)


@router.post("", response_model=schemas.ResponseModel)
async def upload_file(
    file: UploadFile = File(...),
    current_user: models.User = Depends(get_current_user)
):
    """
    上传文件
    """
    # 验证文件类型
    allowed_extensions = {'.png', '.jpg', '.jpeg', '.gif', '.webp'}
    file_ext = os.path.splitext(file.filename)[1].lower()
    
    if file_ext not in allowed_extensions:
        raise HTTPException(status_code=400, detail="不支持的文件格式")
    
    # 生成唯一的文件名
    unique_filename = f"{uuid.uuid4()}{file_ext}"
    file_path = os.path.join(UPLOAD_DIR, unique_filename)
    
    # 保存文件
    content = await file.read()
    with open(file_path, "wb") as buffer:
        buffer.write(content)
    
    file_url = f"/static/uploads/{unique_filename}"
    
    return success_response(
        data={
            "file_url": file_url,
            "filename": file.filename,
            "size": len(content),
            "uploaded_at": datetime.now().isoformat()
        },
        message="文件上传成功"
    )


@router.post("/comment-image", response_model=schemas.ResponseModel)
async def upload_comment_image(
    file: UploadFile = File(...),
    current_user: models.User = Depends(get_current_user)
):
    """
    上传评论图片
    """
    # 验证文件类型
    allowed_extensions = {'.png', '.jpg', '.jpeg', '.gif', '.webp'}
    file_ext = os.path.splitext(file.filename)[1].lower()
    
    if file_ext not in allowed_extensions:
        raise HTTPException(status_code=400, detail="不支持的文件格式")
    
    # 限制文件大小 (2MB)
    content = await file.read()
    if len(content) > 2 * 1024 * 1024:
        raise HTTPException(status_code=400, detail="图片大小不能超过2MB")
    
    # 生成唯一的文件名
    unique_filename = f"comment_{current_user.id}_{uuid.uuid4()}{file_ext}"
    file_path = os.path.join(UPLOAD_DIR, unique_filename)
    
    # 保存文件
    with open(file_path, "wb") as buffer:
        buffer.write(content)
    
    image_url = f"/static/uploads/{unique_filename}"
    
    return success_response(
        data={
            "image_url": image_url,
            "filename": file.filename,
            "size": len(content),
            "uploaded_at": datetime.now().isoformat()
        },
        message="评论图片上传成功"
    )


@router.post("/avatar", response_model=schemas.ResponseModel)
async def upload_avatar(
    file: UploadFile = File(...),
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(database.get_db)
):
    """
    上传头像
    """
    # 验证文件类型
    allowed_extensions = {'.png', '.jpg', '.jpeg', '.gif', '.webp'}
    file_ext = os.path.splitext(file.filename)[1].lower()
    
    if file_ext not in allowed_extensions:
        raise HTTPException(status_code=400, detail="不支持的文件格式")
    
    # 限制文件大小 (10MB)
    content = await file.read()
    if len(content) > 10 * 1024 * 1024:
        raise HTTPException(status_code=400, detail="文件大小不能超过10MB")
    
    # 生成唯一的文件名
    unique_filename = f"avatar_{current_user.id}_{uuid.uuid4()}{file_ext}"
    file_path = os.path.join(UPLOAD_DIR, unique_filename)
    
    # 保存文件
    with open(file_path, "wb") as buffer:
        buffer.write(content)
    
    avatar_url = f"/static/uploads/{unique_filename}"
    
    # 更新用户头像
    current_user.avatar_url = avatar_url
    db.commit()
    
    return success_response(
        data={
            "avatar_url": avatar_url,
            "uploaded_at": datetime.now().isoformat()
        },
        message="头像上传成功"
    )
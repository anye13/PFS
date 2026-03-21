from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from sqlalchemy.orm import Session
from datetime import datetime, timedelta
from typing import Optional
import jwt
import random

# 分别导入所需的模块，而不是从 app 导入
import schemas
import models
import database
import crud
from core.security import ACCESS_TOKEN_EXPIRE_MINUTES, REFRESH_TOKEN_EXPIRE_DAYS, SECRET_KEY, ALGORITHM, create_access_token, create_refresh_token, get_current_user, verify_password, get_password_hash
from utils.response import success_response, error_response

router = APIRouter(prefix="/auth", tags=["认证模块"])

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/login")


@router.post("/register", response_model=schemas.ResponseModel)
async def register(user_data: schemas.UserCreate, db: Session = Depends(database.get_db)):
    """
    用户注册
    """
    # 检查用户是否已存在
    existing_user = crud.get_user_by_username(db, user_data.username)
    if existing_user:
        raise HTTPException(status_code=400, detail="用户名已存在")
    
    existing_email = crud.get_user_by_email(db, user_data.email)
    if existing_email:
        raise HTTPException(status_code=400, detail="邮箱已被注册")
    
    # 创建新用户
    user = crud.create_user(db, user_data)
    
    # 构造返回数据
    user_data = {
        "user_id": user.id,
        "username": user.username,
        "email": user.email,
        "avatar_url": user.avatar_url or "/static/default_avatar.png",
        "bio": user.bio,
        "is_active": user.is_active,
        "is_admin": user.is_admin,
        "created_at": user.created_at.isoformat(),
        "post_count": len(user.posts),
        "follower_count": len(user.followers),
        "following_count": len(user.following)
    }
    
    return success_response(data=user_data, message="注册成功")


@router.post("/login", response_model=schemas.LoginResponse)
async def login(form_data: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(database.get_db)):
    """
    用户登录
    """
    user = crud.authenticate_user(db, form_data.username, form_data.password)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="用户名或密码错误",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="账户已被禁用",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    # 更新最后登录时间
    user.last_login = datetime.utcnow()
    db.commit()
    
    # 生成访问令牌
    access_token_expires = timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = create_access_token(
        data={"sub": str(user.id), "user_id": user.id}, expires_delta=access_token_expires
    )
    
    # 生成刷新令牌
    refresh_token_expires = timedelta(days=REFRESH_TOKEN_EXPIRE_DAYS)
    refresh_token = create_refresh_token(
        data={"sub": str(user.id), "user_id": user.id}, expires_delta=refresh_token_expires
    )
    
    response_data = {
        "access_token": access_token,
        "token_type": "bearer",
        "expires_in": access_token_expires.total_seconds(),
        "refresh_token": refresh_token,
        "user": {
            "user_id": user.id,
            "username": user.username,
            "email": user.email,
            "avatar_url": user.avatar_url,
            "bio": user.bio,
            "is_admin": user.is_admin,
            "is_active": user.is_active,
            "post_count": len(user.posts),
            "follower_count": len(user.followers),
            "following_count": len(user.following),
            "created_at": user.created_at.isoformat(),
            "last_login": user.last_login.isoformat() if user.last_login else None
        }
    }
    
    return success_response(data=response_data, message="登录成功")


@router.post("/refresh", response_model=schemas.TokenResponse)
async def refresh_token(token: str = Depends(oauth2_scheme)):
    """
    刷新令牌
    """
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="无法验证令牌",
        headers={"WWW-Authenticate": "Bearer"},
    )
    
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        user_id: int = payload.get("user_id")
        if user_id is None:
            raise credentials_exception
    except jwt.exceptions.JWTError:
        raise credentials_exception
    
    # 生成新的访问令牌
    access_token_expires = timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    new_access_token = create_access_token(
        data={"sub": str(user_id), "user_id": user_id}, expires_delta=access_token_expires
    )
    
    return success_response(
        data={
            "access_token": new_access_token,
            "token_type": "bearer",
            "expires_in": access_token_expires.total_seconds()
        },
        message="令牌刷新成功"
    )


@router.get("/me", response_model=schemas.ResponseModel)
async def get_current_user_profile(current_user: models.User = Depends(get_current_user)):
    """
    获取当前用户信息
    """
    user_data = {
        "user_id": current_user.id,
        "username": current_user.username,
        "email": current_user.email,
        "avatar_url": current_user.avatar_url,
        "bio": current_user.bio,
        "is_active": current_user.is_active,
        "is_admin": current_user.is_admin,
        "post_count": len(current_user.posts),
        "follower_count": len(current_user.followers),
        "following_count": len(current_user.following),
        "created_at": current_user.created_at.isoformat(),
        "updated_at": current_user.updated_at.isoformat(),
        "last_login": current_user.last_login.isoformat() if current_user.last_login else None
    }
    
    return success_response(data=user_data, message="获取成功")


@router.put("/profile", response_model=schemas.ResponseModel)
async def update_profile(
    profile_update: schemas.UserUpdate,
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(database.get_db)
):
    """
    更新用户个人资料
    """
    updated_user = crud.update_user(db, current_user.id, profile_update)
    
    if not updated_user:
        raise HTTPException(status_code=404, detail="用户不存在")
    
    user_data = {
        "user_id": updated_user.id,
        "username": updated_user.username,
        "email": updated_user.email,
        "avatar_url": updated_user.avatar_url,
        "bio": updated_user.bio,
        "updated_at": updated_user.updated_at.isoformat()
    }
    
    return success_response(data=user_data, message="资料更新成功")


@router.post("/change-password", response_model=schemas.ResponseModel)
async def change_password(
    password_data: schemas.ChangePassword,
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(database.get_db)
):
    """
    修改密码
    """
    if not verify_password(password_data.current_password, current_user.hashed_password):
        raise HTTPException(status_code=400, detail="当前密码不正确")
    
    if password_data.new_password != password_data.confirm_password:
        raise HTTPException(status_code=400, detail="新密码与确认密码不匹配")
    
    hashed_new_password = get_password_hash(password_data.new_password)
    crud.update_user_password(db, current_user.id, hashed_new_password)
    
    return success_response(message="密码修改成功")


@router.post("/logout")
async def logout():
    """
    用户登出
    """
    return success_response(message="登出成功")


@router.get("/verify-token")
async def verify_token(current_user: models.User = Depends(get_current_user)):
    """
    验证令牌有效性
    """
    return success_response(
        data={
            "valid": True,
            "user_id": current_user.id,
            "username": current_user.username
        },
        message="令牌有效"
    )


@router.post("/request-password-reset")
async def request_password_reset(
    request_data: schemas.PasswordResetRequest,
    db: Session = Depends(database.get_db)
):
    """
    请求重置密码（发送验证码）
    """
    # 查找用户
    user = crud.get_user_by_email(db, request_data.email)
    if not user:
        # 为了安全起见，即使邮箱不存在也返回成功
        return success_response(
            message="验证码已发送到您的邮箱（如果该邮箱已注册）",
            data={"email_sent": True}
        )
    
    # 生成验证码
    code = models.PasswordResetCode.generate_code()
    expires_at = models.PasswordResetCode.get_default_expires_at()
    
    # 创建或更新验证码
    crud.create_reset_code(db, user.id, code, expires_at)
    
    # TODO: 实际项目中应该调用邮件服务发送邮件
    # 这里只是在控制台输出验证码用于测试
    print(f"密码重置验证码 - 邮箱：{user.email}, 验证码：{code}, 过期时间：{expires_at}")
    
    # 模拟发送邮件
    # await send_reset_email(user.email, code)
    
    return success_response(
        message="验证码已发送到您的邮箱",
        data={
            "email_sent": True,
            "expires_in_minutes": 10
        }
    )


@router.post("/reset-password")
async def reset_password(
    reset_data: schemas.PasswordResetVerify,
    db: Session = Depends(database.get_db)
):
    """
    重置密码（验证验证码并设置新密码）
    """
    # 查找用户
    user = crud.get_user_by_email(db, reset_data.email)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="邮箱未注册"
        )
    
    # 验证验证码
    reset_code = crud.get_reset_code(db, user.id, reset_data.code)
    if not reset_code:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="验证码错误或已过期"
        )
    
    # 验证新密码长度
    if len(reset_data.new_password) < 6:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="密码长度至少 6 位"
        )
    
    # 更新密码
    hashed_password = get_password_hash(reset_data.new_password)
    crud.update_user_password(db, user.id, hashed_password)
    
    # 标记验证码为已使用
    crud.mark_reset_code_as_used(db, reset_code.id)
    
    return success_response(
        message="密码重置成功",
        data={"success": True}
    )
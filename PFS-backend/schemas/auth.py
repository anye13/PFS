from pydantic import BaseModel
from typing import Optional
from datetime import datetime


class Token(BaseModel):
    access_token: str
    token_type: str


class TokenData(BaseModel):
    username: Optional[str] = None


class LoginResponse(BaseModel):
    status: str
    message: str
    data: dict
    timestamp: datetime


class TokenResponse(BaseModel):
    status: str
    message: str
    data: dict
    timestamp: datetime


class PasswordResetRequest(BaseModel):
    """请求重置密码（发送验证码）"""
    email: str


class PasswordResetVerify(BaseModel):
    """验证重置密码（验证码并设置新密码）"""
    email: str
    code: str
    new_password: str
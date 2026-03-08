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
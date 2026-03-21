# schemas/__init__.py

# 导入所有 schema
from . import auth, user, post, comment, pet, message, ai, common, notification

# 导出所有类
from .auth import Token, TokenData, LoginResponse, TokenResponse, PasswordResetRequest, PasswordResetVerify
from .user import UserCreate, UserUpdate, UserInDB, ChangePassword
from .post import PostCreate, PostUpdate, PostInDB, PostCreateWrapper, QueryPostCreate
from .comment import CommentCreate, CommentUpdate, CommentInDB
from .pet import PetCreate, PetUpdate, PetInDB, HealthRecordCreate, HealthRecordInDB
from .message import MessageCreate, MessageInDB
from .ai import ChatRequest, ContentGenerationRequest
from .common import ResponseModel
from .notification import NotificationResponse, NotificationListResponse

__all__ = [
    "Token", "TokenData", "LoginResponse", "TokenResponse",
    "PasswordResetRequest", "PasswordResetVerify",
    "UserCreate", "UserUpdate", "UserInDB", "ChangePassword",
    "PostCreate", "PostUpdate", "PostInDB", "PostCreateWrapper", "QueryPostCreate",
    "CommentCreate", "CommentUpdate", "CommentInDB",
    "PetCreate", "PetUpdate", "PetInDB", "HealthRecordCreate", "HealthRecordInDB",
    "MessageCreate", "MessageInDB",
    "ChatRequest", "ContentGenerationRequest",
    "ResponseModel",
    "NotificationResponse", "NotificationListResponse"
]
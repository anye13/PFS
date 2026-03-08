# schemas/__init__.py

# 导入所有schema
from . import auth, user, post, comment, pet, message, ai, common

# 导出所有类
from .auth import Token, TokenData, LoginResponse, TokenResponse
from .user import UserCreate, UserUpdate, UserInDB, ChangePassword
from .post import PostCreate, PostUpdate, PostInDB, PostCreateWrapper, QueryPostCreate
from .comment import CommentCreate, CommentUpdate, CommentInDB
from .pet import PetCreate, PetUpdate, PetInDB, HealthRecordCreate, HealthRecordInDB
from .message import MessageCreate, MessageInDB
from .ai import ChatRequest, ContentGenerationRequest
from .common import ResponseModel

__all__ = [
    "Token", "TokenData", "LoginResponse", "TokenResponse",
    "UserCreate", "UserUpdate", "UserInDB", "ChangePassword",
    "PostCreate", "PostUpdate", "PostInDB", "PostCreateWrapper", "QueryPostCreate",
    "CommentCreate", "CommentUpdate", "CommentInDB",
    "PetCreate", "PetUpdate", "PetInDB", "HealthRecordCreate", "HealthRecordInDB",
    "MessageCreate", "MessageInDB",
    "ChatRequest", "ContentGenerationRequest",
    "ResponseModel"
]
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker

# 创建基类
Base = declarative_base()

# 导入所有模型
from .user import User, follows
from .post import Post, PostImage, PostMedia, Hashtag, PostHashtag, Like, Favorite
from .comment import Comment
from .comment_like import CommentLike
from .pet import Pet, HealthRecord, PetPhoto
from .ai import AIConversation, AIMessage
from .message import Message, Conversation
from .search import SearchHistory
from .notification import Notification
from .password_reset import PasswordResetCode

__all__ = [
    "Base",
    "User",
    "follows",
    "Post",
    "PostImage",
    "PostMedia",
    "Hashtag",
    "PostHashtag",
    "Like",
    "Favorite",
    "Comment",
    "CommentLike",
    "Pet",
    "HealthRecord",
    "PetPhoto",
    "AIConversation",
    "AIMessage",
    "Message",
    "Conversation",
    "SearchHistory",
    "Notification",
    "PasswordResetCode"
]
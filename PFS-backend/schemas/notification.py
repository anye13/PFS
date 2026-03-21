from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime


class NotificationBase(BaseModel):
    """通知基础 Schema"""
    notification_type: str = Field(..., description="通知类型：like, comment, favorite")
    recipient_id: int = Field(..., description="接收者 ID")
    actor_id: int = Field(..., description="发起者 ID")
    post_id: int = Field(..., description="帖子 ID")
    comment_id: Optional[int] = Field(None, description="评论 ID（如果是评论通知）")
    content: Optional[str] = Field(None, description="通知内容（评论内容等）")


class NotificationCreate(NotificationBase):
    """创建通知 Schema"""
    pass


class NotificationResponse(NotificationBase):
    """通知响应 Schema"""
    notification_id: int
    is_read: bool
    created_at: datetime
    
    # 关联信息
    username: Optional[str] = None
    user_avatar: Optional[str] = None
    post_title: Optional[str] = None
    
    class Config:
        from_attributes = True


class NotificationListResponse(BaseModel):
    """通知列表响应"""
    status: str = "success"
    data: dict
    
    class Config:
        from_attributes = True

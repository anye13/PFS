from sqlalchemy import Column, Integer, String, DateTime, Boolean, ForeignKey, Text
from sqlalchemy.orm import relationship
from datetime import datetime
from database import Base


class Notification(Base):
    """通知模型 - 存储点赞、评论、收藏等互动通知"""
    __tablename__ = "notifications"

    notification_id = Column(Integer, primary_key=True, index=True)
    
    # 接收通知的用户 ID
    recipient_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    
    # 发起通知的用户 ID（谁触发了这个通知）
    actor_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    
    # 通知类型：like(点赞), comment(评论), favorite(收藏)
    notification_type = Column(String(20), nullable=False, index=True)
    
    # 关联的帖子 ID
    post_id = Column(Integer, ForeignKey("posts.id"), nullable=False, index=True)
    
    # 关联的评论 ID（如果是评论通知）
    comment_id = Column(Integer, ForeignKey("comments.id"), nullable=True)
    
    # 通知内容（评论内容等）
    content = Column(Text, nullable=True)
    
    # 是否已读
    is_read = Column(Boolean, default=False, nullable=False)
    
    # 创建时间
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    # 关系
    recipient = relationship("User", foreign_keys=[recipient_id], backref="received_notifications")
    actor = relationship("User", foreign_keys=[actor_id])
    post = relationship("Post", backref="notifications")
    comment = relationship("Comment", backref="notifications")

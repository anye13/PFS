from sqlalchemy import Column, Integer, String, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from datetime import datetime
from database import Base  # 修改为绝对导入


class SearchHistory(Base):
    __tablename__ = "search_histories"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    query = Column(String(200), nullable=False)  # 搜索查询
    search_type = Column(String(50), default="general")  # general, post, user, hashtag
    created_at = Column(DateTime, default=datetime.utcnow)

    # 关系定义
    user = relationship("User", back_populates="search_histories")
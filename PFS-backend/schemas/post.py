from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime


class PostBase(BaseModel):
    title: str
    content: str
    cover_image: Optional[str] = None


class PostCreate(PostBase):
    hashtags: Optional[List[str]] = []


class PostUpdate(BaseModel):
    title: Optional[str] = None
    content: Optional[str] = None
    hashtags: Optional[List[str]] = None


class PostInDB(PostBase):
    id: int
    author_id: int
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class PostStatusUpdate(BaseModel):
    status: str  # "published", "hidden", etc.
    reason: Optional[str] = None


# 新增：用于处理嵌套query对象的模型
class QueryPostCreate(BaseModel):
    title: str
    content: str
    hashtags: Optional[List[str]] = None

    class Config:
        extra = "allow"  # 允许额外字段


class PostCreateWrapper(BaseModel):
    query: QueryPostCreate

    class Config:
        extra = "allow"  # 允许额外字段
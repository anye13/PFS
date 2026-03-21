# 举报管理后端 API 实现指南

## 1. 数据库模型 (models/report.py)

```python
from sqlalchemy import Column, Integer, String, Text, ForeignKey, DateTime, Enum as SQLEnum
from sqlalchemy.orm import relationship
from datetime import datetime
import enum

class ReportStatus(str, enum.Enum):
    PENDING = "pending"
    PROCESSING = "processing"
    RESOLVED = "resolved"
    REJECTED = "rejected"

class ContentType(str, enum.Enum):
    POST = "post"
    COMMENT = "comment"
    USER = "user"

class Report(Base):
    __tablename__ = "reports"
    
    id = Column(Integer, primary_key=True, index=True)
    reporter_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    reported_user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    reported_content_type = Column(SQLEnum(ContentType), nullable=False)
    reported_content_id = Column(Integer, nullable=False)
    reason = Column(String(255), nullable=False)
    description = Column(Text)
    status = Column(SQLEnum(ReportStatus), default=ReportStatus.PENDING)
    processed_by = Column(Integer, ForeignKey("users.id"))
    process_result = Column(Text)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # 关系
    reporter = relationship("User", foreign_keys=[reporter_id], back_populates="submitted_reports")
    reported_user = relationship("User", foreign_keys=[reported_user_id], back_populates="received_reports")
    processor = relationship("User", foreign_keys=[processed_by], back_populates="processed_reports")
```

## 2. Schema 定义 (schemas/report.py)

```python
from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime
from enum import Enum

class ReportStatusEnum(str, Enum):
    PENDING = "pending"
    PROCESSING = "processing"
    RESOLVED = "resolved"
    REJECTED = "rejected"

class ContentTypeEnum(str, Enum):
    POST = "post"
    COMMENT = "comment"
    USER = "user"

class ReportBase(BaseModel):
    reason: str = Field(..., min_length=1, max_length=255)
    description: Optional[str] = None
    reported_content_type: ContentTypeEnum
    reported_content_id: int
    reported_user_id: int

class ReportCreate(ReportBase):
    pass

class ReportProcess(BaseModel):
    action: str = Field(..., regex="^(approve|reject)$")
    reason: str = Field(..., min_length=1)

class ReportResponse(ReportBase):
    id: int
    reporter_id: int
    status: ReportStatusEnum
    processed_by: Optional[int] = None
    process_result: Optional[str] = None
    created_at: datetime
    updated_at: datetime
    
    class Config:
        from_attributes = True

class ReportListItem(ReportResponse):
    reporter: dict
    reported_user: dict
    reported_content: dict

class ReportListResponse(BaseModel):
    items: List[ReportListItem]
    total: int
    page: int
    size: int
    pages: int
```

## 3. CRUD操作 (crud.py)

```python
# 举报相关CRUD操作

def get_reports(
    db: Session, 
    page: int, 
    size: int,
    status: Optional[str] = None,
    content_type: Optional[str] = None
) -> Tuple[List[models.Report], int]:
    """获取举报列表"""
    offset = (page - 1) * size
    query = db.query(models.Report)
    
    if status:
        query = query.filter(models.Report.status == status)
    if content_type:
        query = query.filter(models.Report.reported_content_type == content_type)
    
    total = query.count()
    reports = query.order_by(models.Report.created_at.desc()).offset(offset).limit(size).all()
    
    return reports, total

def get_report(db: Session, report_id: int) -> Optional[models.Report]:
    """获取单个举报详情"""
    return db.query(models.Report).filter(models.Report.id == report_id).first()

def process_report(
    db: Session, 
    report_id: int, 
    action: str, 
    reason: str,
    processed_by: int
) -> Optional[models.Report]:
    """处理举报"""
    report = get_report(db, report_id)
    if not report:
        return None
    
    if action == "approve":
        report.status = models.ReportStatus.RESOLVED
        # 根据举报类型执行相应操作
        if report.reported_content_type == models.ContentType.POST:
            # 删除或隐藏帖子
            post = db.query(models.Post).filter(models.Post.id == report.reported_content_id).first()
            if post:
                post.status = "hidden"
        elif report.reported_content_type == models.ContentType.COMMENT:
            # 删除评论
            comment = db.query(models.Comment).filter(models.Comment.id == report.reported_content_id).first()
            if comment:
                db.delete(comment)
    else:  # reject
        report.status = models.ReportStatus.REJECTED
    
    report.processed_by = processed_by
    report.process_result = reason
    db.commit()
    db.refresh(report)
    
    return report

def delete_report(db: Session, report_id: int) -> bool:
    """删除举报记录"""
    report = get_report(db, report_id)
    if not report:
        return False
    
    db.delete(report)
    db.commit()
    return True

def get_report_count(db: Session, status: Optional[str] = None) -> int:
    """获取举报数量"""
    query = db.query(models.Report)
    if status:
        query = query.filter(models.Report.status == status)
    return query.count()
```

## 4. 路由实现 (routes/reports.py)

```python
from fastapi import APIRouter, Depends, HTTPException, Query, Body
from sqlalchemy.orm import Session
from typing import Optional, List
import database
import crud
from core.security import get_current_user
from utils.response import success_response, error_response
import schemas
import models

router = APIRouter(prefix="/admin/reports", tags=["举报管理"])

@router.get("", response_model=schemas.ResponseModel)
async def get_all_reports(
    page: int = Query(1, ge=1),
    size: int = Query(20, le=50),
    status: Optional[str] = Query(None),
    type: Optional[str] = Query(None),
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(database.get_db)
):
    """
    获取举报列表（仅管理员）
    """
    if not current_user.is_admin:
        raise HTTPException(status_code=403, detail="没有权限访问此功能")
    
    reports, total = crud.get_reports(db, page, size, status, type)
    
    report_list = []
    for report in reports:
        # 构建举报内容信息
        content_info = {}
        if report.reported_content_type == models.ContentType.POST:
            post = db.query(models.Post).filter(models.Post.id == report.reported_content_id).first()
            if post:
                content_info = {"type": "post", "id": post.id, "title": post.title}
        elif report.reported_content_type == models.ContentType.COMMENT:
            comment = db.query(models.Comment).filter(models.Comment.id == report.reported_content_id).first()
            if comment:
                content_info = {"type": "comment", "id": comment.id, "content": comment.content[:50]}
        
        report_data = {
            "report_id": report.id,
            "reporter": {
                "user_id": report.reporter.id,
                "username": report.reporter.username
            },
            "reported_user": {
                "user_id": report.reported_user.id,
                "username": report.reported_user.username
            },
            "reported_content": content_info,
            "reason": report.reason,
            "description": report.description,
            "status": report.status.value,
            "created_at": report.created_at.isoformat()
        }
        report_list.append(report_data)
    
    pagination_data = {
        "items": report_list,
        "total": total,
        "page": page,
        "size": size,
        "pages": (total + size - 1) // size
    }
    
    return success_response(data=pagination_data, message="获取成功")

@router.post("/{report_id}/process", response_model=schemas.ResponseModel)
async def process_report_api(
    report_id: int,
    process_data: schemas.ReportProcess,
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(database.get_db)
):
    """
    处理举报（仅管理员）
    """
    if not current_user.is_admin:
        raise HTTPException(status_code=403, detail="没有权限访问此功能")
    
    report = crud.process_report(
        db=db,
        report_id=report_id,
        action=process_data.action,
        reason=process_data.reason,
        processed_by=current_user.id
    )
    
    if not report:
        raise HTTPException(status_code=404, detail="举报记录不存在")
    
    return success_response(
        data={"report_id": report_id, "status": report.status.value},
        message="举报已处理"
    )

@router.delete("/{report_id}", response_model=schemas.ResponseModel)
async def delete_report_api(
    report_id: int,
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(database.get_db)
):
    """
    删除举报记录（仅管理员）
    """
    if not current_user.is_admin:
        raise HTTPException(status_code=403, detail="没有权限访问此功能")
    
    success = crud.delete_report(db, report_id)
    if not success:
        raise HTTPException(status_code=404, detail="举报记录不存在")
    
    return success_response(message="举报记录已删除")

@router.get("/stats", response_model=schemas.ResponseModel)
async def get_report_statistics(
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(database.get_db)
):
    """
    获取举报统计信息（仅管理员）
    """
    if not current_user.is_admin:
        raise HTTPException(status_code=403, detail="没有权限访问此功能")
    
    stats = {
        "total": crud.get_report_count(db),
        "pending": crud.get_report_count(db, "pending"),
        "processing": crud.get_report_count(db, "processing"),
        "resolved": crud.get_report_count(db, "resolved"),
        "rejected": crud.get_report_count(db, "rejected")
    }
    
    return success_response(data=stats, message="获取成功")
```

## 5. 在 main.py 中注册路由

```python
# 在 routes 导入后添加
from routes import reports

app.include_router(reports.router)
```

## 6. 用户提交举报接口 (routes/posts.py 或 routes/comments.py)

```python
@router.post("/{post_id}/report", response_model=schemas.ResponseModel)
async def report_post(
    post_id: int,
    report_data: schemas.ReportCreate,
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(database.get_db)
):
    """
    举报帖子
    """
    post = crud.get_post(db, post_id)
    if not post:
        raise HTTPException(status_code=404, detail="帖子不存在")
    
    # 检查是否已经举报过
    existing_report = db.query(models.Report).filter(
        models.Report.reporter_id == current_user.id,
        models.Report.reported_content_id == post_id,
        models.Report.reported_content_type == models.ContentType.POST
    ).first()
    
    if existing_report:
        raise HTTPException(status_code=400, detail="您已经举报过该帖子")
    
    # 创建举报记录
    new_report = models.Report(
        reporter_id=current_user.id,
        reported_user_id=post.author_id,
        reported_content_type=models.ContentType.POST,
        reported_content_id=post_id,
        reason=report_data.reason,
        description=report_data.description
    )
    
    db.add(new_report)
    db.commit()
    db.refresh(new_report)
    
    return success_response(
        data={"report_id": new_report.id},
        message="举报已提交，我们会尽快处理"
    )
```

## 7. 数据库迁移脚本 (migrations/versions/add_reports_table.py)

```python
"""add reports table

Revision ID: add_reports
Revises: previous_revision
Create Date: 2024-01-01 00:00:00.000000

"""
from alembic import op
import sqlalchemy as sa

revision = 'add_reports'
down_revision = 'previous_revision'

def upgrade():
    # 创建枚举类型
    op.execute("CREATE TYPE reportstatus AS ENUM ('pending', 'processing', 'resolved', 'rejected')")
    op.execute("CREATE TYPE contenttype AS ENUM ('post', 'comment', 'user')")
    
    op.create_table('reports',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('reporter_id', sa.Integer(), nullable=False),
        sa.Column('reported_user_id', sa.Integer(), nullable=False),
        sa.Column('reported_content_type', sa.Enum('post', 'comment', 'user', name='contenttype'), nullable=False),
        sa.Column('reported_content_id', sa.Integer(), nullable=False),
        sa.Column('reason', sa.String(length=255), nullable=False),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('status', sa.Enum('pending', 'processing', 'resolved', 'rejected', name='reportstatus'), nullable=True),
        sa.Column('processed_by', sa.Integer(), nullable=True),
        sa.Column('process_result', sa.Text(), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=True),
        sa.Column('updated_at', sa.DateTime(), nullable=True),
        sa.ForeignKeyConstraint(['reporter_id'], ['users.id'], ),
        sa.ForeignKeyConstraint(['reported_user_id'], ['users.id'], ),
        sa.ForeignKeyConstraint(['processed_by'], ['users.id'], ),
        sa.PrimaryKeyConstraint('id')
    )

def downgrade():
    op.drop_table('reports')
    op.execute("DROP TYPE reportstatus")
    op.execute("DROP TYPE contenttype")
```

## 使用说明

1. 按照上述指南创建相应的文件
2. 运行数据库迁移：`alembic upgrade head`
3. 重启后端服务
4. 前端即可使用举报管理功能

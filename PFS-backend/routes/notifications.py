from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from typing import List, Optional
import crud, schemas
from database import get_db
from core.security import get_current_user

router = APIRouter(prefix="/notifications", tags=["Notifications"])


@router.get("", response_model=schemas.NotificationListResponse)
async def get_notifications(
    type: str = Query("all", description="通知类型：all, like, comment, favorite"),
    page: int = Query(1, ge=1, description="页码"),
    size: int = Query(20, ge=1, le=100, description="每页数量"),
    db: Session = Depends(get_db),
    current_user: schemas.UserInDB = Depends(get_current_user)
):
    """获取当前用户的通知列表"""
    # 获取通知
    notifications, total = crud.get_notifications(
        db=db,
        recipient_id=current_user.id,
        notification_type=type,
        page=page,
        size=size
    )
    
    # 获取各类别计数
    _, like_count = crud.get_notifications(db, current_user.id, "like", 1, 1)
    _, comment_count = crud.get_notifications(db, current_user.id, "comment", 1, 1)
    _, favorite_count = crud.get_notifications(db, current_user.id, "favorite", 1, 1)
    
    # 构建响应数据
    items = []
    for notif in notifications:
        items.append({
            "notification_id": notif.notification_id,
            "type": notif.notification_type,
            "user_id": notif.actor_id,
            "username": notif.actor.username,
            "user_avatar": notif.actor.avatar_url,
            "post_id": notif.post_id,
            "post_title": notif.post.title,
            "comment_content": notif.content,
            "is_read": notif.is_read,
            "created_at": notif.created_at,
            "action_text": f"{'点赞' if notif.notification_type == 'like' else '评论' if notif.notification_type == 'comment' else '收藏'}了你的帖子"
        })
    
    return {
        "status": "success",
        "data": {
            "items": items,
            "total": total,
            "page": page,
            "size": size,
            "counts": {
                "likes": len(like_count) if isinstance(like_count, list) else like_count,
                "comments": len(comment_count) if isinstance(comment_count, list) else comment_count,
                "favorites": len(favorite_count) if isinstance(favorite_count, list) else favorite_count
            }
        }
    }


@router.get("/unread-count")
async def get_unread_count(
    db: Session = Depends(get_db),
    current_user: schemas.UserInDB = Depends(get_current_user)
):
    """获取未读通知数量"""
    count = crud.get_unread_count(db, current_user.id)
    return {
        "status": "success",
        "data": {"count": count}
    }


@router.put("/{notification_id}/read")
async def mark_as_read(
    notification_id: int,
    db: Session = Depends(get_db),
    current_user: schemas.UserInDB = Depends(get_current_user)
):
    """标记单个通知为已读"""
    notification = crud.mark_notification_as_read(
        db=db,
        notification_id=notification_id,
        recipient_id=current_user.id
    )
    
    if not notification:
        raise HTTPException(status_code=404, detail="通知不存在")
    
    return {
        "status": "success",
        "message": "已标记为已读"
    }


@router.post("/mark-read")
async def mark_multiple_as_read(
    notification_ids: List[int],
    db: Session = Depends(get_db),
    current_user: schemas.UserInDB = Depends(get_current_user)
):
    """批量标记通知为已读"""
    updated_count = crud.mark_multiple_as_read(
        db=db,
        recipient_id=current_user.id,
        notification_ids=notification_ids
    )
    
    return {
        "status": "success",
        "message": f"已标记 {updated_count} 条通知为已读"
    }


@router.delete("/{notification_id}")
async def delete_notification(
    notification_id: int,
    db: Session = Depends(get_db),
    current_user: schemas.UserInDB = Depends(get_current_user)
):
    """删除通知"""
    success = crud.delete_notification(
        db=db,
        notification_id=notification_id,
        recipient_id=current_user.id
    )
    
    if not success:
        raise HTTPException(status_code=404, detail="通知不存在")
    
    return {
        "status": "success",
        "message": "通知已删除"
    }

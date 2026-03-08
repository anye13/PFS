from fastapi import APIRouter, Depends, HTTPException, Query, Body
from sqlalchemy.orm import Session
from typing import Optional, List
from datetime import datetime

# 分别导入所需的模块
import schemas
import models
import database
import crud
from core.security import get_current_user
from utils.response import success_response, error_response

router = APIRouter(prefix="/admin", tags=["管理员模块"])


@router.get("/users", response_model=schemas.ResponseModel)
async def get_all_users(
    page: int = Query(1, ge=1),
    size: int = Query(20, le=50),
    username: Optional[str] = Query(None),
    email: Optional[str] = Query(None),
    role: Optional[str] = Query(None),
    status: Optional[str] = Query(None),
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(database.get_db)
):
    """
    获取所有用户（仅管理员）
    """
    if not current_user.is_admin:
        raise HTTPException(status_code=403, detail="没有权限访问此功能")
    
    users, total = crud.get_all_users(db, page, size, username, email, role, status)
    
    user_list = []
    for user in users:
        user_data = {
            "user_id": user.id,
            "username": user.username,
            "email": user.email,
            "bio": user.bio,
            "avatar_url": user.avatar_url,
            "is_active": user.is_active,
            "is_admin": user.is_admin,
            "created_at": user.created_at.isoformat(),
            "updated_at": user.updated_at.isoformat()
        }
        user_list.append(user_data)
    
    pagination_data = {
        "items": user_list,
        "total": total,
        "page": page,
        "size": size,
        "pages": (total + size - 1) // size
    }
    
    return success_response(data=pagination_data, message="获取成功")


@router.put("/users/{user_id}/status", response_model=schemas.ResponseModel)
async def update_user_status(
    user_id: int,
    status: str = Query(..., regex="^(active|banned)$"),
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(database.get_db)
):
    """
    更新用户状态（仅管理员）
    """
    if not current_user.is_admin:
        raise HTTPException(status_code=403, detail="没有权限访问此功能")
    
    updated_user = crud.update_user_status(db, user_id, status)
    if not updated_user:
        raise HTTPException(status_code=404, detail="用户不存在")
    
    return success_response(
        data={
            "user_id": updated_user.id,
            "username": updated_user.username,
            "is_active": updated_user.is_active
        },
        message=f"用户状态已更新为{status}"
    )


@router.put("/users/{user_id}/role", response_model=schemas.ResponseModel)
async def update_user_role(
    user_id: int,
    is_admin: bool = Query(...),
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(database.get_db)
):
    """
    更新用户角色（仅管理员）
    """
    if not current_user.is_admin:
        raise HTTPException(status_code=403, detail="没有权限访问此功能")
    
    updated_user = crud.update_user_role(db, user_id, is_admin)
    if not updated_user:
        raise HTTPException(status_code=404, detail="用户不存在")
    
    role = "管理员" if updated_user.is_admin else "普通用户"
    
    return success_response(
        data={
            "user_id": updated_user.id,
            "username": updated_user.username,
            "is_admin": updated_user.is_admin
        },
        message=f"用户角色已更新为{role}"
    )


@router.get("/posts", response_model=schemas.ResponseModel)
async def get_all_posts(
    page: int = Query(1, ge=1),
    size: int = Query(20, le=50),
    status: Optional[str] = Query(None),
    user_id: Optional[int] = Query(None),
    hashtag: Optional[str] = Query(None),
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(database.get_db)
):
    """
    获取所有帖子（仅管理员）
    """
    if not current_user.is_admin:
        raise HTTPException(status_code=403, detail="没有权限访问此功能")
    
    posts, total = crud.get_all_posts(db, page, size, status, user_id, hashtag)
    
    post_list = []
    for post in posts:
        post_data = {
            "post_id": post.id,
            "title": post.title,
            "content_preview": post.content[:100] if post.content else "",
            "cover_image": post.cover_image,
            "user": {
                "user_id": post.author.id,
                "username": post.author.username,
                "avatar_url": post.author.avatar_url
            },
            "status": post.status,
            "like_count": len(post.likes),
            "comment_count": len(post.comments),
            "hashtags": [tag.name for tag in post.hashtags],
            "created_at": post.created_at.isoformat()
        }
        post_list.append(post_data)
    
    pagination_data = {
        "items": post_list,
        "total": total,
        "page": page,
        "size": size,
        "pages": (total + size - 1) // size
    }
    
    return success_response(data=pagination_data, message="获取成功")


@router.put("/posts/{post_id}/status", response_model=schemas.ResponseModel)
async def update_post_status(
    post_id: int,
    status: str = Query(..., regex="^(published|hidden|pending)$"),
    reason: Optional[str] = Query(None),
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(database.get_db)
):
    """
    更新帖子状态（仅管理员）
    """
    if not current_user.is_admin:
        raise HTTPException(status_code=403, detail="没有权限访问此功能")
    
    updated_post = crud.update_post_status(db, post_id, status, reason)
    if not updated_post:
        raise HTTPException(status_code=404, detail="帖子不存在")
    
    return success_response(
        data={
            "post_id": updated_post.id,
            "title": updated_post.title,
            "status": updated_post.status
        },
        message=f"帖子状态已更新为{status}"
    )


@router.get("/stats", response_model=schemas.ResponseModel)
async def get_system_stats(
    period: str = Query("week", regex="^(today|week|month|year)$"),
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(database.get_db)
):
    """
    获取系统统计信息（仅管理员）
    """
    if not current_user.is_admin:
        raise HTTPException(status_code=403, detail="没有权限访问此功能")
    
    total_users = crud.get_total_user_count(db)
    total_posts = crud.get_total_post_count(db)
    total_comments = crud.get_total_comment_count(db)
    total_pets = crud.get_total_pet_count(db)
    
    # 获取新增统计
    new_users = crud.get_new_user_count(db, period)
    new_posts = crud.get_new_post_count(db, period)
    new_comments = crud.get_new_comment_count(db, period)
    
    stats = {
        "overview": {
            "total_users": total_users,
            "total_posts": total_posts,
            "total_comments": total_comments,
            "total_pets": total_pets
        },
        "recent_activity": {
            "new_users": new_users,
            "new_posts": new_posts,
            "new_comments": new_comments
        },
        "period": period,
        "updated_at": datetime.utcnow().isoformat()
    }
    
    return success_response(data=stats, message="获取统计信息成功")


@router.delete("/users/{user_id}", response_model=schemas.ResponseModel)
async def delete_user(
    user_id: int,
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(database.get_db)
):
    """
    删除用户（仅管理员）
    """
    if not current_user.is_admin:
        raise HTTPException(status_code=403, detail="没有权限访问此功能")
    
    # 不能删除自己
    if current_user.id == user_id:
        raise HTTPException(status_code=400, detail="不能删除自己的账户")
    
    user = crud.get_user(db, user_id)
    if not user:
        raise HTTPException(status_code=404, detail="用户不存在")
    
    # 删除用户及其相关内容
    username = user.username
    db.delete(user)
    db.commit()
    
    return success_response(
        data={"user_id": user_id, "username": username},
        message=f"用户 {username} 已被删除"
    )


@router.delete("/posts/{post_id}", response_model=schemas.ResponseModel)
async def delete_post(
    post_id: int,
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(database.get_db)
):
    """
    删除帖子（仅管理员）
    """
    if not current_user.is_admin:
        raise HTTPException(status_code=403, detail="没有权限访问此功能")
    
    post = crud.get_post(db, post_id)
    if not post:
        raise HTTPException(status_code=404, detail="帖子不存在")
    
    title = post.title
    db.delete(post)
    db.commit()
    
    return success_response(
        data={"post_id": post_id, "title": title},
        message=f"帖子 '{title}' 已被删除"
    )


@router.post("/posts/batch-delete", response_model=schemas.ResponseModel)
async def batch_delete_posts(
    post_ids: List[int] = Body(..., embed=True),
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(database.get_db)
):
    """
    批量删除帖子（仅管理员）
    """
    if not current_user.is_admin:
        raise HTTPException(status_code=403, detail="没有权限访问此功能")
    
    if not post_ids:
        raise HTTPException(status_code=400, detail="请提供要删除的帖子ID列表")
    
    try:
        deleted_count, deleted_posts = crud.batch_delete_posts(db, post_ids)
        
        return success_response(
            data={
                "deleted_count": deleted_count,
                "deleted_posts": deleted_posts
            },
            message=f"成功删除 {deleted_count} 个帖子"
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"批量删除失败: {str(e)}")


@router.post("/posts/batch-update-status", response_model=schemas.ResponseModel)
async def batch_update_posts_status(
    post_ids: List[int] = Body(..., embed=True),
    status: str = Body(..., embed=True),
    reason: Optional[str] = Body(None, embed=True),
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(database.get_db)
):
    """
    批量更新帖子状态（仅管理员）
    """
    if not current_user.is_admin:
        raise HTTPException(status_code=403, detail="没有权限访问此功能")
    
    if not post_ids:
        raise HTTPException(status_code=400, detail="请提供要更新的帖子ID列表")
    
    if status not in ["published", "hidden", "pending"]:
        raise HTTPException(status_code=400, detail="无效的帖子状态")
    
    try:
        updated_count = crud.batch_update_posts_status(db, post_ids, status, reason)
        
        status_map = {
            "published": "已发布",
            "hidden": "已隐藏",
            "pending": "待审核"
        }
        
        return success_response(
            data={
                "updated_count": updated_count,
                "status": status
            },
            message=f"成功更新 {updated_count} 个帖子状态为{status_map[status]}"
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"批量更新失败: {str(e)}")


@router.post("/posts/batch-update", response_model=schemas.ResponseModel)
async def batch_update_posts(
    post_ids: List[int] = Body(..., embed=True),
    updates: dict = Body(..., embed=True),
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(database.get_db)
):
    """
    批量更新帖子（仅管理员）
    """
    if not current_user.is_admin:
        raise HTTPException(status_code=403, detail="没有权限访问此功能")
    
    if not post_ids:
        raise HTTPException(status_code=400, detail="请提供要更新的帖子ID列表")
    
    try:
        total_updated = 0
        
        # 更新状态
        if "status" in updates:
            updated = crud.batch_update_posts_status(db, post_ids, updates["status"])
            total_updated = max(total_updated, updated)
        
        # 更新时间范围
        if "date_range" in updates:
            date_range = updates["date_range"]
            updated = crud.batch_update_posts_date_range(
                db, 
                post_ids, 
                date_range.get("start"), 
                date_range.get("end")
            )
            total_updated = max(total_updated, updated)
        
        return success_response(
            data={
                "updated_count": total_updated,
                "updates": updates
            },
            message=f"成功批量更新 {len(post_ids)} 个帖子"
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"批量更新失败: {str(e)}")


@router.get("/dashboard", response_model=schemas.ResponseModel)
async def get_dashboard_data(
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(database.get_db)
):
    """
    获取管理员仪表盘数据（仅管理员）
    """
    if not current_user.is_admin:
        raise HTTPException(status_code=403, detail="没有权限访问此功能")
    
    # 获取各项统计数据
    total_users = crud.get_total_user_count(db)
    total_posts = crud.get_total_post_count(db)
    total_comments = crud.get_total_comment_count(db)
    total_pets = crud.get_total_pet_count(db)
    
    # 获取今日新增数据
    today_users = crud.get_new_user_count(db, "today")
    today_posts = crud.get_new_post_count(db, "today")
    today_comments = crud.get_new_comment_count(db, "today")
    
    # 获取待审核内容
    pending_posts = crud.get_pending_post_count(db)
    
    dashboard_data = {
        "statistics": {
            "total_users": total_users,
            "total_posts": total_posts,
            "total_comments": total_comments,
            "total_pets": total_pets
        },
        "today_growth": {
            "new_users": today_users,
            "new_posts": today_posts,
            "new_comments": today_comments
        },
        "pending_review": {
            "posts": pending_posts
        },
        "updated_at": datetime.utcnow().isoformat()
    }
    
    return success_response(data=dashboard_data, message="获取仪表盘数据成功")
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from typing import List, Optional

# 分别导入所需的模块
import schemas
import models
import database
import crud
from core.security import get_current_user
from utils.response import success_response, error_response

router = APIRouter(prefix="/users", tags=["用户模块"])


@router.get("/{user_id}", response_model=schemas.ResponseModel)
async def get_user(user_id: int, db: Session = Depends(database.get_db), current_user: Optional[models.User] = Depends(get_current_user)):
    """
    获取指定用户信息
    """
    user = crud.get_user(db, user_id)
    if not user:
        raise HTTPException(status_code=404, detail="用户不存在")
    
    # 判断当前用户是否关注了目标用户
    is_following = False
    if current_user:
        is_following = crud.check_if_following(db, current_user.id, user_id)
    
    user_data = {
        "user_id": user.id,
        "username": user.username,
        "email": user.email,
        "avatar_url": user.avatar_url,
        "bio": user.bio,
        "post_count": len(user.posts),
        "follower_count": len(user.followers),
        "following_count": len(user.following),
        "created_at": user.created_at.isoformat(),
        "is_admin": user.is_admin,
        "is_following": is_following  # 添加关注状态
    }
    
    return success_response(data=user_data, message="获取成功")


@router.put("/{user_id}", response_model=schemas.ResponseModel)
async def update_user(
    user_id: int,
    user_update: schemas.UserUpdate,
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(database.get_db)
):
    """
    更新用户信息
    """
    if current_user.id != user_id and not current_user.is_admin:
        raise HTTPException(status_code=403, detail="没有权限修改此用户")
    
    updated_user = crud.update_user(db, user_id, user_update)
    
    user_data = {
        "user_id": updated_user.id,
        "username": updated_user.username,
        "email": updated_user.email,
        "avatar_url": updated_user.avatar_url,
        "bio": updated_user.bio,
        "created_at": updated_user.created_at.isoformat(),
        "updated_at": updated_user.updated_at.isoformat() if updated_user.updated_at else None
    }
    
    return success_response(data=user_data, message="更新成功")


@router.get("/{user_id}/posts", response_model=schemas.ResponseModel)
async def get_user_posts(
    user_id: int,
    page: int = Query(1, ge=1),
    size: int = Query(10, le=50),
    sort_by: str = Query("created_at"),
    order: str = Query("desc"),
    db: Session = Depends(database.get_db)
):
    """
    获取用户发布的帖子列表
    """
    posts, total = crud.get_user_posts(db, user_id, page, size, sort_by, order)
    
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
            "like_count": len(post.likes),
            "comment_count": len(post.comments),
            "hashtags": [tag.name for tag in post.hashtags],
            "created_at": post.created_at.isoformat(),
            "has_liked": False  # 这里应该根据当前用户判断是否点赞，需要当前用户上下文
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


@router.post("/{user_id}/follow", response_model=schemas.ResponseModel)
async def follow_user(
    user_id: int,
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(database.get_db)
):
    """
    关注或取消关注用户
    """
    if current_user.id == user_id:
        raise HTTPException(status_code=400, detail="不能关注自己")
    
    target_user = crud.get_user(db, user_id)
    if not target_user:
        raise HTTPException(status_code=404, detail="用户不存在")
    
    is_following = crud.toggle_follow_user(db, current_user.id, user_id)
    
    message = "关注成功" if is_following else "取消关注成功"
    return success_response(data={"following": is_following}, message=message)


@router.get("/{user_id}/following", response_model=schemas.ResponseModel)
async def get_following_users(
    user_id: int,
    page: int = Query(1, ge=1),
    size: int = Query(20, le=50),
    db: Session = Depends(database.get_db)
):
    """
    获取用户关注的用户列表
    """
    following_users, total = crud.get_following_users(db, user_id, page, size)
    
    user_list = []
    for user in following_users:
        user_data = {
            "user_id": user.id,
            "username": user.username,
            "avatar_url": user.avatar_url,
            "bio": user.bio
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


@router.get("/{user_id}/followers", response_model=schemas.ResponseModel)
async def get_followers(
    user_id: int,
    page: int = Query(1, ge=1),
    size: int = Query(20, le=50),
    db: Session = Depends(database.get_db)
):
    """
    获取用户的粉丝列表
    """
    followers, total = crud.get_followers(db, user_id, page, size)
    
    user_list = []
    for user in followers:
        user_data = {
            "user_id": user.id,
            "username": user.username,
            "avatar_url": user.avatar_url,
            "bio": user.bio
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


@router.get("/{user_id}/favorites", response_model=schemas.ResponseModel)
async def get_user_favorites(
    user_id: int,
    page: int = Query(1, ge=1),
    size: int = Query(20, le=50),
    db: Session = Depends(database.get_db)
):
    """
    获取用户收藏的帖子列表
    """
    favorites, total = crud.get_user_favorites(db, user_id, page, size)
    
    favorite_list = []
    for fav in favorites:
        post = fav.post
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
            "like_count": len(post.likes),
            "comment_count": len(post.comments),
            "hashtags": [tag.name for tag in post.hashtags],
            "created_at": post.created_at.isoformat(),
            "has_liked": False
        }
        favorite_list.append(post_data)
    
    pagination_data = {
        "items": favorite_list,
        "total": total,
        "page": page,
        "size": size,
        "pages": (total + size - 1) // size
    }
    
    return success_response(data=pagination_data, message="获取成功")
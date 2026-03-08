from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import Optional

# 分别导入所需的模块
import schemas
import models
import database
import crud
from core.security import get_current_user
from utils.response import success_response, error_response

router = APIRouter(prefix="/search", tags=["搜索模块"])


@router.get("/posts")
async def search_posts(
    query: str,
    page: int = 1,
    size: int = 20,
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(database.get_db)
):
    """
    搜索帖子
    """
    if not query.strip():
        raise HTTPException(status_code=400, detail="搜索关键词不能为空")
    
    # 保存搜索历史
    crud.save_search_history(db, current_user.id, query, "post")
    
    posts, total = crud.search_posts(db, query, page, size)
    
    post_list = []
    for post in posts:
        post_list.append({
            "id": post.id,
            "title": post.title,
            "content": post.content[:100] + "..." if len(post.content) > 100 else post.content,
            "cover_image": post.cover_image,
            "author": {
                "id": post.author.id,
                "username": post.author.username,
                "avatar_url": post.author.avatar_url
            },
            "like_count": len(post.likes),
            "comment_count": len(post.comments),
            "created_at": post.created_at.isoformat()
        })
    
    return success_response(
        data={
            "posts": post_list,
            "pagination": {
                "page": page,
                "size": size,
                "total": total,
                "pages": (total + size - 1) // size
            }
        },
        message="搜索成功"
    )


@router.get("/users")
async def search_users(
    query: str,
    page: int = 1,
    size: int = 20,
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(database.get_db)
):
    """
    搜索用户
    """
    if not query.strip():
        raise HTTPException(status_code=400, detail="搜索关键词不能为空")
    
    # 保存搜索历史
    crud.save_search_history(db, current_user.id, query, "user")
    
    users, total = crud.search_users(db, query, page, size)
    
    user_list = []
    for user in users:
        user_list.append({
            "id": user.id,
            "username": user.username,
            "email": user.email,
            "avatar_url": user.avatar_url,
            "bio": user.bio,
            "post_count": len(user.posts),
            "follower_count": len(user.followers),
            "following_count": len(user.following),
            "created_at": user.created_at.isoformat()
        })
    
    return success_response(
        data={
            "users": user_list,
            "pagination": {
                "page": page,
                "size": size,
                "total": total,
                "pages": (total + size - 1) // size
            }
        },
        message="搜索成功"
    )


@router.get("/hashtags")
async def search_hashtags(
    query: str,
    page: int = 1,
    size: int = 20,
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(database.get_db)
):
    """
    搜索话题标签
    """
    if not query.strip():
        raise HTTPException(status_code=400, detail="搜索关键词不能为空")
    
    # 保存搜索历史
    crud.save_search_history(db, current_user.id, query, "hashtag")
    
    hashtags, total = crud.search_hashtags(db, query, page, size)
    
    hashtag_list = []
    for hashtag in hashtags:
        hashtag_list.append({
            "id": hashtag.id,
            "name": hashtag.name,
            "post_count": len(hashtag.posts),
            "created_at": hashtag.created_at.isoformat()
        })
    
    return success_response(
        data={
            "hashtags": hashtag_list,
            "pagination": {
                "page": page,
                "size": size,
                "total": total,
                "pages": (total + size - 1) // size
            }
        },
        message="搜索成功"
    )


@router.get("/history")
async def get_search_history(
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(database.get_db)
):
    """
    获取用户搜索历史
    """
    # 获取最近20条搜索记录
    histories, total = crud.get_user_search_history(db, current_user.id, 1, 20)
    
    history_list = []
    for history in histories:
        history_list.append({
            "id": history.id,
            "query": history.query,
            "search_type": history.search_type,
            "created_at": history.created_at.isoformat()
        })
    
    return success_response(
        data={
            "histories": history_list,
            "total": total
        },
        message="获取搜索历史成功"
    )


@router.delete("/history")
async def clear_search_history(
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(database.get_db)
):
    """
    清空用户搜索历史
    """
    result = crud.clear_search_history(db, current_user.id)
    
    if result:
        return success_response(message="搜索历史已清空")
    else:
        raise HTTPException(status_code=500, detail="清空搜索历史失败")


@router.get("")
async def global_search(
    query: str,
    page: int = 1,
    size: int = 10,
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(database.get_db)
):
    """
    全局搜索 - 同时搜索帖子、用户和话题
    """
    if not query.strip():
        raise HTTPException(status_code=400, detail="搜索关键词不能为空")
    
    # 保存搜索历史
    crud.save_search_history(db, current_user.id, query, "general")
    
    # 搜索各类内容
    posts, posts_total = crud.search_posts(db, query, page, size)
    users, users_total = crud.search_users(db, query, page, size)
    hashtags, hashtags_total = crud.search_hashtags(db, query, page, size)
    
    # 构造返回数据
    result = {
        "query": query,
        "posts": {
            "data": [{
                "id": post.id,
                "title": post.title,
                "content": post.content[:100] + "..." if len(post.content) > 100 else post.content,
                "cover_image": post.cover_image,
                "author": {
                    "id": post.author.id,
                    "username": post.author.username,
                    "avatar_url": post.author.avatar_url
                },
                "like_count": len(post.likes),
                "comment_count": len(post.comments),
                "created_at": post.created_at.isoformat()
            } for post in posts],
            "total": posts_total
        },
        "users": {
            "data": [{
                "id": user.id,
                "username": user.username,
                "email": user.email,
                "avatar_url": user.avatar_url,
                "bio": user.bio,
                "post_count": len(user.posts),
                "follower_count": len(user.followers),
                "created_at": user.created_at.isoformat()
            } for user in users],
            "total": users_total
        },
        "hashtags": {
            "data": [{
                "id": hashtag.id,
                "name": hashtag.name,
                "post_count": len(hashtag.posts),
                "created_at": hashtag.created_at.isoformat()
            } for hashtag in hashtags],
            "total": hashtags_total
        }
    }
    
    return success_response(
        data=result,
        message="全局搜索成功"
    )
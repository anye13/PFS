from fastapi import APIRouter, Depends, HTTPException, Query, UploadFile, File, Form, Body, Request
from sqlalchemy.orm import Session
from typing import List, Optional
from datetime import datetime
import os  # 添加os模块导入

# 分别导入所需的模块
import schemas
import models
import database
import crud
from core.security import get_current_user, get_optional_current_user
from utils.response import success_response, error_response

router = APIRouter(prefix="/posts", tags=["帖子模块"])


@router.get("", response_model=schemas.ResponseModel)
async def get_posts_list(
    page: int = Query(1, ge=1),
    size: int = Query(20, le=50),
    hashtag: Optional[str] = Query(None),
    user_id: Optional[int] = Query(None),
    sort_by: str = Query("created_at"),
    order: str = Query("desc"),
    only_following: bool = Query(False),
    current_user: Optional[models.User] = Depends(get_optional_current_user),
    db: Session = Depends(database.get_db)
):
    """
    获取帖子列表（首页瀑布流）
    """
    posts, total = crud.get_posts(
        db, page, size, hashtag, user_id, sort_by, order, 
        only_following, current_user.id if current_user else None
    )
    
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
            "has_liked": current_user.id in [like.user_id for like in post.likes] if current_user else False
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


# 专门为FormData创建的端点
@router.post("/form", response_model=schemas.ResponseModel)
async def create_post_form(
    title: str = Form(...),
    content: str = Form(...),
    hashtags: Optional[str] = Form(None),
    images: List[UploadFile] = File(None),
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(database.get_db)
):
    """
    创建新帖子 (FormData专用)
    """
    hashtag_list = hashtags.split(",") if hashtags else []
    
    post = crud.create_post(
        db, 
        title=title, 
        content=content, 
        author_id=current_user.id, 
        hashtags=hashtag_list,
        images=images
    )
    
    post_data = {
        "post_id": post.id,
        "title": post.title,
        "content": post.content,
        "cover_image": post.cover_image,
        "user": {
            "user_id": post.author.id,
            "username": post.author.username,
            "avatar_url": post.author.avatar_url
        },
        "hashtags": [tag.name for tag in post.hashtags],
        "created_at": post.created_at.isoformat()
    }
    
    return success_response(data=post_data, message="帖子创建成功")


@router.post("", response_model=schemas.ResponseModel)
async def create_post(
    title: str = Form(...),
    content: str = Form(...),
    hashtags: Optional[str] = Form(None),
    images: List[UploadFile] = File(default=[]),
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(database.get_db)
):
    """
    创建新帖子
    """
    hashtag_list = hashtags.split(",") if hashtags else []
    
    # 处理媒体文件上传（图片和视频）
    uploaded_media = []
    for media_file in images:
        if media_file and media_file.filename:
            # 验证文件类型
            allowed_image_extensions = {'.png', '.jpg', '.jpeg', '.gif', '.webp'}
            allowed_video_extensions = {'.mp4', '.avi', '.mov', '.wmv', '.flv', '.webm'}
            file_ext = os.path.splitext(media_file.filename)[1].lower()
            
            # 检查是否为允许的格式
            if file_ext not in allowed_image_extensions and file_ext not in allowed_video_extensions:
                continue
            
            # 设置文件大小限制（图片5MB，视频50MB）
            content_data = await media_file.read()
            max_size = 50 * 1024 * 1024 if file_ext in allowed_video_extensions else 5 * 1024 * 1024
            if len(content_data) > max_size:
                continue
            
            # 重置文件指针
            await media_file.seek(0)
            uploaded_media.append(media_file)
    
    post = await crud.create_post(
        db, 
        title=title, 
        content=content, 
        author_id=current_user.id, 
        hashtags=hashtag_list,
        images=uploaded_media
    )
    
    # 分离图片和视频
    images = []
    videos = []
    if hasattr(post, 'media'):
        for media in post.media:
            if media.media_type == 'image':
                images.append(media.url)
            elif media.media_type == 'video':
                videos.append(media.url)
    
    post_data = {
        "post_id": post.id,
        "title": post.title,
        "content": post.content,
        "cover_image": post.cover_image,
        "images": images,
        "videos": videos,
        "user": {
            "user_id": post.author.id,
            "username": post.author.username,
            "avatar_url": post.author.avatar_url
        },
        "hashtags": [tag.name for tag in post.hashtags],
        "created_at": post.created_at.isoformat()
    }
    
    return success_response(data=post_data, message="帖子创建成功")


@router.get("/{post_id}", response_model=schemas.ResponseModel)
async def get_post_detail(
    post_id: int,
    current_user: Optional[models.User] = Depends(get_optional_current_user),
    db: Session = Depends(database.get_db)
):
    """
    获取帖子详情
    """
    post = crud.get_post(db, post_id)
    if not post:
        raise HTTPException(status_code=404, detail="帖子不存在")
    
    # 分离图片和视频
    images = []
    videos = []
    if hasattr(post, 'media'):
        for media in post.media:
            if media.media_type == 'image':
                images.append(media.url)
            elif media.media_type == 'video':
                videos.append(media.url)
    
    post_data = {
        "post_id": post.id,
        "title": post.title,
        "content": post.content,
        "images": images,
        "videos": videos,
        "user": {
            "user_id": post.author.id,
            "username": post.author.username,
            "avatar_url": post.author.avatar_url
        },
        "like_count": len(post.likes),
        "comment_count": len(post.comments),
        "has_liked": current_user.id in [like.user_id for like in post.likes] if current_user else False,
        "has_favorited": current_user.id in [fav.user_id for fav in post.favorites] if current_user else False,
        "hashtags": [tag.name for tag in post.hashtags],
        "created_at": post.created_at.isoformat(),
        "updated_at": post.updated_at.isoformat()
    }
    
    # 返回帖子详情
    
    return success_response(data=post_data, message="获取成功")


@router.put("/{post_id}", response_model=schemas.ResponseModel)
async def update_post(
    post_id: int,
    post_update: schemas.PostUpdate,
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(database.get_db)
):
    """
    更新帖子内容
    """
    post = crud.get_post(db, post_id)
    if not post:
        raise HTTPException(status_code=404, detail="帖子不存在")
    
    if post.author_id != current_user.id and not current_user.is_admin:
        raise HTTPException(status_code=403, detail="没有权限修改此帖子")
    
    updated_post = crud.update_post(db, post_id, post_update)
    
    post_data = {
        "post_id": updated_post.id,
        "title": updated_post.title,
        "content": updated_post.content,
        "hashtags": [tag.name for tag in updated_post.hashtags]
    }
    
    return success_response(data=post_data, message="帖子更新成功")


@router.delete("/{post_id}", response_model=schemas.ResponseModel)
async def delete_post(
    post_id: int,
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(database.get_db)
):
    """
    删除帖子
    """
    post = crud.get_post(db, post_id)
    if not post:
        raise HTTPException(status_code=404, detail="帖子不存在")
    
    if post.author_id != current_user.id and not current_user.is_admin:
        raise HTTPException(status_code=403, detail="没有权限删除此帖子")
    
    crud.delete_post(db, post_id)
    
    return success_response(message="帖子删除成功")


@router.post("/{post_id}/like", response_model=schemas.ResponseModel)
async def like_post(
    post_id: int,
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(database.get_db)
):
    """
    点赞或取消点赞帖子
    """
    post = crud.get_post(db, post_id)
    if not post:
        raise HTTPException(status_code=404, detail="帖子不存在")
    
    liked = crud.toggle_like_post(db, current_user.id, post_id)
    
    post = crud.get_post(db, post_id)  # 重新获取帖子以获取最新的点赞数
    message = "点赞成功" if liked else "取消点赞成功"
    
    return success_response(
        data={
            "liked": liked,
            "like_count": len(post.likes)
        },
        message=message
    )


@router.post("/{post_id}/favorite", response_model=schemas.ResponseModel)
async def favorite_post(
    post_id: int,
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(database.get_db)
):
    """
    收藏或取消收藏帖子
    """
    post = crud.get_post(db, post_id)
    if not post:
        raise HTTPException(status_code=404, detail="帖子不存在")
    
    favorited = crud.toggle_favorite_post(db, current_user.id, post_id)
    
    message = "收藏成功" if favorited else "取消收藏成功"
    return success_response(
        data={"favorited": favorited},
        message=message
    )


@router.get("/favorites", response_model=schemas.ResponseModel)
async def get_favorites(
    page: int = Query(1, ge=1),
    size: int = Query(20, le=50),
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(database.get_db)
):
    """
    获取当前用户收藏的帖子列表
    """
    favorites, total = crud.get_user_favorites(db, current_user.id, page, size)
    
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
            "has_liked": True  # 当前用户已收藏该帖子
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


@router.get("/{post_id}/comments", response_model=schemas.ResponseModel)
async def get_post_comments(
    post_id: int,
    page: int = Query(1, ge=1),
    size: int = Query(20, le=50),
    sort_by: str = Query("created_at"),
    order: str = Query("desc"),
    current_user: Optional[models.User] = Depends(get_optional_current_user),
    db: Session = Depends(database.get_db)
):
    """
    获取帖子评论列表
    """
    # 验证帖子是否存在
    post = crud.get_post(db, post_id)
    if not post:
        raise HTTPException(status_code=404, detail="帖子不存在")
    
    comments, total = crud.get_comments(db, post_id, page, size)
    
    comment_list = []
    for comment in comments:
        # 获取评论点赞信息
        like_count = crud.get_comment_like_count(db, comment.id)
        has_liked = False
        if current_user:
            has_liked = crud.is_comment_liked_by_user(db, comment.id, current_user.id)
        
        # 获取回复信息
        replies = []
        for reply in comment.replies:
            reply_like_count = crud.get_comment_like_count(db, reply.id)
            reply_has_liked = False
            if current_user:
                reply_has_liked = crud.is_comment_liked_by_user(db, reply.id, current_user.id)
            
            reply_data = {
                "comment_id": reply.id,
                "content": reply.content,
                "image_url": reply.image_url,  # 添加图片URL字段
                "user": {
                    "user_id": reply.author.id,
                    "username": reply.author.username,
                    "avatar_url": reply.author.avatar_url
                },
                "reply_to_id": reply.reply_to_id,
                "created_at": reply.created_at.isoformat(),
                "is_author": reply.author_id == current_user.id if current_user else False,
                "has_liked": reply_has_liked,
                "like_count": reply_like_count
            }
            replies.append(reply_data)
        
        comment_data = {
            "comment_id": comment.id,
            "content": comment.content,
            "image_url": comment.image_url,  # 添加图片URL字段
            "user": {
                "user_id": comment.author.id,
                "username": comment.author.username,
                "avatar_url": comment.author.avatar_url
            },
            "reply_to": {
                "user_id": comment.parent.author.id,
                "username": comment.parent.author.username
            } if comment.parent else None,
            "reply_to_id": comment.reply_to_id,  # 添加这个字段
            "created_at": comment.created_at.isoformat(),
            "is_author": comment.author_id == current_user.id if current_user else False,
            "has_liked": has_liked,
            "like_count": like_count,
            "replies": replies
        }
        comment_list.append(comment_data)
    
    pagination_data = {
        "items": comment_list,
        "total": total,
        "page": page,
        "size": size,
        "pages": (total + size - 1) // size
    }
    
    return success_response(data=pagination_data, message="获取成功")


@router.post("/{post_id}/comments", response_model=schemas.ResponseModel)
async def create_post_comment(
    post_id: int,
    comment_data: schemas.CommentCreate,
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(database.get_db)
):
    """
    为帖子创建评论
    """
    # 验证帖子是否存在
    post = crud.get_post(db, post_id)
    if not post:
        raise HTTPException(status_code=404, detail="帖子不存在")
    
    comment = crud.create_comment(db, comment_data, post_id, current_user.id)
    
    comment_data = {
        "comment_id": comment.id,
        "content": comment.content,
        "image_url": comment.image_url,  # 添加图片URL字段
        "user": {
            "user_id": comment.author.id,
            "username": comment.author.username,
            "avatar_url": comment.author.avatar_url
        },
        "created_at": comment.created_at.isoformat()
    }
    
    return success_response(data=comment_data, message="评论创建成功")
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session, joinedload
from typing import List, Optional

# 分别导入所需的模块
import schemas
import models
import database
import crud
from core.security import get_current_user, get_optional_current_user
from utils.response import success_response, error_response

router = APIRouter(prefix="/comments", tags=["评论模块"])


@router.get("/{post_id}", response_model=schemas.ResponseModel)
async def get_comments(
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
    # 注意：目前CRUD中的get_comments已经默认按created_at desc排序
    # 这里的参数保留是为了API一致性，实际排序在CRUD层处理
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
            "image_url": comment.image_url,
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


@router.post("/{post_id}", response_model=schemas.ResponseModel)
async def create_comment(
    post_id: int,
    comment_data: schemas.CommentCreate,
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(database.get_db)
):
    """
    创建评论
    """
    comment = crud.create_comment(db, comment_data, post_id, current_user.id)
    
    # 获取帖子信息，创建通知
    post = crud.get_post(db, post_id)
    if post and post.author_id != current_user.id:
        # 创建评论通知
        try:
            crud.create_notification(
                db=db,
                recipient_id=post.author_id,  # 帖子作者收到通知
                actor_id=current_user.id,     # 当前用户发起的动作
                post_id=post_id,
                notification_type="comment",
                comment_id=comment.id,
                content=comment_data.content[:200]  # 保存评论内容前 200 字符
            )
        except Exception as e:
            # 通知创建失败不影响评论创建
            print(f"创建通知失败：{e}")
    
    comment_data_response = {
        "comment_id": comment.id,
        "content": comment.content,
        "image_url": comment.image_url,
        "user": {
            "user_id": comment.author.id,
            "username": comment.author.username,
            "avatar_url": comment.author.avatar_url
        },
        "created_at": comment.created_at.isoformat()
    }
    
    return success_response(data=comment_data_response, message="评论创建成功")


@router.put("/{comment_id}", response_model=schemas.ResponseModel)
async def update_comment(
    comment_id: int,
    comment_update: schemas.CommentUpdate,
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(database.get_db)
):
    """
    更新评论
    """
    comment = crud.get_comment(db, comment_id)
    if not comment:
        raise HTTPException(status_code=404, detail="评论不存在")
    
    if comment.author_id != current_user.id:
        raise HTTPException(status_code=403, detail="没有权限修改此评论")
    
    updated_comment = crud.update_comment(db, comment_id, comment_update)
    
    comment_data = {
        "comment_id": updated_comment.id,
        "content": updated_comment.content
    }
    
    return success_response(data=comment_data, message="评论更新成功")


@router.delete("/{comment_id}", response_model=schemas.ResponseModel)
async def delete_comment(
    comment_id: int,
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(database.get_db)
):
    """
    删除评论
    """
    comment = crud.get_comment(db, comment_id)
    if not comment:
        raise HTTPException(status_code=404, detail="评论不存在")
    
    if comment.author_id != current_user.id and not current_user.is_admin:
        raise HTTPException(status_code=403, detail="没有权限删除此评论")
    
    crud.delete_comment(db, comment_id)
    
    return success_response(message="评论删除成功")


@router.post("/{comment_id}/like", response_model=schemas.ResponseModel)
async def like_comment(
    comment_id: int,
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(database.get_db)
):
    """
    点赞/取消点赞评论
    """
    # 检查评论是否存在
    comment = crud.get_comment(db, comment_id)
    if not comment:
        raise HTTPException(status_code=404, detail="评论不存在")
    
    # 执行点赞/取消点赞操作
    liked = crud.like_comment(db, comment_id, current_user.id)
    
    # 获取最新的点赞数
    like_count = crud.get_comment_like_count(db, comment_id)
    
    return success_response(
        data={
            "liked": liked,
            "like_count": like_count
        },
        message="点赞成功" if liked else "取消点赞成功"
    )


@router.post("/{comment_id}/reply", response_model=schemas.ResponseModel)
async def reply_comment(
    comment_id: int,
    reply_data: schemas.CommentCreate,
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(database.get_db)
):
    """
    回复评论
    """
    try:
        # 执行回复操作
        reply = crud.reply_to_comment(db, comment_id, reply_data.content, current_user.id, getattr(reply_data, 'image_url', None))
        
        # 构造返回数据
        reply_data_response = {
            "comment_id": reply.id,
            "content": reply.content,
            "image_url": reply.image_url,
            "user": {
                "user_id": reply.author.id,
                "username": reply.author.username,
                "avatar_url": reply.author.avatar_url
            },
            "reply_to_id": reply.reply_to_id,
            "created_at": reply.created_at.isoformat()
        }
        
        return success_response(
            data=reply_data_response,
            message="回复成功"
        )
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
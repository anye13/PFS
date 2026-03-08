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

router = APIRouter(prefix="/messages", tags=["消息模块"])


@router.get("", response_model=schemas.ResponseModel)
async def get_user_messages(
    page: int = Query(1, ge=1),
    size: int = Query(20, le=50),
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(database.get_db)
):
    """
    获取用户消息列表
    """
    conversations, total = crud.get_user_conversations(db, current_user.id, page, size)
    
    conversation_list = []
    for conv in conversations:
        # 获取最近的消息
        messages, _ = crud.get_conversation_messages(db, conv.id, 1, 1)
        last_message = messages[0] if messages else None
        
        conversation_data = {
            "conversation_id": conv.id,
            "participants": [
                {
                    "user_id": participant.id,
                    "username": participant.username,
                    "avatar_url": participant.avatar_url
                }
                for participant in conv.participants if participant.id != current_user.id
            ],
            "last_message": {
                "content": last_message.content if last_message else "",
                "created_at": last_message.created_at.isoformat() if last_message else None,
                "is_read": last_message.is_read if last_message else True
            },
            "unread_count": crud.get_unread_messages_count(db, conv.id, current_user.id),
            "updated_at": conv.updated_at.isoformat()
        }
        conversation_list.append(conversation_data)
    
    pagination_data = {
        "items": conversation_list,
        "total": total,
        "page": page,
        "size": size,
        "pages": (total + size - 1) // size
    }
    
    return success_response(data=pagination_data, message="获取成功")


@router.get("/{conversation_id}", response_model=schemas.ResponseModel)
async def get_conversation_messages(
    conversation_id: int,
    page: int = Query(1, ge=1),
    size: int = Query(20, le=50),
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(database.get_db)
):
    """
    获取会话消息
    """
    conv = crud.get_conversation(db, conversation_id)
    if not conv or current_user.id not in [p.id for p in conv.participants]:
        raise HTTPException(status_code=404, detail="会话不存在或无权访问")
    
    messages, total = crud.get_conversation_messages(db, conversation_id, page, size)
    
    # 标记消息为已读
    crud.mark_messages_as_read(db, conversation_id, current_user.id)
    
    message_list = []
    for msg in reversed(messages):  # 按时间倒序排列
        message_data = {
            "message_id": msg.id,
            "content": msg.content,
            "sender": {
                "user_id": msg.sender.id,
                "username": msg.sender.username,
                "avatar_url": msg.sender.avatar_url
            },
            "is_read": msg.is_read,
            "created_at": msg.created_at.isoformat()
        }
        message_list.append(message_data)
    
    pagination_data = {
        "items": message_list,
        "total": total,
        "page": page,
        "size": size,
        "pages": (total + size - 1) // size
    }
    
    return success_response(data=pagination_data, message="获取成功")


@router.post("/{user_id}", response_model=schemas.ResponseModel)
async def send_message(
    user_id: int,
    message_data: schemas.MessageCreate,
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(database.get_db)
):
    """
    发送消息给指定用户
    """
    if current_user.id == user_id:
        raise HTTPException(status_code=400, detail="不能给自己发送消息")
    
    target_user = crud.get_user(db, user_id)
    if not target_user:
        raise HTTPException(status_code=404, detail="用户不存在")
    
    # 获取或创建会话
    conversation = crud.get_or_create_conversation(db, current_user.id, user_id)
    
    # 发送消息
    message = crud.send_message(db, conversation.id, current_user.id, message_data.content)
    
    message_data = {
        "message_id": message.id,
        "content": message.content,
        "sender": {
            "user_id": current_user.id,
            "username": current_user.username,
            "avatar_url": current_user.avatar_url
        },
        "conversation_id": conversation.id,
        "created_at": message.created_at.isoformat()
    }
    
    return success_response(data=message_data, message="消息发送成功")

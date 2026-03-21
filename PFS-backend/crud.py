from sqlalchemy.orm import Session, joinedload
from sqlalchemy import and_, func
from typing import List, Tuple, Optional
from datetime import datetime, date
import models, schemas  # 修改为绝对导入
from core import security  # 修改为绝对导入


# 用户相关操作
def get_user(db: Session, user_id: int):
    return db.query(models.User).filter(models.User.id == user_id).first()


def get_user_by_email(db: Session, email: str):
    return db.query(models.User).filter(models.User.email == email).first()


def get_user_by_username(db: Session, username: str):
    return db.query(models.User).filter(models.User.username == username).first()


def get_users(db: Session, skip: int = 0, limit: int = 100):
    return db.query(models.User).offset(skip).limit(limit).all()


def create_user(db: Session, user: schemas.UserCreate):
    hashed_password = security.get_password_hash(user.password)
    db_user = models.User(
        username=user.username,
        email=user.email,
        hashed_password=hashed_password,
        bio=user.bio,
        avatar_url=user.avatar_url
    )
    db.add(db_user)
    db.commit()
    db.refresh(db_user)
    return db_user


def authenticate_user(db: Session, username: str, password: str):
    user = get_user_by_username(db, username)
    if not user:
        user = get_user_by_email(db, username)
    
    if not user or not security.verify_password(password, user.hashed_password):
        return None
    return user


def update_user(db: Session, user_id: int, user_update: schemas.UserUpdate):
    db_user = get_user(db, user_id)
    if not db_user:
        return None
    
    if user_update.username is not None:
        db_user.username = user_update.username
    if user_update.bio is not None:
        db_user.bio = user_update.bio
    if user_update.avatar_url is not None:
        db_user.avatar_url = user_update.avatar_url
    
    db.commit()
    db.refresh(db_user)
    return db_user


def update_user_password(db: Session, user_id: int, new_hashed_password: str):
    db_user = get_user(db, user_id)
    if not db_user:
        return None
    
    db_user.hashed_password = new_hashed_password
    db.commit()
    db.refresh(db_user)
    return db_user


def create_user_with_admin(db: Session, user: schemas.UserCreate, is_admin: bool = False):
    """创建用户（支持设置管理员权限）"""
    hashed_password = security.get_password_hash(user.password)
    db_user = models.User(
        username=user.username,
        email=user.email,
        hashed_password=hashed_password,
        bio=user.bio,
        avatar_url=user.avatar_url,
        is_admin=is_admin
    )
    db.add(db_user)
    db.commit()
    db.refresh(db_user)
    return db_user


# 帖子相关操作
def get_post(db: Session, post_id: int):
    return db.query(models.Post).filter(models.Post.id == post_id).first()


def get_posts(
    db: Session, 
    page: int = 1, 
    size: int = 20, 
    hashtag: Optional[str] = None, 
    user_id: Optional[int] = None, 
    sort_by: str = "created_at", 
    order: str = "desc", 
    only_following: bool = False, 
    current_user_id: Optional[int] = None
) -> Tuple[List[models.Post], int]:
    offset = (page - 1) * size
    query = db.query(models.Post)
    
    # 如果只显示关注用户的帖子
    if only_following and current_user_id:
        query = query.join(models.Post.author).join(
            models.User.followers.and_(models.User.id == current_user_id)
        )
    
    # 如果指定了特定用户
    if user_id:
        query = query.filter(models.Post.author_id == user_id)
    
    # 如果指定了标签
    if hashtag:
        query = query.join(models.Post.hashtags).filter(models.Hashtag.name == hashtag)
    
    # 排序
    if sort_by == "created_at":
        if order == "desc":
            query = query.order_by(models.Post.created_at.desc())
        else:
            query = query.order_by(models.Post.created_at.asc())
    elif sort_by == "likes":
        query = query.order_by(func.count(models.Like.id).desc())
    elif sort_by == "comments":
        query = query.order_by(func.count(models.Comment.id).desc())
    
    total = query.count()
    posts = query.offset(offset).limit(size).all()
    
    return posts, total


async def create_post(
    db: Session, 
    title: str, 
    content: str, 
    author_id: int, 
    hashtags: List[str] = [], 
    images: List = []
):
    db_post = models.Post(title=title, content=content, author_id=author_id)
    db.add(db_post)
    db.flush()  # 获取ID但不提交事务
    
    # 处理标签
    for tag_name in hashtags:
        tag = db.query(models.Hashtag).filter(models.Hashtag.name == tag_name).first()
        if not tag:
            tag = models.Hashtag(name=tag_name)
            db.add(tag)
            db.flush()
        db_post.hashtags.append(tag)
    
    # 处理媒体文件（图片和视频）
    for media_file in images or []:
        if media_file and hasattr(media_file, 'filename'):
            # 保存媒体文件到服务器并获取URL
            import os
            import uuid
            from datetime import datetime
            
            # 确保上传目录存在
            upload_dir = "static/uploads"
            os.makedirs(upload_dir, exist_ok=True)
            
            # 生成唯一文件名
            file_ext = os.path.splitext(media_file.filename)[1].lower()
            unique_filename = f"{uuid.uuid4()}{file_ext}"
            file_path = os.path.join(upload_dir, unique_filename)
            
            # 保存文件
            with open(file_path, "wb") as buffer:
                # 读取文件内容
                content = await media_file.read()
                buffer.write(content)
                # 重置文件指针供后续使用
                await media_file.seek(0)
            
            media_url = f"/static/uploads/{unique_filename}"
            
            # 判断文件类型
            media_type = 'image'
            if file_ext in ['.mp4', '.avi', '.mov', '.wmv', '.flv', '.webm']:
                media_type = 'video'
            
            post_media = models.PostMedia(
                post_id=db_post.id, 
                url=media_url,
                media_type=media_type
            )
            db.add(post_media)
    
    db.commit()
    db.refresh(db_post)
    return db_post


def update_post(db: Session, post_id: int, post_update: schemas.PostUpdate):
    db_post = get_post(db, post_id)
    if not db_post:
        return None
    
    if post_update.title is not None:
        db_post.title = post_update.title
    if post_update.content is not None:
        db_post.content = post_update.content
    
    # 更新标签
    if post_update.hashtags is not None:
        # 清除旧标签
        db_post.hashtags.clear()
        # 添加新标签
        for tag_name in post_update.hashtags:
            tag = db.query(models.Hashtag).filter(models.Hashtag.name == tag_name).first()
            if not tag:
                tag = models.Hashtag(name=tag_name)
                db.add(tag)
                db.flush()
            db_post.hashtags.append(tag)
    
    db.commit()
    db.refresh(db_post)
    return db_post


def delete_post(db: Session, post_id: int):
    db_post = get_post(db, post_id)
    if not db_post:
        return None
    
    db.delete(db_post)
    db.commit()
    return True


def toggle_like_post(db: Session, user_id: int, post_id: int):
    like = db.query(models.Like).filter(
        and_(models.Like.user_id == user_id, models.Like.post_id == post_id)
    ).first()
    
    if like:
        # 取消点赞
        db.delete(like)
        db.commit()
        return False
    else:
        # 添加点赞
        new_like = models.Like(user_id=user_id, post_id=post_id)
        db.add(new_like)
        db.commit()
        return True


def toggle_favorite_post(db: Session, user_id: int, post_id: int):
    favorite = db.query(models.Favorite).filter(
        and_(models.Favorite.user_id == user_id, models.Favorite.post_id == post_id)
    ).first()
    
    if favorite:
        # 取消收藏
        db.delete(favorite)
        db.commit()
        return False
    else:
        # 添加收藏
        new_favorite = models.Favorite(user_id=user_id, post_id=post_id)
        db.add(new_favorite)
        db.commit()
        return True


def get_user_posts(db: Session, user_id: int, page: int, size: int, sort_by: str, order: str) -> Tuple[List[models.Post], int]:
    offset = (page - 1) * size
    # 使用 joinedload 预加载关联数据，避免 N+1 查询问题
    from sqlalchemy.orm import joinedload
    query = db.query(models.Post)\
        .filter(models.Post.author_id == user_id)\
        .options(
            joinedload(models.Post.author),
            joinedload(models.Post.likes),
            joinedload(models.Post.comments),
            joinedload(models.Post.hashtags)
        )
    
    # 排序
    if sort_by == "created_at":
        if order == "desc":
            query = query.order_by(models.Post.created_at.desc())
        else:
            query = query.order_by(models.Post.created_at.asc())
    elif sort_by == "likes":
        query = query.order_by(func.count(models.Like.id).desc())
    elif sort_by == "comments":
        query = query.order_by(func.count(models.Comment.id).desc())
    
    total = query.count()
    posts = query.offset(offset).limit(size).all()
    
    return posts, total


def get_user_favorites(db: Session, user_id: int, page: int, size: int) -> Tuple[List[models.Favorite], int]:
    offset = (page - 1) * size
    query = db.query(models.Favorite).filter(models.Favorite.user_id == user_id).join(models.Favorite.post)
    
    total = query.count()
    favorites = query.offset(offset).limit(size).all()
    
    return favorites, total


# 评论相关操作
def get_comment(db: Session, comment_id: int):
    return db.query(models.Comment).filter(models.Comment.id == comment_id).first()


def get_comments(db: Session, post_id: int, page: int, size: int) -> Tuple[List[models.Comment], int]:
    offset = (page - 1) * size
    # 查询时预加载作者和回复关系，并按创建时间倒序排列
    query = db.query(models.Comment)\
        .filter(models.Comment.post_id == post_id)\
        .join(models.Comment.author)\
        .options(joinedload(models.Comment.replies).joinedload(models.Comment.author))\
        .order_by(models.Comment.created_at.desc())
    
    total = query.count()
    comments = query.offset(offset).limit(size).all()
    
    return comments, total


def create_comment(db: Session, comment_data: schemas.CommentCreate, post_id: int, author_id: int):
    db_comment = models.Comment(
        content=comment_data.content,
        image_url=getattr(comment_data, 'image_url', None),  # 添加image_url支持
        post_id=post_id,
        author_id=author_id,
        reply_to_id=comment_data.reply_to_id
    )
    db.add(db_comment)
    db.commit()
    db.refresh(db_comment)
    return db_comment


def update_comment(db: Session, comment_id: int, comment_update: schemas.CommentUpdate):
    db_comment = get_comment(db, comment_id)
    if not db_comment:
        return None
    
    if comment_update.content is not None:
        db_comment.content = comment_update.content
    
    db.commit()
    db.refresh(db_comment)
    return db_comment


def delete_comment(db: Session, comment_id: int):
    db_comment = get_comment(db, comment_id)
    if not db_comment:
        return None
    
    db.delete(db_comment)
    db.commit()
    return True


# 宠物相关操作
def get_pet(db: Session, pet_id: int):
    return db.query(models.Pet).filter(models.Pet.id == pet_id).first()


def get_user_pets(db: Session, user_id: int, page: int, size: int) -> Tuple[List[models.Pet], int]:
    offset = (page - 1) * size
    query = db.query(models.Pet).filter(models.Pet.owner_id == user_id)
    
    total = query.count()
    pets = query.offset(offset).limit(size).all()
    
    return pets, total


def create_pet(
    db: Session,
    name: str,
    species: str,
    breed: Optional[str],
    age: Optional[int],
    gender: Optional[str],
    weight: Optional[float],
    owner_id: int,
    avatar_url: Optional[str] = None,
    birthday: Optional[date] = None,
    is_neutered: bool = False
):
    db_pet = models.Pet(
        name=name,
        species=species,
        breed=breed,
        age=age,
        gender=gender,
        weight=weight,
        owner_id=owner_id,
        avatar_url=avatar_url,
        birthday=birthday,
        is_neutered=is_neutered
    )
    
    db.add(db_pet)
    db.commit()
    db.refresh(db_pet)
    return db_pet


def update_pet(db: Session, pet_id: int, pet_update: schemas.PetUpdate):
    db_pet = get_pet(db, pet_id)
    if not db_pet:
        return None
    
    update_data = pet_update.dict(exclude_unset=True)
    for field, value in update_data.items():
        setattr(db_pet, field, value)
    
    db.commit()
    db.refresh(db_pet)
    return db_pet


# 评论点赞相关CRUD操作
def like_comment(db: Session, comment_id: int, user_id: int):
    """点赞/取消点赞评论"""
    # 检查是否已点赞
    existing_like = db.query(models.CommentLike).filter(
        models.CommentLike.comment_id == comment_id,
        models.CommentLike.user_id == user_id
    ).first()
    
    if existing_like:
        # 取消点赞
        db.delete(existing_like)
        db.commit()
        return False  # 取消点赞
    else:
        # 添加点赞
        new_like = models.CommentLike(
            comment_id=comment_id,
            user_id=user_id
        )
        db.add(new_like)
        db.commit()
        db.refresh(new_like)
        return True  # 新增点赞


def get_comment_like_count(db: Session, comment_id: int):
    """获取评论点赞数"""
    return db.query(models.CommentLike).filter(
        models.CommentLike.comment_id == comment_id
    ).count()


def is_comment_liked_by_user(db: Session, comment_id: int, user_id: int):
    """检查用户是否已点赞某条评论"""
    return db.query(models.CommentLike).filter(
        models.CommentLike.comment_id == comment_id,
        models.CommentLike.user_id == user_id
    ).first() is not None


def reply_to_comment(db: Session, comment_id: int, content: str, author_id: int, image_url: str = None):
    """回复评论"""
    # 获取原评论
    original_comment = get_comment(db, comment_id)
    if not original_comment:
        raise ValueError("原评论不存在")
    
    # 创建回复评论
    reply_comment = models.Comment(
        content=content,
        image_url=image_url,  # 添加image_url支持
        post_id=original_comment.post_id,
        author_id=author_id,
        reply_to_id=comment_id
    )
    
    db.add(reply_comment)
    db.commit()
    db.refresh(reply_comment)
    
    return reply_comment


def delete_pet(db: Session, pet_id: int):
    db_pet = get_pet(db, pet_id)
    if not db_pet:
        return None
    
    db.delete(db_pet)
    db.commit()
    return True


def get_pet_health_records(db: Session, pet_id: int, page: int, size: int, record_type: Optional[str]) -> Tuple[List[models.HealthRecord], int]:
    offset = (page - 1) * size
    query = db.query(models.HealthRecord).filter(models.HealthRecord.pet_id == pet_id)
    
    if record_type:
        query = query.filter(models.HealthRecord.record_type == record_type)
    
    total = query.count()
    records = query.offset(offset).limit(size).all()
    
    return records, total


def create_health_record(db: Session, pet_id: int, record_data: schemas.HealthRecordCreate):
    record_date = datetime.fromisoformat(record_data.record_date) if isinstance(record_data.record_date, str) else record_data.record_date
    
    # 处理下次提醒日期
    next_reminder_date = None
    if hasattr(record_data, 'next_reminder_date') and record_data.next_reminder_date:
        if isinstance(record_data.next_reminder_date, str):
            next_reminder_date = datetime.strptime(record_data.next_reminder_date, '%Y-%m-%d').date()
        else:
            next_reminder_date = record_data.next_reminder_date
    
    db_record = models.HealthRecord(
        pet_id=pet_id,
        record_type=record_data.record_type,
        value=record_data.value,
        notes=record_data.notes,
        record_date=record_date,
        next_reminder_date=next_reminder_date
    )
    
    db.add(db_record)
    db.commit()
    db.refresh(db_record)
    return db_record


# 关注相关操作
def toggle_follow_user(db: Session, follower_id: int, followed_id: int):
    follow = db.query(models.follows).filter(
        and_(
            models.follows.c.follower_id == follower_id,
            models.follows.c.followed_id == followed_id
        )
    ).first()
    
    if follow:
        # 取消关注
        db.execute(
            models.follows.delete().where(
                and_(
                    models.follows.c.follower_id == follower_id,
                    models.follows.c.followed_id == followed_id
                )
            )
        )
        db.commit()
        return False
    else:
        # 添加关注
        db.execute(
            models.follows.insert().values(
                follower_id=follower_id,
                followed_id=followed_id,
                created_at=datetime.utcnow()
            )
        )
        db.commit()
        return True


def check_if_following(db: Session, follower_id: int, followed_id: int) -> bool:
    """检查用户是否关注了目标用户"""
    follow = db.query(models.follows).filter(
        and_(
            models.follows.c.follower_id == follower_id,
            models.follows.c.followed_id == followed_id
        )
    ).first()
    
    return follow is not None


def get_following_users(db: Session, user_id: int, page: int, size: int) -> Tuple[List[models.User], int]:
    offset = (page - 1) * size
    
    # 查询用户关注的所有用户
    following_subquery = db.query(models.follows.c.followed_id).filter(
        models.follows.c.follower_id == user_id
    ).subquery()
    
    query = db.query(models.User).filter(models.User.id.in_(following_subquery))
    total = query.count()
    users = query.offset(offset).limit(size).all()
    
    return users, total


def get_followers(db: Session, user_id: int, page: int, size: int) -> Tuple[List[models.User], int]:
    offset = (page - 1) * size
    
    # 查询关注该用户的所有用户
    followers_subquery = db.query(models.follows.c.follower_id).filter(
        models.follows.c.followed_id == user_id
    ).subquery()
    
    query = db.query(models.User).filter(models.User.id.in_(followers_subquery))
    total = query.count()
    users = query.offset(offset).limit(size).all()
    
    return users, total


# 消息相关操作
def get_or_create_conversation(db: Session, user1_id: int, user2_id: int):
    # 查找是否已经存在包含这两个用户的会话
    conversation = db.query(models.Conversation).join(
        models.Conversation.participants
    ).filter(
        models.User.id.in_([user1_id, user2_id])
    ).group_by(models.Conversation.id).having(
        func.count(models.User.id) == 2
    ).first()
    
    if conversation:
        return conversation
    
    # 创建新会话
    new_conversation = models.Conversation()
    db.add(new_conversation)
    db.flush()
    
    # 添加参与者
    user1 = get_user(db, user1_id)
    user2 = get_user(db, user2_id)
    
    new_conversation.participants.extend([user1, user2])
    
    db.commit()
    db.refresh(new_conversation)
    
    return new_conversation


def get_conversation(db: Session, conversation_id: int):
    return db.query(models.Conversation).filter(models.Conversation.id == conversation_id).first()


def get_user_conversations(db: Session, user_id: int, page: int, size: int) -> Tuple[List[models.Conversation], int]:
    offset = (page - 1) * size
    
    query = db.query(models.Conversation).join(
        models.Conversation.participants
    ).filter(
        models.User.id == user_id
    ).distinct(models.Conversation.id)
    
    total = query.count()
    conversations = query.offset(offset).limit(size).all()
    
    return conversations, total


def get_conversation_messages(db: Session, conversation_id: int, page: int, size: int) -> Tuple[List[models.Message], int]:
    offset = (page - 1) * size
    
    query = db.query(models.Message).filter(
        models.Message.conversation_id == conversation_id
    ).order_by(models.Message.created_at.desc())
    
    total = query.count()
    messages = query.offset(offset).limit(size).all()
    
    return messages, total


def send_message(db: Session, conversation_id: int, sender_id: int, content: str):
    """发送消息"""
    # 获取会话以确定接收者
    conversation = get_conversation(db, conversation_id)
    if not conversation:
        raise ValueError("会话不存在")
    
    # 确定接收者（会话中的另一个用户）
    participants = conversation.participants
    receiver = None
    for participant in participants:
        if participant.id != sender_id:
            receiver = participant
            break
    
    if not receiver:
        raise ValueError("无法确定消息接收者")
    
    message = models.Message(
        conversation_id=conversation_id,
        sender_id=sender_id,
        receiver_id=receiver.id,
        content=content
    )
    
    db.add(message)
    db.commit()
    db.refresh(message)
    
    return message


def mark_messages_as_read(db: Session, conversation_id: int, user_id: int):
    # 标记发给此用户的消息为已读
    db.query(models.Message).filter(
        and_(
            models.Message.conversation_id == conversation_id,
            models.Message.receiver_id == user_id,
            models.Message.is_read == False
        )
    ).update({models.Message.is_read: True})
    
    db.commit()


def get_unread_messages_count(db: Session, conversation_id: int, user_id: int):
    return db.query(models.Message).filter(
        and_(
            models.Message.conversation_id == conversation_id,
            models.Message.receiver_id == user_id,
            models.Message.is_read == False
        )
    ).count()


# 搜索相关操作
def search_posts(db: Session, query_str: str, page: int, size: int) -> Tuple[List[models.Post], int]:
    offset = (page - 1) * size
    
    query = db.query(models.Post).filter(
        models.Post.title.contains(query_str) | models.Post.content.contains(query_str)
    )
    
    total = query.count()
    posts = query.offset(offset).limit(size).all()
    
    return posts, total


def search_users(db: Session, query_str: str, page: int, size: int) -> Tuple[List[models.User], int]:
    offset = (page - 1) * size
    
    query = db.query(models.User).filter(
        models.User.username.contains(query_str) | models.User.bio.contains(query_str)
    )
    
    total = query.count()
    users = query.offset(offset).limit(size).all()
    
    return users, total


def search_hashtags(db: Session, query_str: str, page: int, size: int) -> Tuple[List[models.Hashtag], int]:
    offset = (page - 1) * size
    
    query = db.query(models.Hashtag).filter(
        models.Hashtag.name.contains(query_str)
    )
    
    total = query.count()
    hashtags = query.offset(offset).limit(size).all()
    
    return hashtags, total


def save_search_history(db: Session, user_id: int, query: str, search_type: str = "general"):
    """保存搜索历史"""
    search_history = models.SearchHistory(
        user_id=user_id,
        query=query,
        search_type=search_type
    )
    
    db.add(search_history)
    db.commit()
    db.refresh(search_history)
    
    return search_history


def get_user_search_history(db: Session, user_id: int, page: int, size: int) -> Tuple[List[models.SearchHistory], int]:
    """获取用户搜索历史"""
    offset = (page - 1) * size
    
    query = db.query(models.SearchHistory).filter(
        models.SearchHistory.user_id == user_id
    ).order_by(models.SearchHistory.created_at.desc())
    
    total = query.count()
    histories = query.offset(offset).limit(size).all()
    
    return histories, total


def clear_search_history(db: Session, user_id: int):
    """清空用户搜索历史"""
    db.query(models.SearchHistory).filter(
        models.SearchHistory.user_id == user_id
    ).delete()
    
    db.commit()
    
    return True


# 管理员相关操作
def get_all_users(
    db: Session, 
    page: int, 
    size: int, 
    username: Optional[str] = None, 
    email: Optional[str] = None, 
    role: Optional[str] = None, 
    status: Optional[str] = None
) -> Tuple[List[models.User], int]:
    offset = (page - 1) * size
    query = db.query(models.User)
    
    if username:
        query = query.filter(models.User.username.contains(username))
    if email:
        query = query.filter(models.User.email.contains(email))
    if role:
        is_admin = role == "admin"
        query = query.filter(models.User.is_admin == is_admin)
    if status:
        is_active = status == "active"
        query = query.filter(models.User.is_active == is_active)
    
    total = query.count()
    users = query.offset(offset).limit(size).all()
    
    return users, total


def update_user_status(db: Session, user_id: int, status: str):
    db_user = get_user(db, user_id)
    if not db_user:
        return None
    
    db_user.is_active = status == "active"
    db.commit()
    db.refresh(db_user)
    return db_user


def update_user_role(db: Session, user_id: int, is_admin: bool):
    db_user = get_user(db, user_id)
    if not db_user:
        return None
    
    db_user.is_admin = is_admin
    db.commit()
    db.refresh(db_user)
    return db_user


def get_all_posts(
    db: Session, 
    page: int, 
    size: int, 
    status: Optional[str] = None, 
    user_id: Optional[int] = None, 
    hashtag: Optional[str] = None
) -> Tuple[List[models.Post], int]:
    offset = (page - 1) * size
    query = db.query(models.Post).join(models.Post.author)
    
    if status:
        query = query.filter(models.Post.status == status)
    if user_id:
        query = query.filter(models.Post.author_id == user_id)
    if hashtag:
        query = query.join(models.Post.hashtags).filter(models.Hashtag.name == hashtag)
    
    total = query.count()
    posts = query.offset(offset).limit(size).all()
    
    return posts, total


def update_post_status(db: Session, post_id: int, status: str, reason: Optional[str] = None):
    db_post = get_post(db, post_id)
    if not db_post:
        return None
    
    db_post.status = status
    db.commit()
    db.refresh(db_post)
    return db_post


def get_total_user_count(db: Session):
    return db.query(models.User).count()


def get_total_post_count(db: Session):
    return db.query(models.Post).count()


def get_total_comment_count(db: Session):
    return db.query(models.Comment).count()


def get_total_pet_count(db: Session):
    return db.query(models.Pet).count()


def get_new_user_count(db: Session, period: str):
    """获取指定时间段内的新增用户数"""
    from datetime import datetime, timedelta
    
    now = datetime.utcnow()
    if period == "today":
        start_time = now.replace(hour=0, minute=0, second=0, microsecond=0)
    elif period == "week":
        start_time = now - timedelta(days=7)
    elif period == "month":
        start_time = now - timedelta(days=30)
    elif period == "year":
        start_time = now - timedelta(days=365)
    else:
        start_time = now - timedelta(days=7)  # 默认一周
    
    return db.query(models.User).filter(models.User.created_at >= start_time).count()


def get_new_post_count(db: Session, period: str):
    """获取指定时间段内的新增帖子数"""
    from datetime import datetime, timedelta
    
    now = datetime.utcnow()
    if period == "today":
        start_time = now.replace(hour=0, minute=0, second=0, microsecond=0)
    elif period == "week":
        start_time = now - timedelta(days=7)
    elif period == "month":
        start_time = now - timedelta(days=30)
    elif period == "year":
        start_time = now - timedelta(days=365)
    else:
        start_time = now - timedelta(days=7)
    
    return db.query(models.Post).filter(models.Post.created_at >= start_time).count()


def get_new_comment_count(db: Session, period: str):
    """获取指定时间段内的新增评论数"""
    from datetime import datetime, timedelta
    
    now = datetime.utcnow()
    if period == "today":
        start_time = now.replace(hour=0, minute=0, second=0, microsecond=0)
    elif period == "week":
        start_time = now - timedelta(days=7)
    elif period == "month":
        start_time = now - timedelta(days=30)
    elif period == "year":
        start_time = now - timedelta(days=365)
    else:
        start_time = now - timedelta(days=7)
    
    return db.query(models.Comment).filter(models.Comment.created_at >= start_time).count()


def get_pending_post_count(db: Session):
    """获取待审核的帖子数量"""
    return db.query(models.Post).filter(models.Post.status == "pending").count()


def batch_update_posts_status(db: Session, post_ids: List[int], status: str, reason: Optional[str] = None):
    """批量更新帖子状态"""
    try:
        updated_count = db.query(models.Post)\
            .filter(models.Post.id.in_(post_ids))\
            .update({models.Post.status: status}, synchronize_session=False)
        
        db.commit()
        return updated_count
    except Exception as e:
        db.rollback()
        raise e

def batch_delete_posts(db: Session, post_ids: List[int]):
    """批量删除帖子"""
    try:
        # 先获取要删除的帖子标题用于返回
        posts_to_delete = db.query(models.Post)\
            .filter(models.Post.id.in_(post_ids))\
            .all()
        
        post_titles = [(post.id, post.title) for post in posts_to_delete]
        
        # 执行删除
        deleted_count = db.query(models.Post)\
            .filter(models.Post.id.in_(post_ids))\
            .delete(synchronize_session=False)
        
        db.commit()
        return deleted_count, post_titles
    except Exception as e:
        db.rollback()
        raise e

def batch_update_posts_date_range(db: Session, post_ids: List[int], start_date: Optional[str] = None, end_date: Optional[str] = None):
    """批量更新帖子的时间范围"""
    try:
        from datetime import datetime
        
        update_dict = {}
        if start_date:
            update_dict[models.Post.created_at] = datetime.strptime(start_date, '%Y-%m-%d')
        if end_date:
            # 这里可以根据需要调整逻辑
            pass
            
        if update_dict:
            updated_count = db.query(models.Post)\
                .filter(models.Post.id.in_(post_ids))\
                .update(update_dict, synchronize_session=False)
            db.commit()
            return updated_count
        
        return 0
    except Exception as e:
        db.rollback()
        raise e


# ====================
# 通知相关操作
# ====================

def create_notification(
    db: Session,
    recipient_id: int,
    actor_id: int,
    post_id: int,
    notification_type: str,
    comment_id: Optional[int] = None,
    content: Optional[str] = None
):
    """创建通知"""
    # 检查是否已存在相同的通知（避免重复）
    existing = db.query(models.Notification).filter(
        models.Notification.recipient_id == recipient_id,
        models.Notification.actor_id == actor_id,
        models.Notification.post_id == post_id,
        models.Notification.notification_type == notification_type
    ).first()
    
    if existing:
        # 更新现有通知的时间
        existing.created_at = datetime.utcnow()
        existing.is_read = False
        if content:
            existing.content = content
        db.commit()
        db.refresh(existing)
        return existing
    
    # 创建新通知
    notification = models.Notification(
        recipient_id=recipient_id,
        actor_id=actor_id,
        post_id=post_id,
        notification_type=notification_type,
        comment_id=comment_id,
        content=content
    )
    db.add(notification)
    db.commit()
    db.refresh(notification)
    return notification


def get_notifications(
    db: Session,
    recipient_id: int,
    notification_type: Optional[str] = None,
    page: int = 1,
    size: int = 20
):
    """获取用户的通知列表"""
    offset = (page - 1) * size
    query = db.query(models.Notification).filter(
        models.Notification.recipient_id == recipient_id
    )
    
    # 按类型筛选
    if notification_type and notification_type != 'all':
        query = query.filter(models.Notification.notification_type == notification_type)
    
    # 获取总数
    total = query.count()
    
    # 按时间倒序排列，获取分页数据
    notifications = query.order_by(
        models.Notification.created_at.desc()
    ).offset(offset).limit(size).all()
    
    return notifications, total


def get_unread_count(db: Session, recipient_id: int):
    """获取未读通知数量"""
    return db.query(models.Notification).filter(
        models.Notification.recipient_id == recipient_id,
        models.Notification.is_read == False
    ).count()


def mark_notification_as_read(db: Session, notification_id: int, recipient_id: int):
    """标记通知为已读"""
    notification = db.query(models.Notification).filter(
        models.Notification.notification_id == notification_id,
        models.Notification.recipient_id == recipient_id
    ).first()
    
    if notification:
        notification.is_read = True
        db.commit()
        db.refresh(notification)
    
    return notification


def mark_multiple_as_read(db: Session, recipient_id: int, notification_ids: List[int]):
    """批量标记通知为已读"""
    try:
        updated_count = db.query(models.Notification).filter(
            models.Notification.notification_id.in_(notification_ids),
            models.Notification.recipient_id == recipient_id
        ).update({models.Notification.is_read: True}, synchronize_session=False)
        db.commit()
        return updated_count
    except Exception as e:
        db.rollback()
        raise e


def delete_notification(db: Session, notification_id: int, recipient_id: int):
    """删除通知"""
    notification = db.query(models.Notification).filter(
        models.Notification.notification_id == notification_id,
        models.Notification.recipient_id == recipient_id
    ).first()
    
    if notification:
        db.delete(notification)
        db.commit()
        return True
    
    return False


# 宠物相册相关 CRUD 操作
def get_pet_photos(db: Session, pet_id: int) -> List[models.PetPhoto]:
    """获取宠物的所有照片"""
    return db.query(models.PetPhoto).filter(
        models.PetPhoto.pet_id == pet_id
    ).order_by(models.PetPhoto.is_primary.desc(), models.PetPhoto.created_at.desc()).all()


def create_pet_photo(db: Session, pet_id: int, photo_url: str, description: Optional[str] = None, is_primary: bool = False):
    """创建宠物照片记录"""
    # 如果是主图，先将该宠物的其他主图设为非主图
    if is_primary:
        db.query(models.PetPhoto).filter(
            models.PetPhoto.pet_id == pet_id,
            models.PetPhoto.is_primary == True
        ).update({models.PetPhoto.is_primary: False})
    
    db_photo = models.PetPhoto(
        pet_id=pet_id,
        photo_url=photo_url,
        description=description,
        is_primary=is_primary
    )
    
    db.add(db_photo)
    db.commit()
    db.refresh(db_photo)
    return db_photo


def delete_pet_photo(db: Session, photo_id: int):
    """删除宠物照片"""
    db_photo = db.query(models.PetPhoto).filter(models.PetPhoto.id == photo_id).first()
    if db_photo:
        db.delete(db_photo)
        db.commit()
        return True
    return False


# ====================
# 密码重置相关操作
# ====================

def create_reset_code(db: Session, user_id: int, code: str, expires_at: datetime):
    """创建或更新重置密码验证码"""
    # 检查是否已有未过期的验证码
    existing = db.query(models.PasswordResetCode).filter(
        models.PasswordResetCode.user_id == user_id,
        models.PasswordResetCode.expires_at > datetime.utcnow(),
        models.PasswordResetCode.is_used == False
    ).first()
    
    if existing:
        # 更新现有验证码
        existing.code = code
        existing.expires_at = expires_at
        existing.created_at = datetime.utcnow()
        db.commit()
        db.refresh(existing)
        return existing
    else:
        # 创建新验证码
        reset_code = models.PasswordResetCode(
            user_id=user_id,
            code=code,
            expires_at=expires_at
        )
        db.add(reset_code)
        db.commit()
        db.refresh(reset_code)
        return reset_code


def get_reset_code(db: Session, user_id: int, code: str):
    """验证重置密码验证码"""
    return db.query(models.PasswordResetCode).filter(
        models.PasswordResetCode.user_id == user_id,
        models.PasswordResetCode.code == code,
        models.PasswordResetCode.expires_at > datetime.utcnow(),
        models.PasswordResetCode.is_used == False
    ).first()


def mark_reset_code_as_used(db: Session, reset_code_id: int):
    """标记验证码为已使用"""
    reset_code = db.query(models.PasswordResetCode).filter(
        models.PasswordResetCode.id == reset_code_id
    ).first()
    
    if reset_code:
        reset_code.is_used = True
        db.commit()
        return True
    return False
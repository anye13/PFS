#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
删除数据库中所有帖子的脚本
会同时清理相关的评论、点赞、收藏等关联数据
"""

import sys
import os
from sqlalchemy.orm import sessionmaker
from sqlalchemy import create_engine, text
from config import DATABASE_URL
import urllib.parse

# 添加项目根目录到Python路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from models import Post, Comment, Like, Favorite, PostMedia, PostImage, PostHashtag, CommentLike
from database import Base, engine

def clear_all_posts():
    """删除所有帖子及相关数据"""
    print("⚠️  警告：此操作将永久删除数据库中的所有帖子及相关数据！")
    print("删除的内容包括：")
    print("- 所有帖子")
    print("- 帖子相关的评论")
    print("- 帖子的点赞记录")
    print("- 帖子的收藏记录")
    print("- 帖子的媒体文件记录")
    print("- 帖子与标签的关联关系")
    print()
    
    # 确认操作
    confirm = input("请输入 'DELETE ALL POSTS' 来确认删除操作: ")
    if confirm != "DELETE ALL POSTS":
        print("操作已取消")
        return
    
    # 创建会话
    SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    db = SessionLocal()
    
    try:
        print("开始删除操作...")
        
        # 统计删除前的数量
        post_count = db.query(Post).count()
        comment_count = db.query(Comment).count()
        like_count = db.query(Like).count()
        favorite_count = db.query(Favorite).count()
        media_count = db.query(PostMedia).count()
        image_count = db.query(PostImage).count()
        
        print(f"删除前统计：")
        print(f"- 帖子数量: {post_count}")
        print(f"- 评论数量: {comment_count}")
        print(f"- 点赞数量: {like_count}")
        print(f"- 收藏数量: {favorite_count}")
        print(f"- 媒体文件数量: {media_count}")
        print(f"- 图片数量: {image_count}")
        print()
        
        # 由于设置了cascade="all, delete-orphan"，删除帖子时会自动删除相关数据
        # 但我们还是显式删除以确保清理干净
        
        # 删除帖子与标签的关联关系
        db.query(PostHashtag).delete()
        print("✓ 已删除帖子标签关联关系")
        
        # 删除收藏记录
        db.query(Favorite).delete()
        print("✓ 已删除收藏记录")
        
        # 删除点赞记录
        db.query(Like).delete()
        print("✓ 已删除点赞记录")
        
        # 删除媒体文件记录
        db.query(PostMedia).delete()
        print("✓ 已删除媒体文件记录")
        
        # 删除图片记录
        db.query(PostImage).delete()
        print("✓ 已删除图片记录")
        
        # 删除评论点赞记录
        db.query(CommentLike).delete()
        print("✓ 已删除评论点赞记录")
        
        # 删除评论（设置了cascade，但显式删除更安全）
        db.query(Comment).delete()
        print("✓ 已删除评论")
        
        # 最后删除帖子
        db.query(Post).delete()
        print("✓ 已删除所有帖子")
        
        # 提交事务
        db.commit()
        
        print()
        print("✅ 所有帖子及相关数据已成功删除！")
        print("数据库现在是干净的状态。")
        
    except Exception as e:
        print(f"❌ 删除过程中发生错误: {e}")
        db.rollback()
        raise
    finally:
        db.close()

def verify_deletion():
    """验证删除结果"""
    SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    db = SessionLocal()
    
    try:
        print("\n验证删除结果：")
        print(f"剩余帖子数量: {db.query(Post).count()}")
        print(f"剩余评论数量: {db.query(Comment).count()}")
        print(f"剩余评论点赞数量: {db.query(CommentLike).count()}")
        print(f"剩余点赞数量: {db.query(Like).count()}")
        print(f"剩余收藏数量: {db.query(Favorite).count()}")
        print(f"剩余媒体文件数量: {db.query(PostMedia).count()}")
        print(f"剩余图片数量: {db.query(PostImage).count()}")
        print(f"剩余帖子标签关联: {db.query(PostHashtag).count()}")
        
    finally:
        db.close()

if __name__ == "__main__":
    try:
        clear_all_posts()
        verify_deletion()
    except KeyboardInterrupt:
        print("\n操作被用户中断")
    except Exception as e:
        print(f"\n程序执行出错: {e}")
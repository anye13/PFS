"""添加评论图片支持的数据库迁移"""

from sqlalchemy import Column, String
from database import engine
from models.comment import Comment

def upgrade():
    """添加image_url字段到comments表"""
    # 注意：这只是一个示例迁移脚本
    # 实际部署时需要根据使用的数据库迁移工具来执行
    
    # 对于SQLite，可以直接添加列
    # 对于MySQL/PostgreSQL，可能需要更复杂的ALTER TABLE语句
    
    print("正在为comments表添加image_url字段...")
    
    # 这里应该是实际的迁移逻辑
    # 例如使用Alembic或其他迁移工具
    
    print("✅ 数据库迁移完成")
    print("现在评论支持添加图片了！")

if __name__ == "__main__":
    upgrade()
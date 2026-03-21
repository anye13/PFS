"""添加宠物相册和生日、绝育状态字段"""
from sqlalchemy import create_engine, Column, Integer, String, DateTime, Float, ForeignKey, Boolean, Date
from sqlalchemy.orm import declarative_base
from datetime import datetime

# 导入配置
import sys
sys.path.append('..')
from config import settings

Base = declarative_base()

# 定义新表
class PetPhoto(Base):
    """宠物相册照片"""
    __tablename__ = "pet_photos"

    id = Column(Integer, primary_key=True, index=True)
    pet_id = Column(Integer, ForeignKey("pets.id"), nullable=False)
    photo_url = Column(String(255), nullable=False)
    description = Column(String(200), nullable=True)
    is_primary = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)


# 更新 pets 表（需要手动添加字段）
# 这里只创建新表，pets 表的字段更新通过 SQL 直接执行

if __name__ == "__main__":
    # 创建数据库连接
    engine = create_engine(settings.database_url.replace("+pymysql", ""))
    
    print("开始创建 pet_photos 表...")
    Base.metadata.create_all(engine)
    print("✓ pet_photos 表创建成功！")
    
    print("\n接下来需要手动为 pets 表添加字段：")
    print("ALTER TABLE pets ADD COLUMN birthday DATE NULL;")
    print("ALTER TABLE pets ADD COLUMN is_neutered BOOLEAN DEFAULT FALSE;")
    print("\n为 health_records 表添加字段：")
    print("ALTER TABLE health_records ADD COLUMN next_reminder_date DATE NULL;")

from sqlalchemy import Column, Integer, String, DateTime, Float, ForeignKey
from sqlalchemy.orm import relationship
from datetime import datetime
from database import Base  # 修改为绝对导入


class Pet(Base):
    __tablename__ = "pets"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), nullable=False)
    species = Column(String(50), nullable=False)  # 种类，如猫、狗
    breed = Column(String(100), nullable=True)  # 品种
    age = Column(Integer, nullable=True)
    gender = Column(String(10), nullable=True)  # male, female
    weight = Column(Float, nullable=True)
    avatar_url = Column(String(255), nullable=True)
    owner_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # 关系定义
    owner = relationship("User", back_populates="pets")
    health_records = relationship("HealthRecord", back_populates="pet", cascade="all, delete-orphan")


class HealthRecord(Base):
    __tablename__ = "health_records"

    id = Column(Integer, primary_key=True, index=True)
    pet_id = Column(Integer, ForeignKey("pets.id"), nullable=False)
    record_type = Column(String(20), nullable=False)  # vaccine, weight, checkup, medication
    value = Column(String(200), nullable=False)  # 具体数值或描述
    notes = Column(String(500), nullable=True)  # 备注
    record_date = Column(DateTime, nullable=False)  # 记录日期
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # 关系定义
    pet = relationship("Pet", back_populates="health_records")
from sqlalchemy import Column, Integer, String, DateTime, Boolean, ForeignKey
from sqlalchemy.orm import relationship
from datetime import datetime, timedelta
from database import Base


class PasswordResetCode(Base):
    """密码重置验证码模型"""
    __tablename__ = "password_reset_codes"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey('users.id'), nullable=False, unique=True)
    code = Column(String(6), nullable=False)  # 6 位验证码
    expires_at = Column(DateTime, nullable=False)  # 过期时间
    is_used = Column(Boolean, default=False)  # 是否已使用
    created_at = Column(DateTime, default=datetime.utcnow)

    # 关联用户
    user = relationship("User", backref="reset_codes")

    @classmethod
    def generate_code(cls) -> str:
        """生成 6 位数字验证码"""
        import random
        return ''.join([str(random.randint(0, 9)) for _ in range(6)])

    @classmethod
    def get_default_expires_at(cls) -> datetime:
        """获取默认过期时间（10 分钟后）"""
        return datetime.utcnow() + timedelta(minutes=10)

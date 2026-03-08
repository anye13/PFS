import os
from dotenv import load_dotenv
from typing import List

load_dotenv()

# 数据库配置 - 更改为MySQL
DATABASE_URL = os.getenv("DATABASE_URL", "mysql+aiomysql://root:@localhost/pet_forum_db")

# JWT配置
SECRET_KEY = os.getenv("SECRET_KEY", "your-secret-key-change-this-in-production")
ALGORITHM = os.getenv("ALGORITHM", "HS256")
ACCESS_TOKEN_EXPIRE_MINUTES = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "30"))
REFRESH_TOKEN_EXPIRE_DAYS = int(os.getenv("REFRESH_TOKEN_EXPIRE_DAYS", "7"))

# 上传配置
UPLOAD_FOLDER = os.getenv("UPLOAD_FOLDER", "static/uploads")
MAX_CONTENT_LENGTH = int(os.getenv("MAX_CONTENT_LENGTH", "16777216"))  # 16MB
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif', 'webp', 'bmp'}

# AI配置
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
ZHIPUAI_API_KEY = os.getenv("ZHIPUAI_API_KEY", "")
ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY", "")
AI_SERVICE_ENABLED = bool(OPENAI_API_KEY or ZHIPUAI_API_KEY)  # 是否启用外部AI服务

# 应用配置
DEBUG = os.getenv("DEBUG", "False").lower() == "true"
PROJECT_NAME = os.getenv("PROJECT_NAME", "AI宠物社区交流平台")
VERSION = os.getenv("VERSION", "1.0.0")
API_V1_STR = "/api/v1"

# Redis配置（可选）
REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379/0")

# CORS配置
CORS_ORIGINS = os.getenv("CORS_ORIGINS", "*").split(",")

# 邮件配置（用于找回密码等功能）
MAIL_SERVER = os.getenv("MAIL_SERVER", "smtp.gmail.com")
MAIL_PORT = int(os.getenv("MAIL_PORT", "587"))
MAIL_USE_TLS = os.getenv("MAIL_USE_TLS", "True").lower() == "true"
MAIL_USERNAME = os.getenv("MAIL_USERNAME")
MAIL_PASSWORD = os.getenv("MAIL_PASSWORD")
MAIL_FROM = os.getenv("MAIL_FROM", "noreply@petforum.com")

# 系统配置
MAX_POST_LENGTH = int(os.getenv("MAX_POST_LENGTH", "10000"))  # 帖子最大长度
MAX_COMMENT_LENGTH = int(os.getenv("MAX_COMMENT_LENGTH", "1000"))  # 评论最大长度
MAX_HASHTAGS_PER_POST = int(os.getenv("MAX_HASHTAGS_PER_POST", "10"))  # 每篇帖子最多标签数
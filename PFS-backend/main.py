from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from config import PROJECT_NAME, VERSION, API_V1_STR, CORS_ORIGINS
import sys
import os

# 添加项目根目录到sys.path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from routes import auth, users, posts, comments, pets, ai, messages, uploads, admin, search, notifications
from database import engine
import models

# 创建所有表格
models.Base.metadata.create_all(bind=engine)

# 创建FastAPI应用实例
app = FastAPI(
    title=PROJECT_NAME,
    description="AI宠物社区交流平台API文档",
    version=VERSION,
    docs_url="/docs",
    redoc_url="/redoc"
)

# 静态文件服务
app.mount("/static", StaticFiles(directory="static"), name="static")

# CORS中间件配置
app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,  # 从配置文件获取允许的源
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 包含路由
app.include_router(auth.router, prefix=API_V1_STR)
app.include_router(users.router, prefix=API_V1_STR)
app.include_router(posts.router, prefix=API_V1_STR)
app.include_router(comments.router, prefix=API_V1_STR)
app.include_router(pets.router, prefix=API_V1_STR)
app.include_router(ai.router, prefix=API_V1_STR)
app.include_router(messages.router, prefix=API_V1_STR)
app.include_router(uploads.router, prefix=API_V1_STR)
app.include_router(admin.router, prefix=API_V1_STR)
app.include_router(search.router, prefix=API_V1_STR)
app.include_router(notifications.router, prefix=API_V1_STR)


@app.get("/")
async def root():
    return {"message": "欢迎使用AI宠物社区交流平台后端API"}


@app.get("/health")
async def health_check():
    return {"status": "healthy", "message": "AI宠物社区交流平台后端服务运行正常"}


# 如果直接运行此文件，则启动服务器
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
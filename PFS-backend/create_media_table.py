import os
from sqlalchemy import create_engine, text

# 数据库配置
DATABASE_URL = os.getenv("DATABASE_URL", "mysql+pymysql://root:zcy13145257!!@localhost/pet_forum_db")

try:
    # 创建数据库引擎
    engine = create_engine(DATABASE_URL, echo=True)
    print(f"🔌 连接到数据库: {DATABASE_URL}")
    
    # 创建post_media表的SQL
    create_table_sql = """
    CREATE TABLE IF NOT EXISTS post_media (
        id INT AUTO_INCREMENT PRIMARY KEY,
        post_id INT NOT NULL COMMENT '帖子ID',
        url VARCHAR(255) NOT NULL COMMENT '媒体文件URL',
        media_type VARCHAR(20) NOT NULL COMMENT '媒体类型: image 或 video',
        alt_text VARCHAR(200) COMMENT '媒体描述',
        created_at DATETIME DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
        FOREIGN KEY (post_id) REFERENCES posts(id) ON DELETE CASCADE,
        INDEX idx_post (post_id),
        INDEX idx_media_type (media_type)
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='帖子媒体文件表';
    """
    
    # 执行SQL
    with engine.connect() as connection:
        result = connection.execute(text(create_table_sql))
        connection.commit()
        print("✅ post_media表创建成功")
        
        # 验证表是否存在
        check_table_sql = """
        SELECT table_name 
        FROM information_schema.tables 
        WHERE table_schema = 'pet_forum_db' 
        AND table_name = 'post_media'
        """
        result = connection.execute(text(check_table_sql))
        if result.fetchone():
            print("✅ 表验证成功")
        else:
            print("❌ 表创建失败")
            
except Exception as e:
    print(f"❌ 执行失败: {e}")
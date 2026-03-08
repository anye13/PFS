"""
MySQL数据库配置示例文件
用于演示如何配置和连接pet_forum_db数据库
"""

import os
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker, declarative_base
from sqlalchemy.exc import SQLAlchemyError
import pymysql

# 数据库配置类
class DatabaseConfig:
    def __init__(self):
        # 从环境变量获取配置，提供默认值
        self.DATABASE_URL = os.getenv(
            "DATABASE_URL", 
            "mysql+pymysql://root:@localhost/pet_forum_db"
        )
        self.POOL_SIZE = int(os.getenv("DB_POOL_SIZE", "20"))
        self.MAX_OVERFLOW = int(os.getenv("DB_MAX_OVERFLOW", "30"))
        self.POOL_RECYCLE = int(os.getenv("DB_POOL_RECYCLE", "300"))
        self.ECHO = os.getenv("DB_ECHO", "False").lower() == "true"
    
    def get_engine(self):
        """创建数据库引擎"""
        try:
            engine = create_engine(
                self.DATABASE_URL,
                pool_size=self.POOL_SIZE,
                max_overflow=self.MAX_OVERFLOW,
                pool_recycle=self.POOL_RECYCLE,
                pool_pre_ping=True,  # 连接健康检查
                echo=self.ECHO,      # SQL日志输出
                connect_args={
                    "charset": "utf8mb4",
                    "autocommit": True
                }
            )
            return engine
        except Exception as e:
            print(f"❌ 创建数据库引擎失败: {e}")
            raise

# 数据库连接测试函数
def test_database_connection():
    """测试数据库连接"""
    config = DatabaseConfig()
    
    try:
        engine = config.get_engine()
        print("🔄 正在测试数据库连接...")
        
        with engine.connect() as connection:
            # 测试基本连接
            result = connection.execute(text("SELECT 1 as test"))
            print("✅ 数据库连接成功!")
            
            # 获取数据库信息
            db_info = connection.execute(text("SELECT DATABASE() as db_name"))
            db_name = db_info.fetchone()[0]
            print(f"🗄️  当前数据库: {db_name}")
            
            # 获取表数量
            table_count_result = connection.execute(text("""
                SELECT COUNT(*) as table_count 
                FROM information_schema.tables 
                WHERE table_schema = 'pet_forum_db'
            """))
            table_count = table_count_result.fetchone()[0]
            print(f"📊 表数量: {table_count}")
            
            # 列出所有表
            if table_count > 0:
                tables_result = connection.execute(text("""
                    SELECT table_name 
                    FROM information_schema.tables 
                    WHERE table_schema = 'pet_forum_db'
                    ORDER BY table_name
                """))
                print("\n📋 数据库表列表:")
                for row in tables_result:
                    print(f"  • {row[0]}")
            
            return True
            
    except SQLAlchemyError as e:
        print(f"❌ SQLAlchemy错误: {e}")
        return False
    except Exception as e:
        print(f"❌ 连接失败: {e}")
        return False

# 数据库初始化检查
def initialize_database():
    """检查并初始化数据库"""
    print("🚀 开始数据库初始化检查...")
    
    # 1. 测试连接
    if not test_database_connection():
        print("❌ 数据库连接失败，请检查配置")
        return False
    
    config = DatabaseConfig()
    engine = config.get_engine()
    
    try:
        with engine.connect() as connection:
            # 2. 检查关键表是否存在
            required_tables = ['users', 'posts', 'pets', 'comments']
            missing_tables = []
            
            for table_name in required_tables:
                result = connection.execute(text(f"""
                    SELECT COUNT(*) 
                    FROM information_schema.tables 
                    WHERE table_schema = 'pet_forum_db' 
                    AND table_name = '{table_name}'
                """))
                if result.fetchone()[0] == 0:
                    missing_tables.append(table_name)
            
            if missing_tables:
                print(f"⚠️  缺少以下表: {', '.join(missing_tables)}")
                print("💡 请运行 mysql_init.sql 脚本来创建表结构")
                return False
            else:
                print("✅ 所有必需的表都已存在")
            
            # 3. 检查默认数据
            user_count_result = connection.execute(text("SELECT COUNT(*) FROM users"))
            user_count = user_count_result.fetchone()[0]
            print(f"👥 用户数量: {user_count}")
            
            if user_count == 0:
                print("💡 建议创建默认管理员账户")
            
            hashtag_count_result = connection.execute(text("SELECT COUNT(*) FROM hashtags"))
            hashtag_count = hashtag_count_result.fetchone()[0]
            print(f"🏷️  话题标签数量: {hashtag_count}")
            
            return True
            
    except Exception as e:
        print(f"❌ 初始化检查失败: {e}")
        return False

# 创建会话工厂
def create_session_factory():
    """创建数据库会话工厂"""
    config = DatabaseConfig()
    engine = config.get_engine()
    SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    return SessionLocal

# 依赖注入函数（用于FastAPI）
def get_db():
    """获取数据库会话的依赖项"""
    SessionLocal = create_session_factory()
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

# 数据库性能监控
def monitor_database_performance():
    """监控数据库性能指标"""
    config = DatabaseConfig()
    engine = config.get_engine()
    
    try:
        with engine.connect() as connection:
            print("\n📈 数据库性能监控:")
            
            # 连接数统计
            connections = connection.execute(text("""
                SHOW STATUS LIKE 'Threads_connected'
            """))
            thread_connected = connections.fetchone()[1]
            print(f"🔗 当前连接数: {thread_connected}")
            
            # 查询缓存命中率
            query_cache = connection.execute(text("""
                SHOW STATUS LIKE 'Qcache%'
            """))
            for row in query_cache:
                print(f"📊 {row[0]}: {row[1]}")
                
            # 表大小统计
            table_sizes = connection.execute(text("""
                SELECT 
                    table_name,
                    ROUND(((data_length + index_length) / 1024 / 1024), 2) AS 'Size (MB)'
                FROM information_schema.tables 
                WHERE table_schema = 'pet_forum_db'
                ORDER BY (data_length + index_length) DESC
                LIMIT 5
            """))
            print("\n📁 最大的表:")
            for row in table_sizes:
                print(f"  • {row[0]}: {row[1]} MB")
                
    except Exception as e:
        print(f"❌ 性能监控失败: {e}")

# 主函数 - 用于直接运行此脚本
def main():
    """主函数"""
    print("=" * 50)
    print("🐾 AI宠物社区交流平台数据库配置工具")
    print("=" * 50)
    
    # 显示当前配置
    config = DatabaseConfig()
    print(f"\n🔧 当前配置:")
    print(f"   数据库URL: {config.DATABASE_URL}")
    print(f"   连接池大小: {config.POOL_SIZE}")
    print(f"   最大溢出: {config.MAX_OVERFLOW}")
    print(f"   连接回收: {config.POOL_RECYCLE}秒")
    print(f"   SQL日志: {config.ECHO}")
    
    # 执行初始化检查
    print("\n" + "=" * 30)
    success = initialize_database()
    
    if success:
        # 显示性能监控
        monitor_database_performance()
        print("\n🎉 数据库配置完成!")
    else:
        print("\n❌ 数据库配置存在问题，请参考mysql_setup_guide.md")
    
    print("=" * 50)

# 如果直接运行此脚本
if __name__ == "__main__":
    main()
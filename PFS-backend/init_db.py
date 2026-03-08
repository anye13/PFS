"""
数据库初始化脚本
用于创建默认数据和管理员账户
"""

import os
import sys
from sqlalchemy import create_engine, text
from passlib.context import CryptContext

# 密码加密上下文
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

def get_password_hash(password: str) -> str:
    """生成密码哈希"""
    return pwd_context.hash(password)

def initialize_default_data():
    """初始化默认数据"""
    # 数据库配置
    DATABASE_URL = os.getenv("DATABASE_URL", "mysql+pymysql://root:@localhost/pet_forum_db")
    
    try:
        # 创建数据库引擎
        engine = create_engine(DATABASE_URL, echo=True)
        print(f"🔌 连接到数据库: {DATABASE_URL}")
        
        with engine.connect() as connection:
            print("\n🚀 开始初始化默认数据...")
            
            # 1. 创建管理员账户
            print("\n👤 创建管理员账户...")
            admin_password_hash = get_password_hash("admin123")
            
            admin_insert = text("""
                INSERT IGNORE INTO users 
                (username, email, hashed_password, bio, is_admin, is_active) 
                VALUES 
                (:username, :email, :password, :bio, :is_admin, :is_active)
            """)
            
            connection.execute(admin_insert, {
                "username": "admin",
                "email": "admin@petforum.com",
                "password": admin_password_hash,
                "bio": "系统管理员",
                "is_admin": True,
                "is_active": True
            })
            
            # 2. 创建默认话题标签
            print("\n🏷️  创建默认话题标签...")
            default_hashtags = [
                '宠物日常', '宠物健康', '萌宠', '养宠心得', 
                '宠物训练', '宠物美容', '宠物医疗', '宠物营养',
                '猫咪', '狗狗', '仓鼠', '兔子', '鸟类', '爬虫', '鱼类'
            ]
            
            for tag in default_hashtags:
                try:
                    connection.execute(text("""
                        INSERT IGNORE INTO hashtags (name) VALUES (:name)
                    """), {"name": tag})
                except Exception as e:
                    print(f"⚠️  标签 '{tag}' 创建失败: {e}")
            
            # 3. 创建示例用户
            print("\n👥 创建示例用户...")
            sample_users = [
                {
                    "username": "petlover1",
                    "email": "petlover1@example.com",
                    "bio": "热爱各种小动物的铲屎官",
                    "password": "pet123456"
                },
                {
                    "username": "catmom",
                    "email": "catmom@example.com", 
                    "bio": "资深猫咪饲养员，家里有三只主子",
                    "password": "cat123456"
                },
                {
                    "username": "dogdad",
                    "email": "dogdad@example.com",
                    "bio": "金毛犬主人，喜欢分享训犬经验",
                    "password": "dog123456"
                }
            ]
            
            for user_data in sample_users:
                try:
                    password_hash = get_password_hash(user_data["password"])
                    connection.execute(text("""
                        INSERT IGNORE INTO users 
                        (username, email, bio, hashed_password, is_active) 
                        VALUES (:username, :email, :bio, :password, TRUE)
                    """), {
                        "username": user_data["username"],
                        "email": user_data["email"],
                        "bio": user_data["bio"],
                        "password": password_hash
                    })
                    print(f"   ✅ 用户 {user_data['username']} 创建成功")
                except Exception as e:
                    print(f"   ❌ 用户 {user_data['username']} 创建失败: {e}")
            
            # 4. 创建示例帖子
            print("\n📝 创建示例帖子...")
            sample_posts = [
                {
                    "title": "我家橘猫的搞笑日常",
                    "content": """今天我家橘猫又上演了经典的"纸箱逃脱术"！
                    早上给它准备了一个新纸箱，结果不到半小时就把自己卡在里面了。
                    看它一脸无辜的表情真的太可爱了！
                    分享给大家，希望能给各位铲屎官带来欢乐 😊""",
                    "author_id": 2,  # catmom
                    "hashtags": ['猫咪', '宠物日常', '萌宠']
                },
                {
                    "title": "金毛幼犬训练入门指南",
                    "content": """作为一个养了三年金毛的老父亲，分享一些基础训练心得：
                    1. 定时定点喂食，建立规律作息
                    2. 从小培养定点排便习惯
                    3. 用正向激励代替惩罚
                    4. 每天保证充足运动量
                    5. 社交化训练很重要
                    
                    新手铲屎官可以参考这些基础要点～""",
                    "author_id": 3,  # dogdad
                    "hashtags": ['狗狗', '宠物训练', '养宠心得']
                },
                {
                    "title": "宠物定期体检的重要性",
                    "content": """很多主人觉得宠物看起来很健康就不做体检，
                    这是非常危险的想法！
                    
                    建议每年至少做一次全面体检，包括：
                    - 血常规检查
                    - 生化指标检测  
                    - 心脏听诊
                    - 牙齿口腔检查
                    
                    早发现早治疗，为宠物健康保驾护航 ❤️""",
                    "author_id": 1,  # petlover1
                    "hashtags": ['宠物健康', '宠物医疗', '养宠心得']
                }
            ]
            
            for post_data in sample_posts:
                try:
                    # 插入帖子
                    post_result = connection.execute(text("""
                        INSERT INTO posts (title, content, author_id, status) 
                        VALUES (:title, :content, :author_id, 'published')
                    """), {
                        "title": post_data["title"],
                        "content": post_data["content"],
                        "author_id": post_data["author_id"]
                    })
                    
                    post_id = post_result.lastrowid
                    
                    # 关联话题标签
                    for tag_name in post_data["hashtags"]:
                        # 先确保标签存在
                        connection.execute(text("""
                            INSERT IGNORE INTO hashtags (name) VALUES (:name)
                        """), {"name": tag_name})
                        
                        # 获取标签ID
                        tag_result = connection.execute(text("""
                            SELECT id FROM hashtags WHERE name = :name
                        """), {"name": tag_name})
                        tag_row = tag_result.fetchone()
                        
                        if tag_row:
                            tag_id = tag_row[0]
                            # 建立帖子-标签关联
                            connection.execute(text("""
                                INSERT IGNORE INTO post_hashtags (post_id, hashtag_id) 
                                VALUES (:post_id, :tag_id)
                            """), {
                                "post_id": post_id,
                                "tag_id": tag_id
                            })
                    
                    print(f"   ✅ 帖子 '{post_data['title']}' 创建成功")
                    
                except Exception as e:
                    print(f"   ❌ 帖子 '{post_data['title']}' 创建失败: {e}")
            
            # 5. 提交事务
            connection.commit()
            print("\n✅ 默认数据初始化完成!")
            
            # 6. 显示初始化结果
            print("\n📊 初始化结果统计:")
            
            # 统计各类数据
            stats_queries = [
                ("管理员账户", "SELECT COUNT(*) FROM users WHERE is_admin = TRUE"),
                ("普通用户", "SELECT COUNT(*) FROM users WHERE is_admin = FALSE"),
                ("帖子数量", "SELECT COUNT(*) FROM posts"),
                ("话题标签", "SELECT COUNT(*) FROM hashtags"),
                ("评论数量", "SELECT COUNT(*) FROM comments"),
                ("宠物档案", "SELECT COUNT(*) FROM pets")
            ]
            
            for name, query in stats_queries:
                try:
                    result = connection.execute(text(query))
                    count = result.fetchone()[0]
                    status = "✅" if count > 0 else "➖"
                    print(f"   {status} {name}: {count}")
                except:
                    print(f"   ❓ {name}: 无法统计")
            
            print("\n🎉 数据库初始化成功完成!")
            print("\n🔑 默认管理员账户:")
            print("   用户名: admin")
            print("   邮箱: admin@petforum.com") 
            print("   密码: admin123")
            print("   💡 请及时修改默认密码!")
            
            return True
            
    except Exception as e:
        print(f"❌ 数据库初始化失败: {e}")
        return False

def reset_database():
    """重置数据库（谨慎使用）"""
    print("⚠️  警告: 此操作将删除所有数据!")
    confirm = input("确认要重置数据库吗? (输入 'YES' 确认): ")
    
    if confirm != "YES":
        print("❌ 操作已取消")
        return False
    
    DATABASE_URL = os.getenv("DATABASE_URL", "mysql+pymysql://root:@localhost/pet_forum_db")
    
    try:
        engine = create_engine(DATABASE_URL)
        
        with engine.connect() as connection:
            print("🗑️  正在清空所有数据...")
            
            # 按依赖关系顺序删除数据
            tables_to_clear = [
                'likes', 'favorites', 'post_hashtags', 'comments', 
                'post_images', 'posts', 'health_records', 'pets',
                'ai_messages', 'ai_conversations', 'messages', 
                'conversation_participants', 'conversations',
                'search_histories', 'follows', 'users', 'hashtags'
            ]
            
            for table in tables_to_clear:
                try:
                    connection.execute(text(f"DELETE FROM {table}"))
                    print(f"   ✅ {table} 数据已清空")
                except Exception as e:
                    print(f"   ⚠️  {table} 清空失败: {e}")
            
            connection.commit()
            print("✅ 数据库重置完成")
            return True
            
    except Exception as e:
        print(f"❌ 数据库重置失败: {e}")
        return False

def main():
    """主函数"""
    print("=" * 50)
    print("🐾 AI宠物社区交流平台数据库初始化工具")
    print("=" * 50)
    
    while True:
        print("\n请选择操作:")
        print("1. 初始化默认数据")
        print("2. 重置数据库（危险操作）")
        print("0. 退出")
        print("-" * 30)
        
        choice = input("请输入选项 (0-2): ").strip()
        
        if choice == "0":
            print("👋 再见!")
            break
        elif choice == "1":
            initialize_default_data()
        elif choice == "2":
            reset_database()
        else:
            print("❌ 无效选项，请重新选择")
        
        input("\n按回车键继续...")

if __name__ == "__main__":
    main()
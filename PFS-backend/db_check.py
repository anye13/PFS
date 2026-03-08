import os
import sys
from sqlalchemy import create_engine, text

def check_database():
    """检查数据库中的评论数据"""
    DATABASE_URL = os.getenv("DATABASE_URL", "mysql+pymysql://root:zcy13145257!!@localhost/pet_forum_db")
    
    try:
        engine = create_engine(DATABASE_URL)
        print("=== 数据库评论数据检查 ===\n")
        
        with engine.connect() as connection:
            # 查询最新的一些评论
            result = connection.execute(text("""
                SELECT id, content, image_url, post_id, author_id, created_at 
                FROM comments 
                ORDER BY id DESC 
                LIMIT 10
            """))
            
            print("最新10条评论:")
            print("-" * 80)
            for row in result:
                print(f"ID: {row[0]}")
                print(f"内容: {row[1]}")
                print(f"图片URL: {row[2] or 'None'}")
                print(f"帖子ID: {row[3]}")
                print(f"作者ID: {row[4]}")
                print(f"创建时间: {row[5]}")
                print("-" * 40)
            
            # 统计信息
            print("\n统计信息:")
            total_result = connection.execute(text("SELECT COUNT(*) FROM comments"))
            total_count = total_result.fetchone()[0]
            print(f"总评论数: {total_count}")
            
            with_image_result = connection.execute(text("SELECT COUNT(*) FROM comments WHERE image_url IS NOT NULL"))
            with_image_count = with_image_result.fetchone()[0]
            print(f"带图片评论数: {with_image_count}")
            
            print(f"图片评论占比: {with_image_count/total_count*100:.1f}%" if total_count > 0 else "0%")
            
    except Exception as e:
        print(f"数据库检查失败: {e}")

if __name__ == "__main__":
    check_database()
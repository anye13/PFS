"""
数据库迁移管理脚本
用于创建表结构、检查数据库状态等操作
"""

import os
import sys
from sqlalchemy import create_engine, text
from sqlalchemy.exc import SQLAlchemyError

def load_sql_file(filepath):
    """加载SQL文件内容"""
    try:
        with open(filepath, 'r', encoding='utf-8') as file:
            return file.read()
    except FileNotFoundError:
        print(f"❌ SQL文件未找到: {filepath}")
        return None
    except Exception as e:
        print(f"❌ 读取SQL文件失败: {e}")
        return None

def execute_sql_script(engine, sql_content):
    """执行SQL脚本"""
    try:
        # 分割SQL语句（按分号分割，但保留存储过程等完整语句）
        statements = []
        current_statement = ""
        
        for line in sql_content.split('\n'):
            line = line.strip()
            if line.startswith('--') or not line:  # 跳过注释和空行
                continue
            
            current_statement += line + " "
            
            # 检查是否是完整的语句结束
            if line.endswith(';') and not any(keyword in current_statement.upper() 
                                            for keyword in ['DELIMITER', 'BEGIN', 'END']):
                statements.append(current_statement.strip())
                current_statement = ""
        
        # 执行每个语句
        with engine.connect() as connection:
            for statement in statements:
                if statement.strip():
                    connection.execute(text(statement))
            connection.commit()
            
        return True
    except Exception as e:
        print(f"❌ 执行SQL失败: {e}")
        return False

def show_database_structure(engine):
    """显示数据库结构"""
    try:
        with engine.connect() as connection:
            # 获取所有表
            tables_result = connection.execute(text("""
                SELECT table_name, table_comment
                FROM information_schema.tables 
                WHERE table_schema = 'pet_forum_db'
                ORDER BY table_name
            """))
            
            print("\n📋 数据库表结构:")
            print("-" * 60)
            
            for row in tables_result:
                table_name = row[0]
                table_comment = row[1] or "无描述"
                print(f"\n📄 表名: {table_name}")
                print(f"📝 描述: {table_comment}")
                
                # 获取表的列信息
                columns_result = connection.execute(text(f"""
                    SELECT 
                        column_name,
                        data_type,
                        is_nullable,
                        column_default,
                        column_comment
                    FROM information_schema.columns 
                    WHERE table_schema = 'pet_forum_db' 
                    AND table_name = '{table_name}'
                    ORDER BY ordinal_position
                """))
                
                print("   列名".ljust(20) + "数据类型".ljust(15) + "可空".ljust(8) + "默认值".ljust(15) + "描述")
                print("   " + "-" * 70)
                
                for col in columns_result:
                    col_name = col[0] or ""
                    data_type = col[1] or ""
                    is_nullable = "YES" if col[2] == "YES" else "NO"
                    default_val = str(col[3]) if col[3] is not None else ""
                    comment = col[4] or ""
                    
                    print(f"   {col_name.ljust(20)}{data_type.ljust(15)}{is_nullable.ljust(8)}{default_val.ljust(15)}{comment}")
                
                # 获取外键约束
                fk_result = connection.execute(text(f"""
                    SELECT 
                        constraint_name,
                        column_name,
                        referenced_table_name,
                        referenced_column_name
                    FROM information_schema.key_column_usage 
                    WHERE table_schema = 'pet_forum_db' 
                    AND table_name = '{table_name}'
                    AND referenced_table_name IS NOT NULL
                """))
                
                fk_constraints = list(fk_result)
                if fk_constraints:
                    print("   🔗 外键约束:")
                    for fk in fk_constraints:
                        print(f"     • {fk[1]} → {fk[2]}.{fk[3]} ({fk[0]})")
                
                # 获取索引信息
                index_result = connection.execute(text(f"""
                    SELECT 
                        index_name,
                        column_name,
                        non_unique
                    FROM information_schema.statistics 
                    WHERE table_schema = 'pet_forum_db' 
                    AND table_name = '{table_name}'
                    AND index_name != 'PRIMARY'
                    ORDER BY index_name, seq_in_index
                """))
                
                indexes = {}
                for idx_row in index_result:
                    idx_name, col_name, non_unique = idx_row
                    if idx_name not in indexes:
                        indexes[idx_name] = {"columns": [], "unique": not non_unique}
                    indexes[idx_name]["columns"].append(col_name)
                
                if indexes:
                    print("   📇 索引:")
                    for idx_name, idx_info in indexes.items():
                        unique_flag = "UNIQUE" if idx_info["unique"] else "INDEX"
                        cols = ", ".join(idx_info["columns"])
                        print(f"     • {idx_name} ({unique_flag}): {cols}")
            
            return True
            
    except Exception as e:
        print(f"❌ 查询数据库结构失败: {e}")
        return False

def check_database_status(engine):
    """检查数据库状态"""
    try:
        with engine.connect() as connection:
            print("\n🔍 数据库状态检查:")
            print("-" * 30)
            
            # 检查数据库是否存在
            db_result = connection.execute(text("""
                SELECT SCHEMA_NAME 
                FROM information_schema.SCHEMATA 
                WHERE SCHEMA_NAME = 'pet_forum_db'
            """))
            
            if not db_result.fetchone():
                print("❌ 数据库 'pet_forum_db' 不存在")
                return False
            else:
                print("✅ 数据库 'pet_forum_db' 存在")
            
            # 检查表数量
            table_count_result = connection.execute(text("""
                SELECT COUNT(*) 
                FROM information_schema.tables 
                WHERE table_schema = 'pet_forum_db'
            """))
            table_count = table_count_result.fetchone()[0]
            print(f"📊 表数量: {table_count}")
            
            # 检查数据量
            print("\n📈 数据统计:")
            tables_to_check = ['users', 'posts', 'pets', 'comments', 'hashtags']
            
            for table_name in tables_to_check:
                try:
                    count_result = connection.execute(text(f"SELECT COUNT(*) FROM {table_name}"))
                    count = count_result.fetchone()[0]
                    print(f"   {table_name}: {count} 条记录")
                except:
                    print(f"   {table_name}: 表不存在")
            
            return True
            
    except Exception as e:
        print(f"❌ 检查数据库状态失败: {e}")
        return False

def create_sample_data(engine):
    """创建示例数据"""
    try:
        with engine.connect() as connection:
            print("\n🌱 正在创建示例数据...")
            
            # 检查是否已有数据
            user_count_result = connection.execute(text("SELECT COUNT(*) FROM users"))
            user_count = user_count_result.fetchone()[0]
            
            if user_count > 1:  # 除了默认管理员外还有其他用户
                print("💡 数据库中已有用户数据，跳过示例数据创建")
                return True
            
            # 创建示例用户
            sample_users = [
                ("petlover1", "petlover1@example.com", "宠物爱好者小王", "$2b$12$LQv3c1yqBWVHxkd0LHAkCOYz6TtxMQJqhN8/LewdBPj/RK.PZvO.S"),
                ("catmom", "catmom@example.com", "猫咪妈妈", "$2b$12$LQv3c1yqBWVHxkd0LHAkCOYz6TtxMQJqhN8/LewdBPj/RK.PZvO.S"),
                ("dogdad", "dogdad@example.com", "狗狗爸爸", "$2b$12$LQv3c1yqBWVHxkd0LHAkCOYz6TtxMQJqhN8/LewdBPj/RK.PZvO.S")
            ]
            
            for username, email, bio, password in sample_users:
                try:
                    connection.execute(text("""
                        INSERT IGNORE INTO users (username, email, bio, hashed_password, is_active) 
                        VALUES (:username, :email, :bio, :password, TRUE)
                    """), {
                        "username": username,
                        "email": email,
                        "bio": bio,
                        "password": password
                    })
                except Exception as e:
                    print(f"⚠️  创建用户 {username} 失败: {e}")
            
            # 创建示例帖子
            sample_posts = [
                ("我家猫咪的日常", "分享我家橘猫的可爱日常，今天又在家里捣乱了...", 2),
                ("狗狗训练心得", "分享一些狗狗基础训练的经验和技巧", 3),
                ("宠物健康管理", "关于宠物定期体检和疫苗接种的重要性", 1)
            ]
            
            for title, content, author_id in sample_posts:
                try:
                    connection.execute(text("""
                        INSERT IGNORE INTO posts (title, content, author_id, status) 
                        VALUES (:title, :content, :author_id, 'published')
                    """), {
                        "title": title,
                        "content": content,
                        "author_id": author_id
                    })
                except Exception as e:
                    print(f"⚠️  创建帖子 '{title}' 失败: {e}")
            
            connection.commit()
            print("✅ 示例数据创建完成")
            return True
            
    except Exception as e:
        print(f"❌ 创建示例数据失败: {e}")
        return False

def interactive_menu():
    """交互式菜单"""
    print("\n🎯 数据库迁移管理工具")
    print("=" * 40)
    print("请选择操作:")
    print("1. 创建数据库表结构")
    print("2. 显示数据库结构")
    print("3. 检查数据库状态")
    print("4. 创建示例数据")
    print("5. 全部执行")
    print("0. 退出")
    print("-" * 40)
    
    choice = input("请输入选项 (0-5): ").strip()
    return choice

def main():
    """主函数"""
    # 数据库配置
    DATABASE_URL = os.getenv("DATABASE_URL", "mysql+pymysql://root:@localhost/pet_forum_db")
    
    try:
        # 创建数据库引擎
        engine = create_engine(DATABASE_URL, echo=False)
        print(f"🔌 连接到数据库: {DATABASE_URL}")
        
        while True:
            choice = interactive_menu()
            
            if choice == "0":
                print("👋 再见!")
                break
            elif choice == "1":
                print("\n🏗️  正在创建数据库表结构...")
                sql_content = load_sql_file("mysql_init.sql")
                if sql_content and execute_sql_script(engine, sql_content):
                    print("✅ 表结构创建成功")
                else:
                    print("❌ 表结构创建失败")
                    
            elif choice == "2":
                print("\n📋 正在显示数据库结构...")
                show_database_structure(engine)
                
            elif choice == "3":
                print("\n🔍 正在检查数据库状态...")
                check_database_status(engine)
                
            elif choice == "4":
                print("\n🌱 正在创建示例数据...")
                create_sample_data(engine)
                
            elif choice == "5":
                print("\n⚡ 执行全部操作...")
                # 按顺序执行所有操作
                sql_content = load_sql_file("mysql_init.sql")
                if sql_content and execute_sql_script(engine, sql_content):
                    print("✅ 表结构创建成功")
                    show_database_structure(engine)
                    check_database_status(engine)
                    create_sample_data(engine)
                else:
                    print("❌ 操作执行失败")
                    
            else:
                print("❌ 无效选项，请重新选择")
                
            input("\n按回车键继续...")
            
    except SQLAlchemyError as e:
        print(f"❌ 数据库连接错误: {e}")
        print("💡 请检查数据库服务是否启动，以及连接配置是否正确")
    except KeyboardInterrupt:
        print("\n\n👋 程序被用户中断")
    except Exception as e:
        print(f"❌ 程序执行出错: {e}")

if __name__ == "__main__":
    main()
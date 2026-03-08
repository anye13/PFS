# MySQL数据库设置指南

## 📋 概述

本指南将帮助您在本地或服务器上设置 `pet_forum_db` 数据库，用于AI宠物社区交流平台。

## 🛠️ 环境准备

### 1. 安装MySQL

**Windows:**
- 下载 MySQL Community Server: https://dev.mysql.com/downloads/mysql/
- 运行安装程序，选择 Developer Default 配置
- 记住设置的 root 密码

**macOS:**
```bash
brew install mysql
brew services start mysql
```

**Ubuntu/Debian:**
```bash
sudo apt update
sudo apt install mysql-server
sudo systemctl start mysql
sudo mysql_secure_installation
```

### 2. 验证安装

```bash
mysql --version
```

## 🚀 数据库初始化

### 方法一：使用SQL脚本（推荐）

1. **连接到MySQL**
```bash
mysql -u root -p
```

2. **执行初始化脚本**
```sql
SOURCE /path/to/your/project/mysql_init.sql;
```

或者在命令行直接执行：
```bash
mysql -u root -p < mysql_init.sql
```

### 方法二：手动创建

1. **登录MySQL**
```bash
mysql -u root -p
```

2. **创建数据库**
```sql
CREATE DATABASE pet_forum_db CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE pet_forum_db;
```

3. **执行表创建语句**
复制 `mysql_init.sql` 中的表结构定义并执行。

## ⚙️ 配置文件设置

### 1. 环境变量配置

在项目根目录创建 `.env` 文件：

```env
# 数据库配置
DATABASE_URL=mysql+pymysql://root:your_password@localhost/pet_forum_db

# JWT配置
SECRET_KEY=your-very-secure-secret-key-change-this-in-production
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=30
REFRESH_TOKEN_EXPIRE_DAYS=7

# AI配置（可选）
OPENAI_API_KEY=your-openai-api-key-here

# 应用配置
DEBUG=True
PROJECT_NAME=AI宠物社区交流平台
VERSION=1.0.0
```

### 2. Python依赖安装

```bash
pip install pymysql sqlalchemy fastapi python-jose passlib bcrypt
```

## 🔍 验证数据库

### 1. 检查数据库和表

```sql
-- 登录MySQL
mysql -u root -p

-- 使用数据库
USE pet_forum_db;

-- 查看所有表
SHOW TABLES;

-- 查看表结构
DESCRIBE users;
DESCRIBE posts;
DESCRIBE pets;
```

### 2. 检查默认数据

```sql
-- 查看默认用户
SELECT id, username, email, is_admin FROM users;

-- 查看默认标签
SELECT * FROM hashtags;

-- 查看表数量
SELECT COUNT(*) as table_count FROM information_schema.tables 
WHERE table_schema = 'pet_forum_db';
```

## 🔧 常见问题解决

### 1. 连接拒绝错误

**问题：** `Access denied for user 'root'@'localhost'`

**解决方案：**
```sql
-- 重置root密码
ALTER USER 'root'@'localhost' IDENTIFIED BY 'new_password';
FLUSH PRIVILEGES;
```

### 2. 字符编码问题

**问题：** 中文显示乱码

**解决方案：**
确保在创建数据库时使用正确的字符集：
```sql
CREATE DATABASE pet_forum_db 
CHARACTER SET utf8mb4 
COLLATE utf8mb4_unicode_ci;
```

### 3. 权限不足

**问题：** `Permission denied`

**解决方案：**
```sql
-- 授予必要权限
GRANT ALL PRIVILEGES ON pet_forum_db.* TO 'root'@'localhost';
FLUSH PRIVILEGES;
```

### 4. 端口占用

**问题：** MySQL服务无法启动

**解决方案：**
```bash
# Windows
netstat -an | findstr :3306
taskkill /PID <进程ID> /F

# Linux/macOS
sudo lsof -i :3306
sudo kill -9 <进程ID>
```

## 🛡️ 安全建议

### 1. 生产环境配置

```sql
-- 创建专用用户
CREATE USER 'petforum_app'@'%' IDENTIFIED BY 'strong_password_here';
GRANT SELECT, INSERT, UPDATE, DELETE ON pet_forum_db.* TO 'petforum_app'@'%';
FLUSH PRIVILEGES;
```

### 2. 更新.env配置

```env
# 生产环境配置
DATABASE_URL=mysql+pymysql://petforum_app:strong_password_here@localhost/pet_forum_db
SECRET_KEY=your-very-long-random-secret-key-here
DEBUG=False
```

## 🧪 测试连接

### 1. Python测试脚本

创建 `test_db_connection.py`：

```python
import os
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

# 从环境变量读取数据库URL
DATABASE_URL = os.getenv("DATABASE_URL", "mysql+pymysql://root:@localhost/pet_forum_db")

try:
    # 创建引擎
    engine = create_engine(DATABASE_URL, echo=True)
    
    # 测试连接
    with engine.connect() as connection:
        result = connection.execute("SELECT 1")
        print("✅ 数据库连接成功!")
        print(f"数据库URL: {DATABASE_URL}")
        
        # 显示表数量
        result = connection.execute("""
            SELECT COUNT(*) as table_count 
            FROM information_schema.tables 
            WHERE table_schema = 'pet_forum_db'
        """)
        table_count = result.fetchone()[0]
        print(f"📊 数据库表数量: {table_count}")
        
except Exception as e:
    print(f"❌ 数据库连接失败: {e}")
```

运行测试：
```bash
python test_db_connection.py
```

## 📊 数据库维护

### 1. 备份数据库

```bash
# 备份整个数据库
mysqldump -u root -p pet_forum_db > backup_$(date +%Y%m%d).sql

# 备份特定表
mysqldump -u root -p pet_forum_db users posts > content_backup.sql
```

### 2. 恢复数据库

```bash
# 恢复数据库
mysql -u root -p pet_forum_db < backup_20260204.sql
```

### 3. 性能监控

```sql
-- 查看慢查询
SHOW VARIABLES LIKE 'slow_query_log';

-- 查看连接数
SHOW STATUS LIKE 'Threads_connected';

-- 查看表大小
SELECT 
    table_name,
    ROUND(((data_length + index_length) / 1024 / 1024), 2) AS 'Size (MB)'
FROM information_schema.tables 
WHERE table_schema = 'pet_forum_db'
ORDER BY (data_length + index_length) DESC;
```

## 🆘 技术支持

如果遇到问题，请检查：

1. MySQL服务是否正在运行
2. 数据库连接参数是否正确
3. 用户权限是否足够
4. 防火墙设置是否阻止连接

**联系方式：**
- MySQL官方文档: https://dev.mysql.com/doc/
- 项目GitHub Issues

---
*最后更新: 2026年2月4日*
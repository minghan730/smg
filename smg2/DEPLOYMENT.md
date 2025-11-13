# AI图文处理系统 - 完整部署指南

## 📋 目录
1. [系统要求](#系统要求)
2. [环境安装](#环境安装)
3. [项目部署](#项目部署)
4. [配置说明](#配置说明)
5. [启动应用](#启动应用)
6. [故障排查](#故障排查)

---

## 系统要求

- **操作系统**: Windows 10/11, macOS, Linux (Ubuntu 18.04+)
- **内存**: 最低 4GB RAM，推荐 8GB+
- **磁盘**: 最低 5GB 可用空间
- **网络**: 需要访问互联网

---

## 环境安装

### 1️⃣ 安装 Python

#### Windows:
```bash
# 下载 Python 3.10+ 
# 访问 https://www.python.org/downloads/
# 下载并运行安装程序
# ⚠️ 安装时勾选 "Add Python to PATH"
```

#### macOS:
```bash
# 使用 Homebrew
brew install python@3.10
```

#### Linux (Ubuntu/Debian):
```bash
sudo apt update
sudo apt install python3.10 python3-pip python3-venv -y
```

**验证安装:**
```bash
python --version  # 或 python3 --version
pip --version     # 或 pip3 --version
```

---

### 2️⃣ 安装 Git（可选，用于克隆项目）

#### Windows:
下载安装 https://git-scm.com/download/win

#### macOS:
```bash
brew install git
```

#### Linux:
```bash
sudo apt install git -y
```

---

### 3️⃣ 安装 MySQL（可选，仅需要文章管理功能时）

#### Windows:
下载安装 MySQL Community Server:
https://dev.mysql.com/downloads/mysql/

#### macOS:
```bash
brew install mysql
brew services start mysql
```

#### Linux:
```bash
sudo apt install mysql-server -y
sudo systemctl start mysql
sudo systemctl enable mysql
```

**配置 MySQL:**
```bash
# 登录 MySQL
mysql -u root -p

# 创建数据库
CREATE DATABASE ai_assistant CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;

# 创建用户（可选）
CREATE USER 'aiuser'@'localhost' IDENTIFIED BY 'your_password';
GRANT ALL PRIVILEGES ON ai_assistant.* TO 'aiuser'@'localhost';
FLUSH PRIVILEGES;
EXIT;
```

---

## 项目部署

### 1️⃣ 获取项目文件

**方式 A: 使用 Git 克隆**
```bash
git clone <your-repo-url>
cd smg2
```

**方式 B: 直接下载**
- 下载项目压缩包
- 解压到目标目录
- 进入项目目录

---

### 2️⃣ 创建虚拟环境（推荐）

```bash
# 进入项目目录
cd /path/to/smg2

# 创建虚拟环境
python -m venv venv

# 激活虚拟环境
# Windows:
venv\Scripts\activate

# macOS/Linux:
source venv/bin/activate
```

---

### 3️⃣ 安装项目依赖

```bash
# 确保在项目目录且虚拟环境已激活
pip install --upgrade pip
pip install -r requirements.txt
```

**如果 requirements.txt 缺失，手动安装核心依赖:**
```bash
pip install flask flask-cors flask-sqlalchemy pymysql openai pillow requests python-dotenv pandas scikit-learn pymilvus gunicorn waitress
```

---

## 配置说明

### 1️⃣ 创建 .env 配置文件

在项目根目录创建 `.env` 文件：

```bash
# 基础配置
# ==========================================

# OpenAI API配置
OPENAI_API_KEY=your_openai_api_key_here

# Pixabay API配置 (可选，用于图片搜索)
PIXABAY_API_KEY=your_pixabay_api_key_here

# Flask密钥
SECRET_KEY=your_random_secret_key_here


# Milvus 向量数据库配置
# ==========================================

# 使用远程 Milvus (推荐 - 如果有现成服务)
MILVUS_HOST=47.100.120.188
MILVUS_PORT=19530
MILVUS_COLLECTION=articles

# 或使用本地 Milvus (需要 Docker)
# MILVUS_HOST=localhost
# MILVUS_PORT=19530
# MILVUS_COLLECTION=articles


# MySQL 数据库配置 (可选)
# ==========================================
# 如果不配置，文章管理功能将不可用
# 在 app.py 中修改以下行:
# app.config['SQLALCHEMY_DATABASE_URI'] = 'mysql+pymysql://用户名:密码@localhost:3306/ai_assistant'


# 代理配置 (如果需要访问 OpenAI)
# ==========================================

# 如果有 Clash 等代理工具:
# HTTP_PROXY=http://127.0.0.1:7890
# HTTPS_PROXY=http://127.0.0.1:7890

# 或使用 OpenAI 中转服务:
# OPENAI_API_BASE=https://your-proxy-api.com/v1
```

---

### 2️⃣ 修改数据库配置（如果使用 MySQL）

编辑 `app.py` 文件，找到并修改:

```python
# 第 72 行左右
app.config['SQLALCHEMY_DATABASE_URI'] = 'mysql+pymysql://用户名:密码@localhost:3306/ai_assistant'
```

改为您的实际配置:
```python
app.config['SQLALCHEMY_DATABASE_URI'] = 'mysql+pymysql://root:your_password@localhost:3306/ai_assistant'
```

---

### 3️⃣ 配置代理（如需要 OpenAI 功能）

**选项 A: 本地有 Clash/V2Ray 等代理工具**

1. 启动代理工具
2. 查看 HTTP 代理端口（通常是 7890, 7891, 1080 等）
3. 在 `.env` 中添加:
```bash
HTTP_PROXY=http://127.0.0.1:7890
HTTPS_PROXY=http://127.0.0.1:7890
```

**选项 B: 使用 OpenAI 中转服务**

在 `.env` 中配置:
```bash
OPENAI_API_BASE=https://中转服务地址/v1
OPENAI_API_KEY=中转服务提供的API_Key
```

**选项 C: 跳过 OpenAI 功能**

不配置代理，以下功能将不可用:
- ❌ 智能对话
- ❌ 文章生成
- ❌ AI 图片生成
- ❌ 向量相似度推荐

但以下功能仍可用:
- ✅ 图片搜索（Pixabay）
- ✅ 基础图像编辑
- ✅ 文章 CRUD 管理
- ✅ 随机推荐

---

## 启动应用

### 开发环境启动（推荐新手）

```bash
# 确保在项目目录
cd /path/to/smg2

# 激活虚拟环境（如果使用）
# Windows: venv\Scripts\activate
# macOS/Linux: source venv/bin/activate

# 方式 1: 使用启动脚本
./start.sh    # Linux/macOS
# 或
bash start.sh  # Windows Git Bash

# 方式 2: 直接运行
python app.py

# 方式 3: 使用环境检测启动
python run_with_env.py
```

**访问地址:**
- 主页: http://localhost:5000
- 健康检查: http://localhost:5000/api/health

---

### 生产环境启动

#### 方式 A: 使用 Gunicorn (Linux/macOS)
```bash
gunicorn -w 4 -b 0.0.0.0:5000 app:app
```

#### 方式 B: 使用 Waitress (Windows)
```bash
waitress-serve --host=0.0.0.0 --port=5000 app:app
```

#### 方式 C: 使用 systemd (Linux 后台运行)

创建服务文件 `/etc/systemd/system/smg2.service`:
```ini
[Unit]
Description=AI Article System
After=network.target

[Service]
Type=simple
User=your_user
WorkingDirectory=/path/to/smg2
Environment="PATH=/path/to/smg2/venv/bin"
ExecStart=/path/to/smg2/venv/bin/gunicorn -w 4 -b 0.0.0.0:5000 app:app
Restart=always

[Install]
WantedBy=multi-user.target
```

启动服务:
```bash
sudo systemctl daemon-reload
sudo systemctl start smg2
sudo systemctl enable smg2
sudo systemctl status smg2
```

---

## 故障排查

### 问题 1: 无法访问 OpenAI API

**症状:**
```
ERROR:__main__:生成文本向量失败: Connection error.
```

**解决方案:**
1. 检查代理是否正在运行
2. 验证代理端口配置是否正确
3. 测试代理连接:
```bash
export HTTP_PROXY=http://127.0.0.1:7890
curl https://api.openai.com/v1/models
```

---

### 问题 2: Milvus 连接失败

**症状:**
```
ERROR:__main__:Milvus连接失败: ...
```

**解决方案:**
1. 检查 Milvus 服务是否运行
2. 验证 MILVUS_HOST 和 MILVUS_PORT 配置
3. 测试连接:
```bash
telnet 47.100.120.188 19530
```

---

### 问题 3: MySQL 连接失败

**症状:**
```
sqlalchemy.exc.OperationalError: (2003, "Can't connect to MySQL server...")
```

**解决方案:**
1. 检查 MySQL 服务是否运行
2. 验证数据库用户名、密码、数据库名
3. 确保数据库已创建:
```bash
mysql -u root -p -e "SHOW DATABASES LIKE 'ai_assistant';"
```

---

### 问题 4: 端口被占用

**症状:**
```
OSError: [Errno 48] Address already in use
```

**解决方案:**

查找并关闭占用端口的进程:
```bash
# Linux/macOS:
lsof -i :5000
kill -9 <PID>

# Windows:
netstat -ano | findstr :5000
taskkill /PID <PID> /F
```

或修改端口:
```python
# app.py 最后一行
app.run(host='0.0.0.0', port=5001, debug=True)
```

---

### 问题 5: 依赖安装失败

**症状:**
```
error: Microsoft Visual C++ 14.0 or greater is required
```

**解决方案 (Windows):**
1. 安装 Microsoft C++ Build Tools
2. 下载: https://visualstudio.microsoft.com/visual-cpp-build-tools/
3. 重新运行 `pip install -r requirements.txt`

---

## 最小化部署（快速测试）

如果只想快速测试，可以跳过以下内容:

**可以跳过:**
- ❌ MySQL（不需要文章管理）
- ❌ 代理配置（跳过 AI 功能）
- ❌ Pixabay API（跳过图片搜索）

**最小配置 .env:**
```bash
OPENAI_API_KEY=sk-xxx
MILVUS_HOST=47.100.120.188
MILVUS_PORT=19530
SECRET_KEY=any_random_string
```

**最小启动:**
```bash
pip install flask flask-cors pymilvus openai python-dotenv
python app.py
```

---

## 检查清单

部署前检查:
- [ ] Python 已安装 (3.10+)
- [ ] 项目依赖已安装
- [ ] .env 文件已配置
- [ ] Milvus 可连接（远程或本地）
- [ ] MySQL 已配置（如需要）
- [ ] 代理已配置（如需要 OpenAI）
- [ ] 防火墙允许端口 5000

启动后检查:
- [ ] http://localhost:5000 可访问
- [ ] http://localhost:5000/api/health 返回正常
- [ ] 前端页面加载正常
- [ ] 图片搜索功能正常
- [ ] AI 功能正常（如已配置代理）

---

## 联系支持

如有问题，请检查:
1. 本文档的故障排查部分
2. 项目 README.md
3. 日志输出信息

---

**部署成功后，访问 http://localhost:5000 开始使用！** 🎉



# 快速开始 - 5分钟部署指南

## 🚀 在全新电脑上快速部署

### 前提条件
- ✅ 已安装 Python 3.8+ （如果没有，见下方安装说明）
- ✅ 有网络连接

---

## 📦 方法 1: 一键自动安装（推荐）

```bash
# 1. 进入项目目录
cd /path/to/smg2

# 2. 运行安装脚本
chmod +x install.sh
./install.sh

# 3. 启动应用
./start.sh
```

**就是这么简单！** 🎉

访问 http://localhost:5000

---

## 🔧 方法 2: 手动安装（3步）

```bash
# 第 1 步：安装依赖
pip install -r requirements.txt

# 第 2 步：创建配置文件
cp .env.example .env
# 或手动创建 .env 文件（见下方）

# 第 3 步：启动应用
python app.py
```

---

## 📝 最小配置 .env 文件

```bash
# 创建 .env 文件，内容如下：
OPENAI_API_KEY=your_key_here
MILVUS_HOST=47.100.120.188
MILVUS_PORT=19530
SECRET_KEY=any_random_string
```

---

## ❓ 没有安装 Python？

### Windows
1. 访问 https://www.python.org/downloads/
2. 下载并安装
3. ⚠️ 安装时勾选 "Add Python to PATH"

### macOS
```bash
brew install python@3.10
```

### Linux (Ubuntu/Debian)
```bash
sudo apt update
sudo apt install python3 python3-pip -y
```

### 验证安装
```bash
python --version   # 应显示 3.8 以上版本
pip --version
```

---

## 🔑 获取 API Keys

### OpenAI API Key (必需 - AI 功能)
1. 访问 https://platform.openai.com/
2. 注册/登录
3. 创建 API Key
4. 复制到 .env 文件

**中国用户注意:**
- OpenAI 官网在国内无法直接访问
- 需要配置代理或使用中转服务
- 见 `DEPLOYMENT.md` 中的代理配置说明

### Pixabay API Key (可选 - 图片搜索)
1. 访问 https://pixabay.com/api/docs/
2. 注册账号
3. 获取免费 API Key

---

## 🌐 访问应用

启动后访问：
- **主页**: http://localhost:5000
- **健康检查**: http://localhost:5000/api/health

---

## ⚠️ 常见问题

### Q: 提示 "端口被占用"
```bash
# 修改 app.py 最后一行的端口号
app.run(host='0.0.0.0', port=5001)  # 改为 5001 或其他端口
```

### Q: OpenAI API 连接失败
```bash
# 配置代理（如果有 Clash）
# 在 .env 中添加：
HTTP_PROXY=http://127.0.0.1:7890
HTTPS_PROXY=http://127.0.0.1:7890
```

### Q: Milvus 连接失败
```bash
# 检查 Milvus 服务是否运行
# 或使用远程 Milvus：
MILVUS_HOST=47.100.120.188
MILVUS_PORT=19530
```

### Q: 缺少某些 Python 包
```bash
# 手动安装核心依赖
pip install flask flask-cors openai pymilvus python-dotenv pillow requests
```

---

## 📚 更多帮助

- **完整部署指南**: 查看 `DEPLOYMENT.md`
- **项目文档**: 查看 `README.md`
- **启动脚本**: 使用 `./start.sh`

---

## ✨ 功能概览

### ✅ 不需要 OpenAI 就能用的功能
- 图片搜索（Pixabay）
- 基础图像编辑（滤镜）
- 文章管理（增删改查）
- 随机推荐

### 🔑 需要 OpenAI API 的功能
- 智能对话（RAG 问答）
- AI 文章生成
- 向量相似度推荐
- 主题智能推荐
- AI 图片生成（DALL-E）

---

## 🎯 下一步

1. ✅ 完成基础安装
2. ⚙️ 配置 API Keys
3. 🔌 配置代理（如需要）
4. 🚀 启动应用
5. 🎨 开始使用！

**需要详细说明？** 查看 `DEPLOYMENT.md`

---

**祝您使用愉快！** 🎉



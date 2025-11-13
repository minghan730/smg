#!/bin/bash
# AI图文处理系统 - 自动安装脚本

set -e  # 遇到错误立即退出

echo "================================================"
echo "   AI图文处理系统 - 自动安装向导"
echo "================================================"
echo ""

# 检测操作系统
OS="Unknown"
if [[ "$OSTYPE" == "linux-gnu"* ]]; then
    OS="Linux"
elif [[ "$OSTYPE" == "darwin"* ]]; then
    OS="macOS"
elif [[ "$OSTYPE" == "msys" ]] || [[ "$OSTYPE" == "cygwin" ]]; then
    OS="Windows"
fi

echo "✓ 检测到操作系统: $OS"
echo ""

# 1. 检查 Python
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "1️⃣  检查 Python 环境"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"

if command -v python3 &> /dev/null; then
    PYTHON_VERSION=$(python3 --version | cut -d' ' -f2)
    echo "✓ Python 已安装: $PYTHON_VERSION"
    PYTHON_CMD="python3"
    PIP_CMD="pip3"
elif command -v python &> /dev/null; then
    PYTHON_VERSION=$(python --version | cut -d' ' -f2)
    echo "✓ Python 已安装: $PYTHON_VERSION"
    PYTHON_CMD="python"
    PIP_CMD="pip"
else
    echo "❌ 未检测到 Python"
    echo ""
    echo "请先安装 Python 3.10+:"
    echo "  - Linux: sudo apt install python3.10 python3-pip -y"
    echo "  - macOS: brew install python@3.10"
    echo "  - Windows: 访问 https://www.python.org/downloads/"
    exit 1
fi

# 检查 Python 版本
PYTHON_VERSION_NUM=$(echo $PYTHON_VERSION | cut -d'.' -f1,2)
if (( $(echo "$PYTHON_VERSION_NUM < 3.8" | bc -l) )); then
    echo "⚠️  Python 版本过低，建议使用 3.10+"
fi

echo ""

# 2. 创建虚拟环境
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "2️⃣  创建虚拟环境"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"

if [ -d "venv" ]; then
    echo "✓ 虚拟环境已存在"
else
    echo "正在创建虚拟环境..."
    $PYTHON_CMD -m venv venv
    echo "✓ 虚拟环境创建成功"
fi

# 激活虚拟环境
if [[ "$OS" == "Windows" ]]; then
    source venv/Scripts/activate
else
    source venv/bin/activate
fi

echo "✓ 虚拟环境已激活"
echo ""

# 3. 安装依赖
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "3️⃣  安装项目依赖"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"

echo "正在升级 pip..."
pip install --upgrade pip -q

if [ -f "requirements.txt" ]; then
    echo "正在安装依赖包（可能需要几分钟）..."
    pip install -r requirements.txt -q
    echo "✓ 依赖安装完成"
else
    echo "⚠️  未找到 requirements.txt，安装核心依赖..."
    pip install flask flask-cors flask-sqlalchemy pymysql openai pillow requests python-dotenv pandas scikit-learn pymilvus gunicorn waitress -q
    echo "✓ 核心依赖安装完成"
fi

echo ""

# 4. 创建 .env 文件
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "4️⃣  配置环境变量"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"

if [ -f ".env" ]; then
    echo "✓ .env 文件已存在"
    read -p "是否重新生成 .env 文件？(y/N) " -n 1 -r
    echo
    if [[ ! $REPLY =~ ^[Yy]$ ]]; then
        echo "保留现有 .env 文件"
    else
        mv .env .env.backup
        echo "✓ 已备份为 .env.backup"
        CREATE_ENV=true
    fi
else
    CREATE_ENV=true
fi

if [ "$CREATE_ENV" = true ]; then
    cat > .env << 'ENVEOF'
# OpenAI API配置
OPENAI_API_KEY=your_openai_api_key_here

# Pixabay API配置（可选）
PIXABAY_API_KEY=your_pixabay_api_key_here

# Milvus远程连接配置（推荐使用远程服务）
MILVUS_HOST=47.100.120.188
MILVUS_PORT=19530
MILVUS_COLLECTION=articles

# Flask密钥
SECRET_KEY=b3b2d1c0a9f8e7d6c5b4a39281706f5e4d3c2b1a09876543210fedcba98765432

# 代理配置（如需要访问 OpenAI，取消注释并修改）
# HTTP_PROXY=http://127.0.0.1:7890
# HTTPS_PROXY=http://127.0.0.1:7890
ENVEOF
    echo "✓ .env 文件已创建"
fi

echo ""

# 5. 检查配置
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "5️⃣  配置检查"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"

# 检查 API Key
if grep -q "your_openai_api_key_here" .env; then
    echo "⚠️  OpenAI API Key 未配置"
    echo "   请编辑 .env 文件，填写真实的 OPENAI_API_KEY"
    echo "   如果暂时不需要 AI 功能，可以跳过"
else
    echo "✓ OpenAI API Key 已配置"
fi

# 检查 Milvus 连接
echo ""
echo "正在测试 Milvus 连接..."
$PYTHON_CMD << 'PYEOF'
import os
import sys
from dotenv import load_dotenv

load_dotenv()

try:
    from pymilvus import connections
    host = os.getenv("MILVUS_HOST", "localhost")
    port = os.getenv("MILVUS_PORT", "19530")
    
    connections.connect(
        alias="install_test",
        host=host,
        port=port,
        timeout=5
    )
    connections.disconnect("install_test")
    print(f"✓ Milvus 连接成功 ({host}:{port})")
    sys.exit(0)
except Exception as e:
    print(f"⚠️  Milvus 连接失败: {e}")
    print(f"   请检查 Milvus 服务是否运行")
    sys.exit(1)
PYEOF

echo ""

# 6. 完成
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "✅ 安装完成！"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""
echo "下一步操作："
echo ""
echo "1. 编辑配置文件（如需要）:"
echo "   nano .env"
echo ""
echo "2. 启动应用:"
echo "   ./start.sh"
echo "   或"
echo "   python app.py"
echo ""
echo "3. 访问应用:"
echo "   http://localhost:5000"
echo ""
echo "4. 查看完整部署文档:"
echo "   cat DEPLOYMENT.md"
echo ""
echo "================================================"



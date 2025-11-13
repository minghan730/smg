#!/bin/bash
# AI图文处理系统 - 启动脚本

echo "================================================"
echo "   AI图文处理系统启动中..."
echo "================================================"

# 进入项目目录
cd /root/smg/smg2

# 检查 .env 文件
if [ ! -f .env ]; then
    echo "❌ 错误：.env 文件不存在"
    exit 1
fi

# 检查 API Key 配置
if grep -q "your_openai_api_key_here" .env; then
    echo "⚠️  警告：请先在 .env 文件中配置 OPENAI_API_KEY"
    echo "   编辑命令: nano /root/smg/smg2/.env"
    read -p "是否继续启动？(y/n) " -n 1 -r
    echo
    if [[ ! $REPLY =~ ^[Yy]$ ]]; then
        exit 1
    fi
fi

# 检查依赖
echo "📦 检查依赖..."
python3 -c "import flask, pymilvus, openai" 2>/dev/null
if [ $? -ne 0 ]; then
    echo "❌ 缺少依赖，正在安装..."
    pip install -r requirements.txt
fi

# 测试 Milvus 连接
echo "🔌 测试 Milvus 连接..."
python3 << 'PYEOF'
import os
from dotenv import load_dotenv
from pymilvus import connections
load_dotenv()
try:
    connections.connect(
        alias="test",
        host=os.getenv("MILVUS_HOST", "localhost"),
        port=os.getenv("MILVUS_PORT", "19530"),
        timeout=5
    )
    connections.disconnect("test")
    print("✓ Milvus 连接成功")
except Exception as e:
    print(f"⚠️  Milvus 连接失败: {e}")
PYEOF

# 启动应用
echo ""
echo "🚀 启动 Flask 应用..."
echo "📍 访问地址: http://localhost:5000"
echo "📖 健康检查: http://localhost:5000/api/health"
echo ""
echo "按 Ctrl+C 停止服务"
echo "================================================"
echo ""

python3 app.py



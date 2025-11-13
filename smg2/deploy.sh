#!/bin/bash

# AI图文处理应用部署脚本

echo "🚀 开始部署AI图文处理应用..."

# 检查Python环境
if ! command -v python3 &> /dev/null; then
    echo "❌ Python3 未安装，请先安装Python3"
    exit 1
fi

# 创建虚拟环境
echo "📦 创建Python虚拟环境..."
python3 -m venv venv
source venv/bin/activate

# 安装后端依赖
echo "📥 安装后端依赖..."
cd backend
pip install -r requirements.txt

# 复制环境变量文件
if [ ! -f .env ]; then
    echo "⚙️ 创建环境变量文件..."
    cp .env.example .env
    echo "请编辑 backend/.env 文件，填入您的API密钥"
fi

# 返回根目录
cd ..

# 启动前端服务（使用Python简单服务器）
echo "🌐 启动前端服务..."
python3 -m http.server 8000 &
FRONTEND_PID=$!

# 启动后端服务
echo "🔧 启动后端服务..."
cd backend
python app.py &
BACKEND_PID=$!

# 返回根目录
cd ..

echo "✅ 部署完成！"
echo ""
echo "📍 前端地址: http://localhost:8000"
echo "🔧 后端地址: http://localhost:5000"
echo "📖 API文档: http://localhost:5000"
echo ""
echo "停止服务请运行: ./stop.sh"

# 保存进程ID
echo $FRONTEND_PID > frontend.pid
echo $BACKEND_PID > backend.pid

# 等待用户输入
echo "按 Ctrl+C 停止服务"
wait


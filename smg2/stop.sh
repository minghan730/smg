#!/bin/bash

# 停止AI图文处理应用服务

echo "🛑 停止AI图文处理应用服务..."

# 停止前端服务
if [ -f frontend.pid ]; then
    FRONTEND_PID=$(cat frontend.pid)
    if ps -p $FRONTEND_PID > /dev/null; then
        kill $FRONTEND_PID
        echo "✅ 前端服务已停止"
    fi
    rm frontend.pid
fi

# 停止后端服务
if [ -f backend.pid ]; then
    BACKEND_PID=$(cat backend.pid)
    if ps -p $BACKEND_PID > /dev/null; then
        kill $BACKEND_PID
        echo "✅ 后端服务已停止"
    fi
    rm backend.pid
fi

# 停止所有相关进程
pkill -f "python3 -m http.server 8000"
pkill -f "python app.py"

echo "🏁 所有服务已停止"


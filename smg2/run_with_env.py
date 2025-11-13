import subprocess
import sys
import os
import socket
import time
from dotenv import load_dotenv

# 加载环境变量
load_dotenv()

# 自动运行 PowerShell 脚本，确保 Docker 和 Milvus 已启动
def start_docker_and_milvus():
    # 检查是否使用远程Milvus
    milvus_host = os.getenv("MILVUS_HOST", "localhost")
    if milvus_host != "localhost" and milvus_host != "127.0.0.1":
        print(f"检测到远程Milvus配置: {milvus_host}")
        print("跳过本地Docker启动，将直接连接远程Milvus...")
        return
    
    script_path = os.path.join(os.path.dirname(__file__), 'start_docker_and_milvus.ps1')
    if not os.path.exists(script_path):
        print(f"未找到 {script_path}，请确认脚本已存在。")
        sys.exit(1)
    print("正在自动检测并启动 Docker Desktop 和 Milvus...")
    result = subprocess.run([
        'powershell',
        '-ExecutionPolicy', 'Bypass',
        '-File', script_path
    ], capture_output=True)
    # 尝试多种编码解码输出，保证不会因乱码报错
    def safe_decode(b):
        for enc in ('utf-8', 'gbk', 'utf-8-sig'):
            try:
                return b.decode(enc)
            except Exception:
                continue
        return b.decode('utf-8', errors='ignore')
    stdout = safe_decode(result.stdout)
    print(stdout)
    if result.returncode != 0:
        stderr = safe_decode(result.stderr)
        print("启动 Docker/Milvus 失败：", stderr)
        sys.exit(1)

def wait_for_port(host, port, timeout=120):
    print(f"等待 Milvus ({host}:{port}) 准备就绪...")
    start_time = time.time()
    while time.time() - start_time < timeout:
        try:
            with socket.create_connection((host, port), timeout=2):
                print(f"Milvus 在 {host}:{port} 上已准备就绪。")
                return True
        except Exception:
            time.sleep(2)
    print(f"超时：在 {timeout} 秒后，Milvus 在 {host}:{port} 上不可用。")
    sys.exit(1)

def wait_for_milvus_sdk(host='localhost', port='19530', max_retries=30, delay=2):
    print(f"等待 Milvus SDK 连接 ({host}:{port}) 准备就绪...")
    try:
        from pymilvus import connections
    except ImportError:
        print("未安装 pymilvus，跳过 SDK 检查。")
        return
    for i in range(max_retries):
        try:
            connections.connect(alias="check", host=host, port=port)
            connections.disconnect(alias="check")
            print("Milvus SDK 连接成功。")
            return
        except Exception as e:
            print(f"Milvus SDK 连接失败（重试 {i+1}/{max_retries}）：{e}")
            time.sleep(delay)
    print(f"超时：在 {max_retries*delay} 秒后，Milvus SDK 无法连接到 {host}:{port}。")
    sys.exit(1)

if __name__ == "__main__":
    # 获取Milvus配置
    milvus_host = os.getenv("MILVUS_HOST", "localhost")
    milvus_port = int(os.getenv("MILVUS_PORT", "19530"))
    
    # 启动Docker和Milvus（如果是本地）
    start_docker_and_milvus()
    
    # 等待Milvus就绪
    wait_for_port(milvus_host, milvus_port, timeout=120)
    wait_for_milvus_sdk(milvus_host, str(milvus_port), max_retries=30, delay=2)
    
    # 自动启动 Flask 主程序
    from app import app
    print(f"Milvus ({milvus_host}:{milvus_port}) 已就绪，正在启动 Flask 应用...")
    app.run(host="0.0.0.0", port=5000)

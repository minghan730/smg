# 图片处理服务使用说明

## 概述

`test_image_service.py` 是一个独立的图片处理服务，用于接收图片编辑请求并返回本地固定的图片。

## 功能

- 接收 POST 请求，包含图片文件和提示词（prompt）
- 返回本地固定的一张图片（base64编码）
- 支持跨域请求（CORS）

## 使用方法

### 1. 准备固定图片

在 `processed` 文件夹中放置一张固定图片，命名为 `fixed_response_image.png`

或者修改 `test_image_service.py` 中的 `FIXED_IMAGE_PATH` 变量指向你的图片路径。

### 2. 启动服务

```bash
# 方式1：直接运行
python test_image_service.py

# 方式2：指定端口（默认8000）
IMAGE_SERVICE_PORT=8000 python test_image_service.py
```

服务将在 `http://localhost:8000` 启动

### 3. 验证服务

访问健康检查接口：
```bash
curl http://localhost:8000/health
```

### 4. 配置主服务（app.py）

确保 `app.py` 中的外部服务URL指向这个服务：

```python
# 在 .env 文件中添加（可选）
EXTERNAL_IMAGE_SERVICE_URL=http://localhost:8000/api/process-image
```

或者在 `app.py` 第522行已经设置了默认值：
```python
external_service_url = os.getenv("EXTERNAL_IMAGE_SERVICE_URL", "http://localhost:8000/api/process-image")
```

## API 接口

### POST /api/process-image

**请求格式：**
- Content-Type: `multipart/form-data`
- 参数：
  - `image`: 图片文件
  - `prompt`: 编辑提示词（可选）

**响应格式：**
```json
{
  "success": true,
  "image": "data:image/png;base64,iVBORw0KGgo...",
  "message": "已返回固定图片"
}
```

## 测试

使用 curl 测试：

```bash
curl -X POST http://localhost:8000/api/process-image \
  -F "image=@your_image.png" \
  -F "prompt=将背景变为红色"
```

## 注意事项

1. 确保 `processed` 文件夹中存在固定图片，或修改代码中的图片路径
2. 如果固定图片不存在，服务会尝试使用 `processed` 文件夹中的其他图片
3. 如果所有图片都不存在，服务会返回错误
4. 确保端口8000未被占用，或使用环境变量 `IMAGE_SERVICE_PORT` 指定其他端口






















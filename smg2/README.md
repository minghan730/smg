# AI图文处理助手

一个功能完整的AI图文处理前端应用，专注于使用DALL-E进行高质量图像生成和编辑。

## 功能特性

### 🤖 智能对话界面
- 类似ChatGPT的聊天界面
- 支持图片上传和文本输入
- 实时消息显示和交互

### 🎨 文生图功能
- 根据文字描述生成图片
- 使用DALL-E 3进行高质量图像生成
- 智能理解用户需求

### ✨ 图像编辑
- 使用DALL-E 2进行AI驱动的图像编辑
- 基于文本描述的智能图像修改
- 支持基础滤镜调节（亮度、对比度、饱和度）

### ⚙️ 个性化设置
- OpenAI API密钥配置
- 深色/浅色主题切换
- 设置本地保存

## 技术栈

- **前端框架**: 纯HTML/CSS/JavaScript
- **后端框架**: Flask
- **AI服务**: OpenAI DALL-E
- **图像处理**: Pillow（基础处理）
- **UI设计**: 现代化响应式设计
- **图标库**: Font Awesome
- **样式**: CSS3 + Flexbox + Grid

## 文件结构

```
ai-frontend/
├── index.html          # 主页面
├── styles.css          # 样式文件
├── script.js           # 功能脚本
├── app.py              # Flask后端
├── config.py           # 配置文件
├── requirements.txt    # Python依赖
├── .env.example        # 环境变量示例
├── deploy.sh           # 部署脚本
├── stop.sh             # 停止脚本
└── README.md           # 项目说明
```

## 快速开始

### 1. 环境准备

```bash
# 克隆项目
git clone <repository-url>
cd ai-frontend

# 创建虚拟环境
python -m venv venv
source venv/bin/activate  # Linux/Mac
# 或
venv\Scripts\activate     # Windows

# 安装依赖
pip install -r requirements.txt
```

### 2. 配置API密钥

```bash
# 复制环境变量文件
cp .env.example .env

# 编辑.env文件，添加您的OpenAI API Key
OPENAI_API_KEY=your_openai_api_key_here
```

### 3. 启动应用

```bash
# 启动后端服务
python app.py

# 或使用部署脚本
chmod +x deploy.sh
./deploy.sh
```

### 4. 访问应用

打开浏览器访问 `http://localhost:5000`

## 功能说明

### 文生图功能
1. 在智能对话界面选择"文生图"模式
2. 输入详细的图片描述
3. 点击发送按钮
4. 等待DALL-E生成高质量图片

### 图像编辑功能
1. 上传要编辑的图片
2. 选择"图像编辑"模式
3. 输入修改描述（如"改成卡通风格"）
4. AI将基于描述智能修改图片

### 基础图像处理
1. 切换到"图像编辑"标签
2. 上传图片
3. 使用滑块调节亮度、对比度、饱和度
4. 下载处理后的图片

## API接口

### 文生图接口
```
POST /api/text-to-image
Content-Type: application/json

{
    "prompt": "图片描述",
    "size": "1024x1024",
    "quality": "standard"
}
```

### 图像编辑接口
```
POST /api/edit-image
Content-Type: application/json

{
    "image": "base64编码的图片",
    "prompt": "修改描述"
}
```

### 健康检查
```
GET /api/health
```

## 配置说明

### 环境变量
- `OPENAI_API_KEY`: OpenAI API密钥（必需）
- `SECRET_KEY`: Flask应用密钥（可选）

### 支持的图片格式
- PNG, JPG, JPEG, GIF, WebP
- 最大文件大小：5MB

## 部署说明

### 本地部署
```bash
# 使用Flask开发服务器
python app.py

# 使用Gunicorn（生产环境）
gunicorn -w 4 -b 0.0.0.0:5000 app:app
```

### Docker部署
```bash
# 构建镜像
docker build -t ai-assistant .

# 运行容器
docker run -p 5000:5000 -e OPENAI_API_KEY=your_key ai-assistant
```

## 注意事项

1. **API密钥安全**: 请妥善保管OpenAI API密钥，不要在客户端代码中暴露
2. **图片大小**: 建议上传图片大小不超过5MB
3. **网络连接**: DALL-E功能需要稳定的网络连接
4. **API配额**: 注意OpenAI API的使用配额和费用
5. **浏览器兼容性**: 支持Chrome 60+, Firefox 55+, Safari 12+, Edge 79+

## 故障排除

### 常见问题

**Q: 图片生成失败**
A: 检查OpenAI API密钥是否正确配置，确保账户有足够的API配额

**Q: 图像编辑不工作**
A: 确保上传的图片是PNG格式，DALL-E 2的编辑功能对图片格式有要求

**Q: 后端服务启动失败**
A: 检查Python环境和依赖是否正确安装，确保端口5000未被占用

### 日志查看
```bash
# 查看应用日志
tail -f app.log

# 或在开发模式下直接查看控制台输出
```

## 开发计划

- [x] 集成DALL-E文生图功能
- [x] 集成DALL-E图像编辑功能
- [x] 移除云服务依赖
- [x] 简化依赖包
- [ ] 添加图片历史记录
- [ ] 支持批量图片处理
- [ ] 添加更多图像编辑选项
- [ ] 优化移动端体验

## 许可证

MIT License

## 联系方式

如有问题或建议，请通过以下方式联系：
- 邮箱: support@example.com
- GitHub Issues: 在项目仓库中提交问题

---

**享受AI图像处理的乐趣！** 🚀


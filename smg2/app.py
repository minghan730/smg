# ===== 向量数据库（Milvus）集成相关 =====
try:
    from pymilvus import (
        connections,
        Collection,
        utility,
        CollectionSchema,
        FieldSchema,
        DataType,
    )

    MILVUS_ENABLED = True
except ImportError:
    MILVUS_ENABLED = False
    # logger 未定义，不能在此处用 logger.warning
    print("未安装pymilvus，向量数据库功能不可用。请 pip install pymilvus")

# ...existing code...

# （剪切到此处，与其他API路由一起）


#!/usr/bin/env python3
# -*- coding: utf-8 -*-


"""
AI图文处理后端服务
基于Flask框架，集成DALL-E进行图像处理，新增图片搜索功能
"""

from flask import Flask, request, jsonify, send_from_directory, send_file
from flask_cors import CORS
from PIL import Image, ImageEnhance
import openai
import base64
import io
import os
import logging
import requests
import re
import zipfile
from datetime import datetime
from dotenv import load_dotenv
from flask_sqlalchemy import SQLAlchemy
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from werkzeug.utils import secure_filename

# 自动加载.env文件，确保os.getenv能正确读取API Key
load_dotenv()

# 配置日志
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = Flask(__name__, static_folder=".", static_url_path="/")
CORS(app)  # 允许跨域请求

# 配置
UPLOAD_FOLDER = "uploads"
PROCESSED_FOLDER = "processed"
MAX_FILE_SIZE = 1 * 1024 * 1024  # 1MB

# 确保目录存在
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
os.makedirs(PROCESSED_FOLDER, exist_ok=True)

# OpenAI配置
# 从环境变量中获取API密钥，确保安全性
openai.api_key = os.getenv("OPENAI_API_KEY")

# Pixabay API配置
PIXABAY_API_KEY = os.getenv("PIXABAY_API_KEY")

# SQLAlchemy & MySQL 配置 —— 从环境变量读取
# 格式：mysql+pymysql://用户名:密码@主机:端口/数据库名
app.config["SQLALCHEMY_DATABASE_URI"] = os.getenv(
    "SQLALCHEMY_DATABASE_URI",
    "mysql+pymysql://root:password@localhost:3306/ai_assistant",  # 默认值（如果.env未配置）
)
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

# 初始化SQLAlchemy
# 一定要在app.config配置好后再初始化
db = SQLAlchemy(app)


# 文章模型
class Article(db.Model):
    __tablename__ = "articles"
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(255), nullable=False)
    content = db.Column(db.Text, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    topic_id = db.Column(db.Integer)

    def to_dict(self):
        return {
            "id": self.id,
            "title": self.title,
            "content": self.content,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "topic_id": self.topic_id,
        }


# 预设新闻类别及描述（优化：描述为“这篇文章包括...”风格）
NEWS_LABELS = [
    (
        "经济",
        "这篇文章包括金融、市场、投资、贸易、宏观经济、企业动态、货币政策、经济增长、通货膨胀等内容。",
    ),
    (
        "体育",
        "这篇文章包括体育赛事、运动员表现、比赛结果、体育精神、奥运会、足球、篮球、田径等内容。",
    ),
    (
        "战争",
        "这篇文章包括军事冲突、战争进展、武装冲突、国际局势、军事战略、和平谈判、军队动态等内容。",
    ),
    (
        "科技",
        "这篇文章包括科技创新、人工智能、互联网、电子产品、科学研究、技术突破、IT产业、前沿科技等内容。",
    ),
    (
        "娱乐",
        "这篇文章包括影视剧、明星动态、音乐、综艺节目、娱乐圈新闻、演唱会、电影、八卦等内容。",
    ),
    (
        "健康",
        "这篇文章包括医疗健康、疾病预防、养生保健、医学研究、健康饮食、心理健康、医疗政策等内容。",
    ),
    (
        "教育",
        "这篇文章包括学校教育、教育政策、考试招生、学科教学、教育改革、留学、师资培训等内容。",
    ),
    (
        "政治",
        "这篇文章包括国内外政治动态、政府政策、选举、政党活动、外交关系、领导人讲话等内容。",
    ),
    (
        "社会",
        "这篇文章包括社会新闻、民生问题、社会事件、治安、公益、社会热点、城市管理等内容。",
    ),
    (
        "文化",
        "这篇文章包括传统文化、历史、艺术、文学、非遗、节日习俗、文化交流、博物馆等内容。",
    ),
]

# 类别到topic_id的映射
TOPIC_ID_MAP = {
    "经济": 1,
    "体育": 2,
    "战争": 3,
    "科技": 4,
    "娱乐": 5,
    "健康": 6,
    "教育": 7,
    "政治": 8,
    "社会": 9,
    "文化": 10,
}

# ===== 向量数据库（Milvus）集成相关 =====
try:
    from pymilvus import (
        connections,
        Collection,
        utility,
        CollectionSchema,
        FieldSchema,
        DataType,
    )

    MILVUS_ENABLED = True
except ImportError:
    MILVUS_ENABLED = False
    logger.warning("未安装pymilvus，向量数据库功能不可用。请 pip install pymilvus")

MILVUS_HOST = os.getenv("MILVUS_HOST", "localhost")
MILVUS_PORT = os.getenv("MILVUS_PORT", "19530")
MILVUS_COLLECTION = os.getenv("MILVUS_COLLECTION", "articles")


# 自动检测并创建Milvus collection（1536维embedding）
def ensure_milvus_collection():
    if MILVUS_ENABLED:
        try:
            if not utility.has_collection(MILVUS_COLLECTION):
                fields = [
                    FieldSchema(
                        name="id", dtype=DataType.INT64, is_primary=True, auto_id=False
                    ),
                    FieldSchema(name="title", dtype=DataType.VARCHAR, max_length=255),
                    FieldSchema(
                        name="content", dtype=DataType.VARCHAR, max_length=4096
                    ),
                    FieldSchema(
                        name="embedding", dtype=DataType.FLOAT_VECTOR, dim=1536
                    ),
                ]
                schema = CollectionSchema(fields, description="Articles collection")
                Collection(MILVUS_COLLECTION, schema)
                logger.info(f"Milvus collection '{MILVUS_COLLECTION}' 已自动创建.")
        except Exception as e:
            logger.error(f"Milvus collection 检查/创建失败: {e}")


# 连接Milvus
if MILVUS_ENABLED:
    try:
        connections.connect(alias="default", host=MILVUS_HOST, port=MILVUS_PORT)
        logger.info(f"已连接Milvus: {MILVUS_HOST}:{MILVUS_PORT}")
        ensure_milvus_collection()
    except Exception as e:
        logger.error(f"Milvus连接失败: {e}")
        MILVUS_ENABLED = False


# 生成文本向量（可用OpenAI或本地模型）
def get_text_embedding(text):
    try:
        if not openai.api_key:
            logger.warning("OpenAI API Key 未配置，无法生成向量。")
            return None
        resp = openai.embeddings.create(model="text-embedding-ada-002", input=text)
        embedding = resp.data[0].embedding
        logger.info(
            f"生成文本向量: {embedding[:10]}... 共{len(embedding)}维"
        )  # 打印前10维和维度
        return embedding
    except Exception as e:
        logger.error(f"生成文本向量失败: {e}")
        return None


# 向量库同步（插入/更新）
def sync_to_vector_db(article):
    if not MILVUS_ENABLED:
        logger.info("Milvus未启用，跳过向量同步。")
        return
    try:
        ensure_milvus_collection()
        collection = Collection(MILVUS_COLLECTION)
        embedding = get_text_embedding(article.content)
        if embedding is None:
            logger.warning("未获取到向量，跳过同步。")
            return
        # upsert: 先删后插
        delete_from_vector_db(article.id)
        data = [[article.id], [article.title], [article.content], [embedding]]
        collection.insert(data)
        logger.info(f"文章ID={article.id} 已同步到Milvus")
    except Exception as e:
        logger.error(f"同步到Milvus失败: {e}")


# 向量库删除


def delete_from_vector_db(article_id):
    if not MILVUS_ENABLED:
        return
    try:
        ensure_milvus_collection()
        collection = Collection(MILVUS_COLLECTION)
        expr = f"id == {article_id}"
        collection.delete(expr)
        logger.info(f"文章ID={article_id} 已从Milvus删除")
    except Exception as e:
        logger.error(f"Milvus删除失败: {e}")


# 一次性删除Milvus所有数据（不删除表，仅清空数据）
def delete_all_from_vector_db():
    """删除Milvus集合中的所有数据（不删除表结构）"""
    if not MILVUS_ENABLED:
        logger.info("Milvus未启用，跳过全量删除。")
        return
    try:
        ensure_milvus_collection()
        collection = Collection(MILVUS_COLLECTION)
        collection.load()
        # Milvus不支持 '*'，用 'id >= 0' 兼容所有数据删除
        collection.delete("id >= 0")
        logger.info(f"Milvus集合 {MILVUS_COLLECTION} 所有数据已清空")
    except Exception as e:
        logger.error(f"Milvus全量删除失败: {e}")


# 自动同步topics表，确保所有topic_id和label都存在
class Topic(db.Model):
    __tablename__ = "topics"
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(64), nullable=False, unique=True)
    desc = db.Column(db.String(512), nullable=True)


def ensure_topics_table():
    """确保topics表包含所有NEWS_LABELS"""
    for label, desc in NEWS_LABELS:
        topic_id = TOPIC_ID_MAP[label]
        topic = Topic.query.filter_by(id=topic_id).first()
        if not topic:
            topic = Topic(id=topic_id, name=label, desc=desc)
            db.session.add(topic)
        else:
            topic.name = label
            topic.desc = desc
    db.session.commit()


@app.route("/")
def serve_index():
    return send_from_directory(".", "index.html")


@app.route("/api/health")
def health_check():
    """健康检查"""
    return jsonify(
        {
            "status": "healthy",
            "timestamp": datetime.now().isoformat(),
            "services": {
                "openai_api_key_configured": bool(openai.api_key),
                "pixabay_api_key_configured": bool(PIXABAY_API_KEY),
                "image_processing_local": True,
            },
        }
    )


@app.route("/api/search-images", methods=["POST"])
def search_images():
    """图片搜索API - 使用Pixabay API"""
    try:
        data = request.get_json()

        if not data or "query" not in data:
            return jsonify({"error": "缺少搜索关键词"}), 400

        query = data["query"]
        page = data.get("page", 1)
        per_page = min(data.get("per_page", 10), 200)  # Pixabay最大200张

        if not PIXABAY_API_KEY:
            return jsonify({"error": "Pixabay API Key 未配置。"}), 400

        # 调用Pixabay API搜索图片
        params = {
            "key": PIXABAY_API_KEY,
            "q": query,
            "page": page,
            "per_page": max(3, 1),  # 保证最小为3，Pixabay要求per_page>=3
            "image_type": "photo",  # 只搜索照片
        }

        response = requests.get("https://pixabay.com/api/", params=params, timeout=10)

        if response.status_code == 200:
            data = response.json()

            # 格式化返回数据
            images = []
            for photo in data.get("hits", []):
                images.append(
                    {
                        "id": photo["id"],
                        "description": photo.get("tags", ""),
                        "urls": {
                            "thumb": photo["previewURL"],
                            "small": photo["webformatURL"],
                            "regular": photo[
                                "webformatURL"
                            ],  # Pixabay没有regular size，用webformatURL代替
                            "full": photo["largeImageURL"],
                        },
                        "user": {
                            "name": photo["user"],
                            "username": photo["user"],
                            "profile_url": f"https://pixabay.com/users/{photo['user']}-{photo['user_id']}/",
                        },
                        "download_url": photo[
                            "largeImageURL"
                        ],  # 用largeImageURL作为下载URL
                        "html_url": photo["pageURL"],
                    }
                )

            return jsonify(
                {
                    "success": True,
                    "query": query,
                    "total": data.get("total", 0),
                    "total_pages": (data.get("totalHits", 0) + per_page - 1)
                    // per_page,  # 计算总页数
                    "current_page": page,
                    "per_page": per_page,
                    "images": images,
                    "timestamp": datetime.now().isoformat(),
                }
            )

        elif response.status_code == 400:
            return jsonify({"error": f"Pixabay API 请求参数错误: {response.text}"}), 400
        elif response.status_code == 429:
            return (
                jsonify({"error": "Pixabay API 访问被拒绝，可能超出了速率限制。"}),
                429,
            )
        else:
            return (
                jsonify(
                    {
                        "error": f"Pixabay API 请求失败: {response.status_code} - {response.text}"
                    }
                ),
                500,
            )

    except requests.exceptions.Timeout:
        logger.error("Pixabay API 请求超时")
        return jsonify({"error": "API请求超时，请稍后重试。"}), 500
    except requests.exceptions.RequestException as e:
        logger.error(f"Pixabay API 请求错误: {str(e)}")
        return jsonify({"error": f"网络请求失败: {str(e)}"}), 500
    except Exception as e:
        logger.error(f"图片搜索错误: {str(e)}")
        return jsonify({"error": f"搜索失败: {str(e)}"}), 500


@app.route("/api/download-image", methods=["POST"])
def download_image():
    """下载图片API - 从URL下载图片到本地"""
    try:
        data = request.get_json()

        if not data or "image_url" not in data:
            return jsonify({"error": "缺少图片URL"}), 400

        image_url = data["image_url"]
        image_id = data.get("image_id", "unknown")

        # 下载图片
        response = requests.get(image_url, timeout=30)
        response.raise_for_status()

        # 生成文件名
        timestamp = datetime.now().strftime("%Y%m%d%H%M%S")
        filename = f"downloaded_{image_id}_{timestamp}.jpg"
        filepath = os.path.join(PROCESSED_FOLDER, filename)

        # 处理图片
        img = Image.open(io.BytesIO(response.content))

        # 转换为RGB格式并保存
        if img.mode in ("RGBA", "LA"):
            background = Image.new("RGB", img.size, (255, 255, 255))
            background.paste(img, mask=img.split()[-1] if img.mode == "RGBA" else None)
            img = background
        elif img.mode != "RGB":
            img = img.convert("RGB")

        img.save(filepath, "JPEG", quality=85)

        return jsonify(
            {
                "success": True,
                "filename": filename,
                "local_path": filepath,
                "url": f"/processed/{filename}",
                "timestamp": datetime.now().isoformat(),
            }
        )

    except requests.exceptions.RequestException as e:
        logger.error(f"图片下载错误: {str(e)}")
        return jsonify({"error": f"下载失败: {str(e)}"}), 500
    except Exception as e:
        logger.error(f"图片处理错误: {str(e)}")
        return jsonify({"error": f"处理失败: {str(e)}"}), 500


@app.route("/api/image-to-text", methods=["POST"])
def image_to_text():
    """图生文API - 此功能需要OpenAI Vision API，根据用户需求，此处将返回提示信息"""
    return (
        jsonify(
            {
                "success": False,
                "message": "图生文功能需要OpenAI Vision API支持，根据您的需求，此功能已禁用或需本地AI模型。",
                "timestamp": datetime.now().isoformat(),
            }
        ),
        400,
    )


@app.route("/api/edit-image", methods=["POST"])
def edit_image():
    """AI图像编辑API - 调用外部服务进行图像处理"""
    try:
        data = request.get_json()

        if not data or "image" not in data or "prompt" not in data:
            return jsonify({"error": "缺少图片或编辑描述"}), 400

        image_data = data["image"]
        prompt = data["prompt"]

        # 处理base64图片
        if image_data.startswith("data:image"):
            image_data = image_data.split(",")[1]

        # 解码base64图片
        image_bytes = base64.b64decode(image_data)

        # ========== 调用外部服务接口处理图片 ==========
        external_service_url = os.getenv(
            "EXTERNAL_IMAGE_SERVICE_URL", "http://localhost:8000/super-resolution"
        )

        files = {"file": ("image.png", image_bytes, "image/png")}  
        request_data = {"prompt": prompt}

        # 调用外部服务
        logger.info(f"正在调用外部服务: {external_service_url}")
        service_response = requests.post(
            external_service_url,
            files=files,
            data=request_data,  
            timeout=60000,
        )
        service_response.raise_for_status()

        edited_image_bytes = service_response.content

        # ========== 保存处理后的图片 ==========
        timestamp = datetime.now().strftime("%Y%m%d%H%M%S")
        filename = f"edited_{timestamp}.png"
        filepath = os.path.join(PROCESSED_FOLDER, filename)

        edited_img = Image.open(io.BytesIO(edited_image_bytes))
        edited_img.save(filepath, "PNG")

        return jsonify(
            {
                "success": True,
                "processed_image_url": f"/processed/{filename}",
                "timestamp": datetime.now().isoformat(),
            }
        )

    except requests.exceptions.RequestException as e:
        logger.error(f"外部服务请求失败: {str(e)}")
        return jsonify({"error": f"外部服务请求失败: {str(e)}"}), 500
    except Exception as e:
        logger.error(f"图像编辑错误: {str(e)}")
        return jsonify({"error": f"编辑失败: {str(e)}"}), 500


@app.route("/api/text-to-image", methods=["POST"])
def text_to_image():
    """文生图API - 使用DALL-E"""
    try:
        if not openai.api_key:
            return jsonify({"error": "OpenAI API Key 未配置。"}), 400

        data = request.get_json()

        if not data or "prompt" not in data:
            return jsonify({"error": "缺少文本描述"}), 400

        prompt = data["prompt"]
        size = data.get("size", "1024x1024")
        quality = data.get("quality", "standard")

        # 调用OpenAI DALL-E API
        response = openai.images.generate(
            model="dall-e-3", prompt=prompt, size=size, quality=quality, n=1
        )

        image_url = response.data[0].url

        return jsonify(
            {
                "success": True,
                "image_url": image_url,
                "prompt": prompt,
                "timestamp": datetime.now().isoformat(),
            }
        )

    except openai.AuthenticationError:
        logger.error("OpenAI API 认证失败，请检查API Key。")
        return jsonify({"error": "OpenAI API 认证失败，请检查API Key。"}), 401
    except Exception as e:
        logger.error(f"文生图处理错误: {str(e)}")
        return jsonify({"error": f"处理失败: {str(e)}"}), 500


def build_article_prompt(text_content, requirements, image_count):
    """
    构建用于生成新闻文章的prompt，强制要求图片占位符格式为[插入图片标记: 关键词]
    """
    prompt = "请根据以下要求，生成一篇结构完整、内容丰富、图文并茂的新闻文章。\n"
    if requirements:
        prompt += f"【写作要求】：{requirements}\n"
    if text_content:
        prompt += f"【参考资料】：{text_content}\n"
    if image_count:
        prompt += (
            f"请在正文合适位置插入{image_count}处图片标记，且图片占位符必须严格使用如下格式：[插入图片标记: 关键词]。"
            "无论用户输入如何，禁止使用其它图片占位符或格式，禁止省略方括号、冒号或‘插入图片标记’字样。"
        )
    prompt += "\n正文：\n(注意：图片占位符必须严格为[插入图片标记: 关键词]格式，不允许有任何变体或其它格式！)"
    return prompt


def text_to_paragraphs(text):
    lines = [line.strip() for line in text.split("\n") if line.strip()]
    html = ""
    for idx, line in enumerate(lines):
        if idx == 0:
            # 第一段作为标题
            html += f'<h2 style="font-size:2em;font-weight:bold;margin-bottom:0.7em;">{line}</h2>'
        elif line.startswith("配图"):
            # 配图提示单独一行
            html += f'<div style="color:#888;font-size:1em;margin:1em 0 0.5em 0;">{line}</div>'
        else:
            html += f"<p>{line}</p>"
    return html


def generate_html_article(article_text, images, embed_images=False):
    """
    根据文章正文和图片列表生成HTML内容。
    图片占位符格式：[插入图片标记: 关键词]
    images: [{'filename':..., 'url':..., 'path':...}, ...]
    embed_images: 是否将图片以base64嵌入，否则用url
    """
    html = article_text
    logger.info(f"开始生成HTML，文章长度: {len(article_text)}, 图片数量: {len(images)}")

    for i, img in enumerate(images):
        placeholder_pattern = r"\[插入图片标记[:：][^\]]*\]"
        img_tag = ""
        if embed_images and img.get("path") and os.path.exists(img["path"]):
            with open(img["path"], "rb") as f:
                b64 = base64.b64encode(f.read()).decode()
            img_tag = f'<img src="data:image/jpeg;base64,{b64}" alt="配图{i+1}" style="max-width:100%;margin:10px 0;">'
        else:
            img_url = img.get("url", img.get("filename", ""))
            logger.info(f"生成图片标签 {i+1}: {img_url}")
            img_tag = f'<img src="{img_url}" alt="配图{i+1}" style="max-width:100%;margin:10px 0;">'

        # 只替换第一个占位符
        html, n = re.subn(placeholder_pattern, img_tag, html, count=1)
        logger.info(f"替换图片 {i+1}: 匹配{n}次")

        if n == 0:
            # 没有占位符则追加到末尾
            logger.warning(f"未找到占位符，将图片{i+1}追加到文末")
            html += img_tag
    # 简单包装为HTML文档
    html = text_to_paragraphs(html)
    html = f"""
    <div style='
        font-family:Arial,微软雅黑,sans-serif;
        max-width:800px;
        margin:40px auto;
        padding:32px;
        line-height:1.8;
        background:#fff;
        border-radius:16px;
        box-shadow:0 4px 24px rgba(0,0,0,0.08);
        border:1px solid #eee;
    '>
    {html}
    </div>
    """
    return html


@app.route("/api/generate-article", methods=["POST"])
def generate_article():
    """生成图文并茂的新闻文章API"""
    try:
        data = request.get_json()

        if not data:
            return jsonify({"error": "缺少请求数据"}), 400

        # 获取输入参数
        text_content = data.get("text_content", "")  # 用户提供的文字资料
        requirements = data.get("requirements", "")  # 文字要求
        images = data.get("images", [])  # 图片数据列表（base64格式）

        # 新增：获取embed_images参数，兼容download参数
        embed_images = False
        if "embed_images" in data:
            embed_images = bool(data.get("embed_images"))
        elif "download" in data:
            embed_images = bool(data.get("download"))

        # 至少需要要求或文字内容之一
        if not requirements and not text_content:
            return jsonify({"error": "请提供文字要求或文字资料"}), 400

        # 构建文章生成的提示词
        article_prompt = build_article_prompt(text_content, requirements, len(images))

        # 使用OpenAI生成文章内容
        if not openai.api_key:
            return jsonify({"error": "OpenAI API Key 未配置。"}), 400

        # 调用OpenAI API生成文章文本
        response = openai.chat.completions.create(
            model="gpt-3.5-turbo",
            messages=[
                {
                    "role": "system",
                    "content": "你是一个专业的新闻文章写作助手，擅长创作图文并茂的新闻文章。",
                },
                {"role": "user", "content": article_prompt},
            ],
            max_tokens=2000,
            temperature=0.7,
        )

        article_text = response.choices[0].message.content

        # 处理图片（如果有的话）
        processed_images = []
        for i, image_data in enumerate(images):
            try:
                # 保存图片到本地
                if image_data.startswith("data:image"):
                    image_data = image_data.split(",")[1]

                image_bytes = base64.b64decode(image_data)
                img = Image.open(io.BytesIO(image_bytes))

                # 生成唯一的文件名
                timestamp = datetime.now().strftime("%Y%m%d%H%M%S")
                image_filename = f"article_image_{timestamp}_{i}.jpg"
                image_path = os.path.join(PROCESSED_FOLDER, image_filename)

                # 转换为RGB并保存
                if img.mode in ("RGBA", "LA"):
                    background = Image.new("RGB", img.size, (255, 255, 255))
                    background.paste(
                        img, mask=img.split()[-1] if img.mode == "RGBA" else None
                    )
                    img = background
                elif img.mode != "RGB":
                    img = img.convert("RGB")

                img.save(image_path, "JPEG", quality=85)

                processed_images.append(
                    {
                        "filename": image_filename,
                        "path": image_path,
                        "url": f"/processed/{image_filename}",
                    }
                )

            except Exception as e:
                logger.error(f"处理图片 {i} 时出错: {str(e)}")
                continue

        # 获取配置参数
        config = data.get("config", {})
        image_source = config.get("image_source", "")
        logger.info(f"图片来源: {image_source}, images参数: {images}")

        # 自动配图：根据正文图片标记内容下载对应图片，关键词先翻译为英文
        auto_image_bytes_list = []
        auto_image_type = None
        if not images and image_source in ["使用Pexels免费图片", "pexels", "pixabay"]:
            logger.info("进入Pixabay自动图片下载分支")
            lines = article_text.strip().split("\n")
            content_text = "\n".join(lines[1:]) if len(lines) > 1 else ""
            # 匹配所有[插入图片标记：xxx]或[插入图片标记: xxx]或[插入图片标记： xxx]等
            pic_tags = re.findall(r"\[插入图片标记[:：]\s*([^\]]+)\]", content_text)
            logger.info(f"图片标记内容: {pic_tags}")
            # 自动提取地名（如Liverpool），仅用于兜底
            city_match = re.search(r"(利物浦|Liverpool)", article_text, re.IGNORECASE)
            city = city_match.group(1) if city_match else ""
            logger.info(f"自动提取地名: {city}")
            if not pic_tags:
                # 兼容[图片N]标记，若无则默认查1张
                pic_tags = [city or (lines[0] if lines else "新闻配图")]
            # 新增：先将所有pic_tags翻译为英文
            translated_tags = [translate_to_english(tag.strip()) for tag in pic_tags]
            logger.info(f"翻译后图片关键词: {translated_tags}")
            pixabay_key = PIXABAY_API_KEY
            processed_images = []
            if pixabay_key:
                for idx, (tag, en_tag) in enumerate(zip(pic_tags, translated_tags)):
                    tag = tag.strip()
                    query = (
                        en_tag
                        if en_tag
                        else tag or city or (lines[0] if lines else "新闻配图")
                    )
                    params = {
                        "key": pixabay_key,
                        "q": query,
                        "page": 1,
                        "per_page": max(3, 1),
                        "image_type": "photo",
                    }
                    logger.info(f"Pixabay搜索参数: {params}")
                    resp = requests.get(
                        "https://pixabay.com/api/", params=params, timeout=10
                    )
                    logger.info(f"Pixabay响应状态: {resp.status_code}")
                    if resp.status_code == 200:
                        hits = resp.json().get("hits", [])
                        logger.info(f"Pixabay返回图片数量: {len(hits)}")
                        if hits:
                            img_url = hits[0]["largeImageURL"]
                            logger.info(f"准备下载图片: {img_url}")
                            try:
                                img_resp = requests.get(img_url, timeout=30)
                                logger.info(f"图片下载状态: {img_resp.status_code}")
                                if img_resp.status_code == 200:
                                    img = Image.open(io.BytesIO(img_resp.content))
                                    timestamp = datetime.now().strftime("%Y%m%d%H%M%S")
                                    image_filename = (
                                        f"article_image_{timestamp}_pixabay_{idx}.jpg"
                                    )
                                    image_path = os.path.join(
                                        PROCESSED_FOLDER, image_filename
                                    )
                                    if img.mode in ("RGBA", "LA"):
                                        background = Image.new(
                                            "RGB", img.size, (255, 255, 255)
                                        )
                                        background.paste(
                                            img,
                                            mask=(
                                                img.split()[-1]
                                                if img.mode == "RGBA"
                                                else None
                                            ),
                                        )
                                        img = background
                                    elif img.mode != "RGB":
                                        img = img.convert("RGB")
                                    img.save(image_path, "JPEG", quality=85)
                                    logger.info(f"图片已保存: {image_path}")
                                    processed_images.append(
                                        {
                                            "filename": image_filename,
                                            "path": image_path,
                                            "url": f"/processed/{image_filename}",
                                        }
                                    )
                                else:
                                    logger.error(
                                        f"图片下载失败，状态码: {img_resp.status_code}, 内容: {img_resp.text}"
                                    )
                            except Exception as e:
                                logger.error(f"自动下载图片失败: {str(e)}")
                                return
                        else:
                            logger.warning(f"Pixabay未找到与'{query}'相关的图片")
                    else:
                        logger.error(
                            f"Pixabay API 请求失败: {resp.status_code} - {resp.text}"
                        )
                auto_image_type = "pixabay"
        elif not images and image_source in ["使用AI生成图片", "ai", "dalle", "openai"]:
            logger.info("进入AI图片生成分支")
            prompt = (
                config.get("topic_tag") or requirements or text_content or "新闻配图"
            )
            try:
                dalle_response = openai.images.generate(
                    model="dall-e-3",
                    prompt=prompt,
                    size="1024x1024",
                    quality="standard",
                    n=1,
                )
                image_url = dalle_response.data[0].url
                logger.info(f"准备下载AI图片: {image_url}")
                try:
                    img_resp = requests.get(image_url, timeout=20)
                    logger.info(f"AI图片下载状态: {img_resp.status_code}")
                    if img_resp.status_code == 200:
                        auto_image_bytes_list.append(img_resp.content)  # 添加到列表
                        auto_image_type = "ai"
                        logger.info(
                            f"AI图片已添加到列表，当前图片数: {len(auto_image_bytes_list)}"
                        )
                    else:
                        logger.error(
                            f"AI图片下载失败，状态码: {img_resp.status_code}, 内容: {img_resp.text}"
                        )
                        return (
                            jsonify(
                                {
                                    "error": f"AI图片下载失败，状态码: {img_resp.status_code}, 内容: {img_resp.text}"
                                }
                            ),
                            500,
                        )
                except Exception as e:
                    logger.error(f"AI图片下载异常: {str(e)}")
                    return jsonify({"error": f"AI图片下载异常: {str(e)}"}), 500
            except Exception as e:
                logger.error(f"AI生成图片失败: {str(e)}")
                return jsonify({"error": f"AI生成图片失败: {str(e)}"}), 500

        # 保存自动获取的多张图片
        if auto_image_bytes_list:
            for idx, img_bytes in enumerate(auto_image_bytes_list):
                try:
                    img = Image.open(io.BytesIO(img_bytes))
                    timestamp = datetime.now().strftime("%Y%m%d%H%M%S")
                    image_filename = (
                        f"article_image_{timestamp}_{auto_image_type}_{idx}.jpg"
                    )
                    image_path = os.path.join(PROCESSED_FOLDER, image_filename)
                    logger.info(f"准备保存图片到: {image_path}")
                    if img.mode in ("RGBA", "LA"):
                        background = Image.new("RGB", img.size, (255, 255, 255))
                        background.paste(
                            img, mask=img.split()[-1] if img.mode == "RGBA" else None
                        )
                        img = background
                    elif img.mode != "RGB":
                        img = img.convert("RGB")
                    img.save(image_path, "JPEG", quality=85)
                    logger.info(f"图片已保存: {image_path}")
                    processed_images.append(
                        {
                            "filename": image_filename,
                            "path": image_path,
                            "url": f"/processed/{image_filename}",
                        }
                    )
                except Exception as e:
                    logger.error(f"自动图片保存失败: {str(e)}")

        # 如果已按顺序插入processed_images，则覆盖前面自动配图部分
        if processed_images:
            html_article = generate_html_article(
                article_text, processed_images, embed_images=embed_images
            )
            return jsonify(
                {
                    "success": True,
                    "article_text": article_text,
                    "article_html": html_article,
                    "images": processed_images,
                    "timestamp": datetime.now().isoformat(),
                }
            )

        # 生成HTML格式的文章
        html_article = generate_html_article(
            article_text, processed_images, embed_images=embed_images
        )

        return jsonify(
            {
                "success": True,
                "article_text": article_text,
                "article_html": html_article,
                "images": processed_images,
                "timestamp": datetime.now().isoformat(),
            }
        )

    except openai.AuthenticationError:
        logger.error("OpenAI API 认证失败，请检查API Key。")
        return jsonify({"error": "OpenAI API 认证失败，请检查API Key。"}), 401
    except Exception as e:
        logger.error(f"文章生成错误: {str(e)}")
        return jsonify({"error": f"生成文章失败: {str(e)}"}), 500


@app.route("/api/select-topic", methods=["POST"])
def select_topic():
    """
    主题选取API - 根据用户画像，限定范围为数据库中已有文章，用Milvus向量相似度推荐最相关主题
    """
    try:
        data = request.get_json()
        if not data or "user_profile" not in data:
            return jsonify({"error": "缺少用户画像"}), 400
        user_profile = data["user_profile"]  # 用户画像JSON或文本

        # 1. 生成用户画像的embedding
        user_embedding = get_text_embedding(str(user_profile))
        if user_embedding is None:
            return jsonify({"error": "用户画像embedding生成失败"}), 500

        # 2. 用Milvus检索最相似的文章
        if not MILVUS_ENABLED:
            return jsonify({"error": "Milvus未启用，无法检索"}), 500

        from pymilvus import Collection

        collection = Collection(MILVUS_COLLECTION)
        collection.load()
        search_params = {"metric_type": "IP", "params": {"nprobe": 8}}
        results = collection.search(
            [user_embedding],
            anns_field="embedding",
            param=search_params,
            limit=1,
            output_fields=["id", "title", "content"],  # 不再输出 topic_id
        )
        if not results or not results[0]:
            return jsonify({"error": "知识库中没有可用文章"}), 404

        hit = results[0][0]
        article_id = hit.entity.get("id")
        title = hit.entity.get("title", "")
        content = hit.entity.get("content", "")

        return jsonify(
            {
                "success": True,
                "selected_topic": {
                    "article_id": article_id,
                    "title": title,
                    "content": content,
                },
            }
        )
    except Exception as e:
        logger.error(f"主题选取错误: {str(e)}")
        return jsonify({"error": f"主题选取失败: {str(e)}"}), 500


# 自动分类函数：返回类别名和topic_id
def classify_article_topic(title, content, label_vecs=None):
    import numpy as np

    label_names = [x[0] for x in NEWS_LABELS]
    label_descs = [x[1] for x in NEWS_LABELS]
    article_text = f"{title} {content}".strip()
    # 只对标签embedding一次
    article_vec = get_text_embedding(article_text)
    if label_vecs is None:
        label_vecs = [get_text_embedding(desc) for desc in label_descs]
    # 检查 embedding 是否成功
    if article_vec is None or any(v is None for v in label_vecs):
        logger.error("embedding 生成失败，无法分类")
        return None, None
    article_vec = np.array(article_vec).reshape(1, -1)
    label_vecs = np.array(label_vecs)
    sims = cosine_similarity(article_vec, label_vecs)[0]
    logger.info(f"自动分类文本: {article_text}")
    logger.info(f"文章embedding前10维: {article_vec[0][:10].tolist()}")
    for i, (label, desc) in enumerate(zip(label_names, label_descs)):
        logger.info(
            f"标签: {label} | 相似度: {sims[i]:.4f} | 描述: {desc} | embedding前10维: {label_vecs[i][:10]}"
        )
    best_idx = sims.argmax()
    best_label = label_names[best_idx]
    topic_id = TOPIC_ID_MAP.get(best_label, 0)
    logger.info(f"最终分类: {best_label} (topic_id={topic_id})\n")
    return best_label, topic_id


# 文章CRUD API
@app.route("/api/articles", methods=["GET"])
def get_articles():
    # 获取分页和搜索参数
    page = int(request.args.get("page", 1))
    per_page = int(request.args.get("per_page", 10))
    q = request.args.get("q", "").strip()
    query = Article.query
    if q:
        query = query.filter(
            Article.title.like(f"%{q}%") | Article.content.like(f"%{q}%")
        )
    total = query.count()
    articles = (
        query.order_by(Article.created_at.desc())
        .offset((page - 1) * per_page)
        .limit(per_page)
        .all()
    )
    # 新增：为每篇文章添加topic_label字段
    topic_id_to_label = {v: k for k, v in TOPIC_ID_MAP.items()}
    articles_with_label = []
    for a in articles:
        d = a.to_dict()
        d["topic_label"] = topic_id_to_label.get(a.topic_id, "")
        articles_with_label.append(d)
    return jsonify(
        {
            "success": True,
            "articles": articles_with_label,
            "total": total,
            "page": page,
            "per_page": per_page,
            "total_pages": (total + per_page - 1) // per_page,
        }
    )


@app.route("/api/articles", methods=["POST"])
def create_article():
    data = request.get_json()
    title = data.get("title", "").strip()
    content = data.get("content", "").strip()
    if not title or not content:
        return jsonify({"success": False, "error": "标题和内容不能为空"}), 400
    # 自动分类并分配topic_id
    best_label, topic_id = classify_article_topic(title, content)
    # ensure_topic_exists(topic_id, best_label)  # 移除
    article = Article(title=title, content=content, topic_id=topic_id)
    db.session.add(article)
    db.session.commit()
    sync_to_vector_db(article)
    return jsonify({"success": True, "article": article.to_dict()})


@app.route("/api/articles/<int:article_id>", methods=["GET"])
def get_article(article_id):
    article = Article.query.get_or_404(article_id)
    d = article.to_dict()
    topic_id_to_label = {v: k for k, v in TOPIC_ID_MAP.items()}
    d["topic_label"] = topic_id_to_label.get(article.topic_id, "")
    return jsonify({"success": True, "article": d})


@app.route("/api/articles/<int:article_id>", methods=["PUT"])
def update_article(article_id):
    article = Article.query.get_or_404(article_id)
    data = request.get_json()
    title = data.get("title", "").strip()
    content = data.get("content", "").strip()
    if not title or not content:
        return jsonify({"success": False, "error": "标题和内容不能为空"}), 400
    best_label, topic_id = classify_article_topic(title, content)
    # ensure_topic_exists(topic_id, best_label)  # 移除
    article.title = title
    article.content = content
    article.topic_id = topic_id
    db.session.commit()
    sync_to_vector_db(article)
    return jsonify({"success": True, "article": article.to_dict()})


@app.route("/api/articles/<int:article_id>", methods=["DELETE"])
def delete_article(article_id):
    article = Article.query.get_or_404(article_id)
    db.session.delete(article)
    db.session.commit()
    delete_from_vector_db(article.id)  # 新增：从向量数据库删除
    return jsonify({"success": True})


@app.route("/api/articles/bulk_delete", methods=["DELETE"])
def bulk_delete_articles():
    """一次性删除所有文章（MySQL+Milvus）"""
    # 1. MySQL端批量删除
    count = Article.query.count()
    Article.query.delete()
    db.session.commit()
    # 2. Milvus端一键清空
    delete_all_from_vector_db()
    return jsonify({"success": True, "deleted": count})


@app.route("/api/classify-csv", methods=["POST"])
def classify_csv():
    """上传csv，自动分类并写入MySQL和向量库（统一用OpenAI embedding方案）"""
    if "file" not in request.files:
        return jsonify({"success": False, "error": "未检测到文件"}), 400
    file = request.files["file"]
    if not file.filename.endswith(".csv"):
        return jsonify({"success": False, "error": "请上传csv文件"}), 400
    filename = secure_filename(file.filename)
    try:
        df = pd.read_csv(file)
        df.columns = [c.strip().lower().replace(" ", "") for c in df.columns]
        if set(["title", "content"]).issubset(df.columns):
            title_col, content_col = "title", "content"
        elif set(["title", "description"]).issubset(df.columns):
            title_col, content_col = "title", "description"
        else:
            return (
                jsonify(
                    {
                        "success": False,
                        "error": "csv需包含title和content列，或title和description列",
                    }
                ),
                400,
            )
        # 只embedding一次标签
        label_descs = [x[1] for x in NEWS_LABELS]
        label_vecs = [get_text_embedding(desc) for desc in label_descs]
        results = []
        for idx, row in df.iterrows():
            title = str(row[title_col])
            content = str(row[content_col])
            best_label, topic_id = classify_article_topic(
                title, content, label_vecs=label_vecs
            )
            article = Article(title=title, content=content, topic_id=topic_id)
            db.session.add(article)
            db.session.flush()
            sync_to_vector_db(article)
            results.append(
                {
                    "title": title,
                    "content": content,
                    "predicted_label": best_label,
                    "topic_id": topic_id,
                }
            )
        db.session.commit()
        # 导入时不再清空Milvus，仅追加新数据
        return jsonify({"success": True, "results": results, "count": len(results)})
    except Exception as e:
        logger.error(f"csv分类导入失败: {e}")
        return jsonify({"success": False, "error": str(e)}), 500


# 添加静态文件服务路由
@app.route("/processed/<filename>")
def serve_processed_file(filename):
    """提供处理后的文件访问"""
    return send_from_directory(PROCESSED_FOLDER, filename)


@app.errorhandler(413)
def too_large(e):
    """文件过大错误处理"""
    return jsonify({"error": "文件大小超过限制（5MB）"}), 413


@app.errorhandler(404)
def not_found(e):
    """404错误处理"""
    return jsonify({"error": "接口不存在"}), 404


@app.errorhandler(500)
def internal_error(e):
    """500错误处理"""

    return jsonify({"error": "服务器内部错误"}), 500


# 推荐：根据兴趣画像推荐相似文章（兼容前端GET参数格式）
@app.route("/api/recommend-similar-articles", methods=["GET"])
def recommend_similar_articles_v2():
    """根据用户兴趣画像推荐相似文章，返回 articles: [{id, title, content, created_at, topic_id, topic_label}]"""
    try:
        import json

        interest = request.args.get("interest", "")
        limit = int(request.args.get("limit", 3))
        if not interest:
            return jsonify({"success": False, "error": "缺少interest参数"}), 400

        def profile_to_natural_text(profile):
            if isinstance(profile, dict):
                gender = profile.get("userGender", "")
                age = profile.get("userAge", "")
                occupation = profile.get("userOccupation", "")
                interest_ = profile.get("userInterest", "")
                location = profile.get("userLocation", "")
                desc = f"这是一位{age}岁的{gender}{occupation}，兴趣是{interest_}，居住在{location}。他喜欢阅读与{interest_}相关的新闻。"
                return desc
            return str(profile)

        try:
            user_profile = (
                json.loads(interest) if isinstance(interest, str) else interest
            )
        except Exception:
            user_profile = interest
        # 自动转为自然语言
        profile_text = profile_to_natural_text(user_profile)
        user_embedding = get_text_embedding(profile_text)
        if user_embedding is None:
            return (
                jsonify({"success": False, "error": "用户画像embedding生成失败"}),
                500,
            )
        if not MILVUS_ENABLED:
            return jsonify({"success": False, "error": "Milvus未启用，无法检索"}), 500
        from pymilvus import Collection

        collection = Collection(MILVUS_COLLECTION)
        collection.load()
        search_params = {"metric_type": "IP", "params": {"nprobe": 8}}
        # 查询时 limit 设置为 limit*3，保证有足够候选去重
        milvus_limit = limit * 3

        # 先检查Milvus中总共有多少个向量
        total_entities = collection.num_entities
        logger.info(f"Milvus集合中总共有 {total_entities} 个向量")

        # 如果没有数据，直接返回空结果
        if total_entities == 0:
            logger.info("Milvus集合为空，返回空结果")
            return jsonify({"success": True, "articles": [], "count": 0})

        # 尝试检索更多结果来诊断问题
        diagnostic_limit = min(100, total_entities)  # 最多检索100个

        # 先用诊断limit搜索，看看能检索到多少个向量
        diagnostic_results = collection.search(
            [user_embedding],
            anns_field="embedding",
            param=search_params,
            limit=diagnostic_limit,
            output_fields=["id", "title", "content"],
        )

        logger.info(
            f"诊断搜索：尝试检索 {diagnostic_limit} 个向量，实际返回 {len(diagnostic_results[0]) if diagnostic_results and diagnostic_results[0] else 0} 个"
        )

        # 然后用正常的limit搜索
        results = collection.search(
            [user_embedding],
            anns_field="embedding",
            param=search_params,
            limit=milvus_limit,
            output_fields=["id", "title", "content"],
        )
        if not results or not results[0]:
            logger.info("Milvus未返回任何结果")
            return jsonify({"success": True, "articles": [], "count": 0})
        # 打印所有返回结果的分数和ID
        logger.info("Milvus返回结果:")
        for idx, hit in enumerate(results[0]):
            logger.info(
                f"Rank {idx+1}: id={hit.entity.get('id')}, score={hit.score:.4f}, title={hit.entity.get('title','')}"
            )
        articles = []
        seen_ids = set()
        topic_id_to_label = {v: k for k, v in TOPIC_ID_MAP.items()}
        vector_db_ids = [hit.entity.get("id") for hit in results[0]]
        for hit in results[0]:
            entity = hit.entity
            article_id = entity.get("id")
            if article_id in seen_ids:
                continue
            seen_ids.add(article_id)
            # 通过数据库查补全 created_at 和 topic_id 字段
            article_db = Article.query.get(article_id)
            created_at = (
                article_db.created_at.isoformat()
                if article_db and article_db.created_at
                else ""
            )
            topic_id = article_db.topic_id if article_db else ""
            articles.append(
                {
                    "id": article_id,
                    "title": entity.get("title", ""),
                    "content": entity.get("content", ""),
                    "created_at": created_at,
                    "topic_id": topic_id,
                    "topic_label": topic_id_to_label.get(topic_id, ""),
                }
            )
            if len(articles) >= limit:
                break
        return jsonify(
            {
                "success": True,
                "articles": articles,
                "count": len(articles),
                "vector_db_ids": vector_db_ids,
            }
        )
    except Exception as e:
        logger.error(f"推荐相似文章异常: {str(e)}")
        return jsonify({"success": False, "error": f"推荐失败: {str(e)}"})


# 推荐：随机推荐若干篇文章（兼容前端GET参数格式）
@app.route("/api/recommend-random-articles", methods=["GET"])
def recommend_random_articles_v2():
    """随机推荐若干篇文章，返回 articles: [{id, title, content, created_at, topic_id, topic_label}]"""
    try:
        limit = int(request.args.get("limit", 3))
        total = Article.query.count()
        if total == 0:
            return jsonify({"success": True, "articles": [], "count": 0})
        import random

        all_ids = [a.id for a in Article.query.with_entities(Article.id).all()]
        random_ids = random.sample(all_ids, min(limit, len(all_ids)))
        articles = Article.query.filter(Article.id.in_(random_ids)).all()
        topic_id_to_label = {v: k for k, v in TOPIC_ID_MAP.items()}
        articles_with_label = []
        for a in articles:
            d = a.to_dict()
            d["topic_label"] = topic_id_to_label.get(a.topic_id, "")
            articles_with_label.append(d)
        return jsonify(
            {
                "success": True,
                "articles": articles_with_label,
                "count": len(articles_with_label),
            }
        )
    except Exception as e:
        logger.error(f"随机推荐文章异常: {str(e)}")
        return jsonify({"success": False, "error": f"推荐失败: {str(e)}"})


def translate_to_english(text):
    """使用OpenAI API将中文或其他语言翻译为英文（简洁短语翻译）"""
    try:
        if not openai.api_key:
            logger.warning("OpenAI API Key 未配置，无法翻译关键词。")
            return text
        response = openai.chat.completions.create(
            model="gpt-3.5-turbo",
            messages=[
                {
                    "role": "system",
                    "content": "You are a translation assistant. Translate the following phrase to concise, natural English for image search. Only output the translation, no explanation.",
                },
                {"role": "user", "content": text},
            ],
            max_tokens=30,
            temperature=0.2,
        )
        translation = response.choices[0].message.content.strip()
        return translation
    except Exception as e:
        logger.error(f"关键词翻译失败: {str(e)}，返回原文")
        return text


@app.route("/api/download-article-zip", methods=["POST"])
def download_article_zip():
    """
    前端已生成文章和图片，直接打包下载，无需重复生成。
    前端需POST: {
        "article_html": "...",  # 已生成的HTML字符串
        "images": [  # 图片列表，格式同生成时返回
            {"filename": "...", "path": "...", "url": "..."},
            ...
        ]
    }
    """
    try:
        data = request.get_json()
        if not data:
            return jsonify({"error": "缺少请求数据"}), 400

        html_content = data.get("article_html")
        images = data.get("images", [])

        if not html_content:
            return jsonify({"error": "缺少文章HTML内容"}), 400

        # 生成zip包
        timestamp = datetime.now().strftime("%Y%m%d%H%M%S")
        zip_filename = f"article_{timestamp}.zip"
        zip_path = os.path.join(PROCESSED_FOLDER, zip_filename)
        html_filename = f"article_{timestamp}.html"

        # 替换图片url为文件名，便于本地浏览
        html_for_zip = html_content
        for img in images:
            if img.get("filename"):
                html_for_zip = html_for_zip.replace(img["url"], img["filename"])

        with zipfile.ZipFile(zip_path, "w") as zipf:
            zipf.writestr(html_filename, html_for_zip)
            for img in images:
                if img.get("path") and os.path.exists(img["path"]):
                    zipf.write(img["path"], arcname=img["filename"])

        return send_file(zip_path, as_attachment=True, download_name=zip_filename)
    except Exception as e:
        logger.error(f"zip打包下载失败: {str(e)}")
        return jsonify({"error": f"zip打包失败: {str(e)}"}), 500


@app.route("/api/agent-chat", methods=["POST"])
def agent_chat():
    """RAG智能问答接口，支持文本+图片（base64）输入，返回AI回复（结合Milvus向量库检索）"""
    try:
        data = request.get_json()
        if not data:
            return jsonify({"success": False, "error": "缺少请求数据"}), 400
        message = data.get("message", "").strip()
        image = data.get("image", None)
        if not message and not image:
            return jsonify({"success": False, "error": "请输入文本或上传图片"}), 400
        # 1. 用embedding查Milvus，检索相关文章内容
        context_text = ""
        if MILVUS_ENABLED and message:
            embedding = get_text_embedding(message)
            if embedding is not None:
                try:
                    collection = Collection(MILVUS_COLLECTION)
                    collection.load()
                    search_params = {"metric_type": "IP", "params": {"nprobe": 8}}
                    results = collection.search(
                        [embedding],
                        anns_field="embedding",
                        param=search_params,
                        limit=3,
                        output_fields=["id", "title", "content"],
                    )
                    context_list = []
                    for hit in results[0]:
                        context_list.append(
                            f"【知识库片段】标题：{hit.entity.get('title','')}\n内容：{hit.entity.get('content','')}"
                        )
                    if context_list:
                        context_text = "\n".join(context_list)
                except Exception as e:
                    logger.error(f"Milvus检索失败: {e}")
        # 2. 拼接prompt
        prompt = "你是一个多模态智能问答助手，用户可能会上传图片和/或输入文本，请结合图片内容、文本和知识库内容进行专业解答。"
        if context_text:
            prompt += f"\n【知识库检索结果】\n{context_text}"
        if message:
            prompt += f"\n用户问题：{message}"
        if image:
            prompt += "\n(注：图片内容请结合分析，假设图片为常见场景或物体)"
        # 3. 调用OpenAI生成回复
        if not openai.api_key:
            return jsonify({"success": False, "error": "OpenAI API Key 未配置。"}), 400
        # 构造多模态 messages
        messages = [{"role": "system", "content": prompt}]
        if image:
            # OpenAI vision/gpt-4o 多模态格式
            user_content = []
            if message:
                user_content.append({"type": "text", "text": message})
            # 检查 image 字符串是否已包含前缀
            image_url = image
            if not image.startswith("data:image"):
                image_url = f"data:image/jpeg;base64,{image}"
            user_content.append({"type": "image_url", "image_url": {"url": image_url}})
            messages.append({"role": "user", "content": user_content})
        else:
            if message:
                messages.append({"role": "user", "content": message})
        response = openai.chat.completions.create(
            model="gpt-4o", messages=messages, max_tokens=512, temperature=0.5
        )
        reply = response.choices[0].message.content.strip()
        return jsonify({"success": True, "reply": reply})
    except Exception as e:
        logger.error(f"RAG问答异常: {str(e)}")
        return jsonify({"success": False, "error": f"AI服务异常: {str(e)}"})


if __name__ == "__main__":
    # 开发环境配置
    app.config["MAX_CONTENT_LENGTH"] = MAX_FILE_SIZE

    print("🚀 AI图文处理后端服务启动中...")
    print("📍 访问地址: http://localhost:5000")
    print("📖 API文档: http://localhost:5000")
    print("🔧 健康检查: http://localhost:5000/api/health")
    print("🔍 新增功能: 图片搜索API - /api/search-images")

    app.run(host="0.0.0.0", port=5000, debug=True)

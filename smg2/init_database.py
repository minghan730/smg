#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
数据库初始化脚本
自动创建所有表并填充初始数据
"""

from app import app, db, Topic, NEWS_LABELS, TOPIC_ID_MAP
from dotenv import load_dotenv

load_dotenv()


def init_database():
    """初始化数据库"""
    print("开始初始化数据库...")

    with app.app_context():
        # 创建所有表
        print("正在创建数据库表...")
        db.create_all()
        print("✅ 数据库表创建成功")

        # 检查topics表是否为空
        if Topic.query.count() == 0:
            print("正在初始化主题分类...")
            for label, desc in NEWS_LABELS:
                topic_id = TOPIC_ID_MAP[label]
                topic = Topic(id=topic_id, name=label, desc=desc)
                db.session.add(topic)

            db.session.commit()
            print(f"✅ 已添加 {len(NEWS_LABELS)} 个主题分类")
        else:
            print(f"ℹ️  主题表已有 {Topic.query.count()} 条记录，跳过初始化")

        # 显示统计信息
        from app import Article

        article_count = Article.query.count()
        topic_count = Topic.query.count()

        print("\n" + "=" * 50)
        print("📊 数据库状态")
        print("=" * 50)
        print(f"主题分类数量: {topic_count}")
        print(f"文章数量: {article_count}")
        print("=" * 50)

        print("\n✅ 数据库初始化完成！")
        print("\n可以通过以下方式添加文章：")
        print("1. Web界面: http://localhost:5000/recommend-tab.html")
        print("2. API: POST /api/articles")
        print("3. CSV导入: POST /api/classify-csv")


if __name__ == "__main__":
    try:
        init_database()
    except Exception as e:
        print(f"\n❌ 初始化失败: {e}")
        print("\n请检查：")
        print("1. MySQL是否已安装并运行")
        print("2. .env文件中的数据库配置是否正确")
        print("3. 数据库 'ai_assistant' 是否已创建")
        print("\n创建数据库命令：")
        print("mysql -u root -p")
        print("CREATE DATABASE ai_assistant CHARACTER SET utf8mb4;")




























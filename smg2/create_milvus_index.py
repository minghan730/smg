from pymilvus import connections, Collection, utility
import os
from dotenv import load_dotenv

load_dotenv()

# 连接Milvus
host = os.getenv("MILVUS_HOST", "localhost")
port = os.getenv("MILVUS_PORT", "19530")

try:
    connections.connect(alias="default", host=host, port=port)
    print(f"✅ 已连接到 Milvus: {host}:{port}")

    # 检查集合是否存在
    collection_name = "articles"
    if utility.has_collection(collection_name):
        collection = Collection(collection_name)

        # 检查是否已有索引
        indexes = collection.indexes
        if len(indexes) > 0:
            print(f"✅ 索引已存在")
            for idx in indexes:
                print(f"   - {idx.field_name}: {idx.params}")
        else:
            # 创建索引
            print("正在创建索引...")
            index_params = {
                "metric_type": "L2",
                "index_type": "IVF_FLAT",
                "params": {"nlist": 128},
            }
            collection.create_index(field_name="embedding", index_params=index_params)
            print("✅ 索引创建成功！")

        # 加载集合到内存
        print("正在加载集合...")
        collection.load()
        print("✅ 集合已加载到内存")

        # 显示统计信息
        print(f"✅ 集合中文档数量: {collection.num_entities}")
    else:
        print(f"ℹ️  集合 '{collection_name}' 不存在（这是正常的，插入数据时会自动创建）")

    connections.disconnect(alias="default")
    print("✅ 完成！")

except Exception as e:
    print(f"❌ 错误: {e}")





























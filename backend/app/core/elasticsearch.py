"""Elasticsearch 客户端封装，连接失败时降级标记。"""
from __future__ import annotations

import logging

from app.core.config import settings

logger = logging.getLogger(__name__)

es_available = False
_es_client = None


def get_es():
    """获取 Elasticsearch 客户端，连接失败返回 None。"""
    global es_available, _es_client
    if es_available and _es_client is not None:
        return _es_client
    try:
        from elasticsearch import Elasticsearch

        hosts = [h.strip() for h in settings.ES_HOSTS.split(",") if h.strip()]
        client = Elasticsearch(hosts, request_timeout=5)
        if not client.ping():
            raise ConnectionError("ES ping 失败")
        _es_client = client
        es_available = True
        logger.info("Elasticsearch 连接成功: %s", settings.ES_HOSTS)
        return client
    except Exception as exc:  # noqa: BLE001
        logger.warning("Elasticsearch 不可用，搜索将降级为 SQL: %s", exc)
        es_available = False
        return None


def is_es_available() -> bool:
    """判断 ES 是否可用。"""
    return es_available


# 商品索引名
PRODUCT_INDEX = "products"

# 商品索引映射
PRODUCT_INDEX_MAPPING = {
    "mappings": {
        "properties": {
            "id": {"type": "integer"},
            "name": {"type": "text", "analyzer": "ik_max_word", "search_analyzer": "ik_smart"},
            "subtitle": {"type": "text"},
            "description": {"type": "text"},
            "brand": {"type": "keyword"},
            "category_id": {"type": "integer"},
            "category_name": {"type": "keyword"},
            "price": {"type": "double"},
            "sales": {"type": "integer"},
            "stock": {"type": "integer"},
            "rating": {"type": "float"},
            "status": {"type": "keyword"},
            "created_at": {"type": "date"},
        }
    }
}

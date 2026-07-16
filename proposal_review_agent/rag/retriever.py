"""RAG 知识库检索器"""

import os
import threading
from chromadb import PersistentClient
from chromadb.utils import embedding_functions
from ..config import (
    CHROMA_PERSIST_DIR,
    EMBEDDING_API_KEY,
    EMBEDDING_BASE_URL,
    EMBEDDING_MODEL,
    RAG_TOP_K,
)


# ===== 全局单例 =====
_singleton_lock = threading.Lock()
_singleton_instance: "Retriever | None" = None


def get_shared_retriever() -> "Retriever":
    """获取全局共享的 Retriever 单例，避免重复创建 PersistentClient 和 embedding 函数"""
    global _singleton_instance
    if _singleton_instance is None:
        with _singleton_lock:
            if _singleton_instance is None:
                _singleton_instance = Retriever()
    return _singleton_instance


class Retriever:
    """向量知识库检索器"""

    COLLECTION_NAME = "proposal_standards"

    def __init__(self):
        self._client = PersistentClient(path=CHROMA_PERSIST_DIR)
        self._ef = None  # 延迟初始化，避免无 API key 时报错
        self._collection = None
        self._init_attempted = False

    def _ensure_ef(self):
        if self._ef is None and not self._init_attempted:
            self._init_attempted = True
            if EMBEDDING_API_KEY:
                self._ef = embedding_functions.OpenAIEmbeddingFunction(
                    api_key=EMBEDDING_API_KEY,
                    api_base=EMBEDDING_BASE_URL,
                    model_name=EMBEDDING_MODEL,
                )

    @property
    def collection(self):
        if self._collection is None:
            self._ensure_ef()
            if self._ef is None:
                return None
            try:
                self._collection = self._client.get_collection(
                    name=self.COLLECTION_NAME,
                    embedding_function=self._ef,
                )
            except Exception:
                return None
        return self._collection

    @property
    def is_ready(self) -> bool:
        return self.collection is not None and self.collection.count() > 0

    def retrieve(self, query: str, top_k: int = RAG_TOP_K) -> str:
        """检索与查询最相关的规范条文"""
        if not self.is_ready:
            return ""

        results = self.collection.query(
            query_texts=[query],
            n_results=top_k,
        )

        documents = results.get("documents", [[]])[0]
        if not documents:
            return ""

        return "\n---\n".join(documents)

    def retrieve_by_dimension(self, dimension: str) -> str:
        """按审核维度检索相关规范"""
        dimension_queries = {
            "structure": "开题报告结构要求 必要章节 组成部分",
            "content": "研究现状 研究意义 研究目标 研究内容 关键问题 技术路线 基本思路",
            "format": "标题规范 数字规范 缩写规范 名词术语 格式要求 章节编号",
            "reference": "参考文献 引用格式 文献数量 外文文献 著录标准",
            "innovation": "创新性 学术价值 技术先进性 应用价值",
            "feasibility": "可行性分析 技术可行性 时间安排 资源条件",
        }
        query = dimension_queries.get(dimension, dimension)
        return self.retrieve(query)

    def retrieve_batch(self, dimensions: list[str], top_k: int = RAG_TOP_K) -> dict[str, str]:
        """批量检索多个维度，一次性 embedding 后查询，减少 API 调用次数

        Returns:
            {dimension: retrieved_text, ...}
        """
        if not self.is_ready or not dimensions:
            return {dim: "" for dim in dimensions}

        dimension_queries = {
            "structure": "开题报告结构要求 必要章节 组成部分",
            "content": "研究现状 研究意义 研究目标 研究内容 关键问题 技术路线 基本思路",
            "format": "标题规范 数字规范 缩写规范 名词术语 格式要求 章节编号",
            "reference": "参考文献 引用格式 文献数量 外文文献 著录标准",
            "innovation": "创新性 学术价值 技术先进性 应用价值",
            "feasibility": "可行性分析 技术可行性 时间安排 资源条件",
        }

        queries = [dimension_queries.get(dim, dim) for dim in dimensions]

        try:
            results = self.collection.query(
                query_texts=queries,
                n_results=top_k,
            )
        except Exception:
            return {dim: "" for dim in dimensions}

        documents = results.get("documents") or [[] for _ in range(len(queries))]
        return {
            dim: "\n---\n".join(docs) if docs else ""
            for dim, docs in zip(dimensions, documents)
        }

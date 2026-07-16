"""RAG 知识库构建器 — 将学校规范文档向量化存入 Chroma"""

import os
from chromadb import PersistentClient
from chromadb.utils import embedding_functions
from ..config import CHROMA_PERSIST_DIR, EMBEDDING_API_KEY, EMBEDDING_BASE_URL, EMBEDDING_MODEL


class KnowledgeBaseBuilder:
    """构建开题报告规范知识库"""

    COLLECTION_NAME = "proposal_standards"

    def __init__(self):
        self._client = PersistentClient(path=CHROMA_PERSIST_DIR)
        self._ef = embedding_functions.OpenAIEmbeddingFunction(
            api_key=EMBEDDING_API_KEY,
            api_base=EMBEDDING_BASE_URL,
            model_name=EMBEDDING_MODEL,
        )

    def build(self, data_dir: str) -> int:
        """从 data_dir 目录下的所有 .txt 文件构建知识库"""
        # 删除已有的 collection 以重建
        try:
            self._client.delete_collection(name=self.COLLECTION_NAME)
        except Exception:
            pass

        collection = self._client.create_collection(
            name=self.COLLECTION_NAME,
            embedding_function=self._ef,
            metadata={"description": "本科毕业论文开题报告审核规范知识库"},
        )

        documents = []
        ids = []
        doc_id = 0

        if not os.path.isdir(data_dir):
            print(f"[知识库] 数据目录不存在: {data_dir}")
            return

        for filename in os.listdir(data_dir):
            if not filename.endswith('.txt'):
                continue
            filepath = os.path.join(data_dir, filename)
            try:
                with open(filepath, 'r', encoding='utf-8') as f:
                    content = f.read()
            except UnicodeDecodeError:
                print(f"[知识库] 跳过非 UTF-8 文件: {filename}")
                continue

            # 将长文档按段落分割为 chunks
            # 标记来源：开题报告要求的 chunk 加优先级标签
            is_requirement = '开题报告总体要求' in filename or 'requirement' in filename.lower()
            prefix = '【开题报告要求】' if is_requirement else '【论文撰写规范】'

            chunks = self._chunk_text(content, max_chars=500)
            for i, chunk in enumerate(chunks):
                if chunk.strip():
                    documents.append(prefix + ' ' + chunk.strip())
                    ids.append(f"doc_{doc_id}")
                    doc_id += 1

        if documents:
            collection.add(
                documents=documents,
                ids=ids,
            )

        print(f"知识库构建完成: 共 {len(documents)} 条知识片段")
        return len(documents)

    def _chunk_text(self, text: str, max_chars: int = 500) -> list[str]:
        """将文本按段落和字数切分"""
        paragraphs = text.split('\n')
        chunks = []
        current_chunk = ""

        for para in paragraphs:
            para = para.strip()
            if not para:
                continue

            # 如果是标题行（以 - 或数字开头），作为独立 chunk
            if para.startswith('-') or para.startswith('（'):
                if current_chunk:
                    chunks.append(current_chunk)
                    current_chunk = ""
                chunks.append(para)
                continue

            if len(current_chunk) + len(para) < max_chars:
                current_chunk += para + '\n'
            else:
                if current_chunk:
                    chunks.append(current_chunk)
                current_chunk = para + '\n'

        if current_chunk:
            chunks.append(current_chunk)

        return chunks

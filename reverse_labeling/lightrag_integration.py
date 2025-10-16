"""
LightRAG integration for document ingestion and retrieval

Supports multiple backends:
- OpenAI API
- Hugging Face Inference API (OpenAI-compatible)
"""
import asyncio
from typing import List, Dict, Any
import numpy as np

from lightrag import LightRAG, QueryParam
from lightrag.llm.openai import openai_complete_if_cache, openai_embed
from lightrag.utils import EmbeddingFunc
from lightrag.kg.shared_storage import initialize_pipeline_status

from config import (
    LIGHTRAG_DIR,
    LLM_MODEL,
    LLM_API_KEY,
    LLM_BASE_URL,
    EMBEDDING_MODEL,
    EMBEDDING_API_KEY,
    EMBEDDING_BASE_URL,
    RAG_TOP_K,
    RAG_CHUNK_TOP_K,
)


class LightRAGManager:
    """Manages LightRAG instance for document ingestion and retrieval"""

    def __init__(self, working_dir: str = None, use_hf_inference: bool = False):
        """
        Initialize LightRAG Manager

        Args:
            working_dir: Directory for RAG storage
            use_hf_inference: Use Hugging Face Inference API instead of OpenAI
        """
        self.working_dir = working_dir or str(LIGHTRAG_DIR)
        self.use_hf_inference = use_hf_inference
        self.rag = None

    async def _llm_model_func(
        self, prompt, system_prompt=None, history_messages=[], **kwargs
    ) -> str:
        """LLM completion function"""
        if self.use_hf_inference:
            from hf_inference_api import hf_llm_model_func

            return await hf_llm_model_func(
                prompt,
                system_prompt=system_prompt,
                history_messages=history_messages,
                **kwargs,
            )
        else:
            return await openai_complete_if_cache(
                LLM_MODEL,
                prompt,
                system_prompt=system_prompt,
                history_messages=history_messages,
                api_key=LLM_API_KEY,
                base_url=LLM_BASE_URL,
                **kwargs,
            )

    async def _embedding_func(self, texts: List[str]) -> np.ndarray:
        """Embedding function"""
        if self.use_hf_inference:
            from hf_inference_api import hf_embedding_func

            return await hf_embedding_func(texts)
        else:
            return await openai_embed(
                texts,
                model=EMBEDDING_MODEL,
                api_key=EMBEDDING_API_KEY,
                base_url=EMBEDDING_BASE_URL,
            )

    async def initialize(self):
        """Initialize LightRAG instance"""
        backend = "Hugging Face Inference API" if self.use_hf_inference else "OpenAI API"
        print(f"Initializing LightRAG in {self.working_dir}...")
        print(f"Backend: {backend}")

        # Test embedding to get dimension
        test_embedding = await self._embedding_func(["test"])
        embedding_dim = test_embedding.shape[1]
        print(f"Detected embedding dimension: {embedding_dim}")

        # Create LightRAG instance
        self.rag = LightRAG(
            working_dir=self.working_dir,
            llm_model_func=self._llm_model_func,
            embedding_func=EmbeddingFunc(
                embedding_dim=embedding_dim,
                max_token_size=8192,
                func=self._embedding_func,
            ),
        )

        await self.rag.initialize_storages()
        await initialize_pipeline_status()
        print("LightRAG initialized successfully")

    async def ingest_documents(self, enriched_chunks: List[Dict[str, Any]]):
        """
        Ingest documents into LightRAG

        Args:
            enriched_chunks: List of enriched chunks with metadata
        """
        if not self.rag:
            await self.initialize()

        print(f"Ingesting {len(enriched_chunks)} chunks into LightRAG...")

        # Combine chunks into batches for efficient ingestion
        batch_size = 50
        for i in range(0, len(enriched_chunks), batch_size):
            batch = enriched_chunks[i : i + batch_size]

            # Combine text from batch
            batch_text = "\n\n".join([chunk["text"] for chunk in batch])

            # Insert into RAG
            await self.rag.ainsert(batch_text)
            print(f"Ingested batch {i // batch_size + 1} ({len(batch)} chunks)")

        print("Document ingestion complete")

    async def query(
        self,
        question: str,
        mode: str = "hybrid",
        top_k: int = None,
        chunk_top_k: int = None,
    ) -> str:
        """
        Query LightRAG

        Args:
            question: Question to ask
            mode: Query mode (naive, local, global, hybrid)
            top_k: Number of top results to return
            chunk_top_k: Number of top chunks to return

        Returns:
            Answer from RAG
        """
        if not self.rag:
            await self.initialize()

        top_k = top_k or RAG_TOP_K
        chunk_top_k = chunk_top_k or RAG_CHUNK_TOP_K

        result = await self.rag.aquery(
            question,
            param=QueryParam(
                mode=mode,
                top_k=top_k,
                chunk_top_k=chunk_top_k,
            ),
        )

        return result

    async def retrieve_contexts(
        self,
        question: str,
        top_k: int = None,
    ) -> List[Dict[str, Any]]:
        """
        Retrieve relevant contexts without LLM generation

        This is useful for getting raw retrieved chunks for reranking

        Args:
            question: Query string
            top_k: Number of contexts to retrieve

        Returns:
            List of context dictionaries with text and metadata
        """
        if not self.rag:
            await self.initialize()

        top_k = top_k or RAG_TOP_K * 2  # Get more for reranking

        # Use naive mode to get raw chunks
        # Note: We'll need to access internal methods to get contexts
        # For now, we'll use the query result and parse it

        result = await self.rag.aquery(
            question,
            param=QueryParam(
                mode="naive",
                top_k=top_k,
                chunk_top_k=top_k,
                only_need_context=True,  # If supported
            ),
        )

        # Parse result to extract contexts
        # This is a placeholder - actual implementation depends on LightRAG API
        contexts = []
        # TODO: Implement proper context extraction

        return contexts

    async def finalize(self):
        """Cleanup LightRAG resources"""
        if self.rag:
            await self.rag.finalize_storages()
            print("LightRAG finalized")


async def test_lightrag():
    """Test LightRAG functionality"""
    manager = LightRAGManager()

    # Test initialization
    await manager.initialize()

    # Test with sample documents
    sample_docs = [
        {
            "text": "[Page 1] [Section: Overview]\nThis is a test document about financial performance.",
            "metadata": {"page_no": 1, "section": "Overview"},
        },
        {
            "text": "[Page 2] [Section: Financial Results]\nRevenue increased by 20% year over year.",
            "metadata": {"page_no": 2, "section": "Financial Results"},
        },
    ]

    await manager.ingest_documents(sample_docs)

    # Test query
    result = await manager.query("What was the revenue growth?")
    print(f"\nQuery result: {result}")

    await manager.finalize()


if __name__ == "__main__":
    asyncio.run(test_lightrag())

"""
Mixbread reranker integration for relevance scoring
"""
import aiohttp
import asyncio
from typing import List, Dict, Any, Optional
from dataclasses import dataclass

from config import RERANK_MODEL, RERANK_API_KEY, RERANK_BASE_URL, RERANK_TOP_N


@dataclass
class RerankResult:
    """Rerank result with score and metadata"""

    index: int
    document: str
    relevance_score: float
    metadata: Optional[Dict[str, Any]] = None


class MixbreadReranker:
    """Mixbread AI reranker client"""

    def __init__(
        self,
        model: str = None,
        api_key: str = None,
        base_url: str = None,
        top_n: int = None,
    ):
        self.model = model or RERANK_MODEL
        self.api_key = api_key or RERANK_API_KEY
        self.base_url = base_url or RERANK_BASE_URL
        self.top_n = top_n or RERANK_TOP_N

        # Mixbread API endpoint
        self.rerank_endpoint = f"{self.base_url}/reranking"

    async def rerank(
        self,
        query: str,
        documents: List[str],
        top_n: int = None,
        return_documents: bool = True,
    ) -> List[RerankResult]:
        """
        Rerank documents using Mixbread AI

        Args:
            query: Query string
            documents: List of document strings to rerank
            top_n: Number of top results to return
            return_documents: Whether to return document text

        Returns:
            List of reranked results with scores
        """
        top_n = top_n or self.top_n

        payload = {
            "model": self.model,
            "query": query,
            "input": documents,
            "top_k": min(top_n, len(documents)),
            "return_input": return_documents,
        }

        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }

        async with aiohttp.ClientSession() as session:
            try:
                async with session.post(
                    self.rerank_endpoint, json=payload, headers=headers, timeout=30
                ) as response:
                    if response.status != 200:
                        error_text = await response.text()
                        raise Exception(
                            f"Rerank API error {response.status}: {error_text}"
                        )

                    result = await response.json()

                    # Parse results
                    reranked = []
                    for item in result.get("data", []):
                        rerank_result = RerankResult(
                            index=item.get("index", 0),
                            document=documents[item.get("index", 0)],
                            relevance_score=item.get("score", 0.0),
                        )
                        reranked.append(rerank_result)

                    return reranked

            except asyncio.TimeoutError:
                raise Exception("Rerank API timeout")
            except Exception as e:
                raise Exception(f"Rerank failed: {str(e)}")

    async def rerank_with_metadata(
        self,
        query: str,
        documents: List[Dict[str, Any]],
        text_key: str = "text",
        top_n: int = None,
    ) -> List[RerankResult]:
        """
        Rerank documents that include metadata

        Args:
            query: Query string
            documents: List of document dicts with text and metadata
            text_key: Key in document dict containing text
            top_n: Number of top results to return

        Returns:
            List of reranked results with metadata preserved
        """
        # Extract texts
        texts = [doc.get(text_key, "") for doc in documents]

        # Rerank
        reranked = await self.rerank(query, texts, top_n=top_n)

        # Attach original metadata
        for result in reranked:
            original_doc = documents[result.index]
            result.metadata = original_doc.get("metadata", {})

        return reranked


class LocalReranker:
    """
    Fallback local reranker using simple scoring
    (for when API is not available)
    """

    def __init__(self):
        pass

    async def rerank(
        self,
        query: str,
        documents: List[str],
        top_n: int = 10,
    ) -> List[RerankResult]:
        """
        Simple local reranking using keyword matching

        Args:
            query: Query string
            documents: List of documents
            top_n: Number of results to return

        Returns:
            List of reranked results
        """
        query_terms = set(query.lower().split())

        scores = []
        for idx, doc in enumerate(documents):
            doc_terms = set(doc.lower().split())
            # Simple Jaccard similarity
            intersection = len(query_terms & doc_terms)
            union = len(query_terms | doc_terms)
            score = intersection / union if union > 0 else 0.0

            scores.append((idx, score))

        # Sort by score
        scores.sort(key=lambda x: x[1], reverse=True)

        # Create results
        results = []
        for idx, score in scores[:top_n]:
            results.append(
                RerankResult(index=idx, document=documents[idx], relevance_score=score)
            )

        return results


async def test_reranker():
    """Test reranker functionality"""
    # Sample documents
    documents = [
        "The company's revenue grew by 25% in the last fiscal year.",
        "Our product line includes smartphones, tablets, and laptops.",
        "The CEO announced a new strategic partnership with a major retailer.",
        "Financial results showed strong performance in Q4.",
        "We are committed to environmental sustainability and reducing carbon emissions.",
    ]

    query = "What was the revenue growth?"

    # Test with Mixbread (if API key available)
    if RERANK_API_KEY:
        print("Testing Mixbread reranker...")
        try:
            reranker = MixbreadReranker()
            results = await reranker.rerank(query, documents, top_n=3)

            print(f"\nQuery: {query}")
            print("\nTop reranked results:")
            for i, result in enumerate(results):
                print(
                    f"{i + 1}. [Score: {result.relevance_score:.4f}] {result.document}"
                )

        except Exception as e:
            print(f"Mixbread reranker failed: {e}")
            print("Falling back to local reranker...")

    # Test local reranker
    print("\nTesting local reranker...")
    local_reranker = LocalReranker()
    results = await local_reranker.rerank(query, documents, top_n=3)

    print(f"\nQuery: {query}")
    print("\nTop reranked results (local):")
    for i, result in enumerate(results):
        print(f"{i + 1}. [Score: {result.relevance_score:.4f}] {result.document}")


if __name__ == "__main__":
    asyncio.run(test_reranker())

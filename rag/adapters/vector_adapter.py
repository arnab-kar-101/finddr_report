"""
Vector adapter for bridging Graph-RAG's HybridGraphStore to FINDDR's VectorStore interface.

This module provides an adapter that wraps Graph-RAG's HybridGraphStore implementation
to conform to FINDDR's abstract VectorStore interface.
"""

import sys
from pathlib import Path
from typing import Dict, List, Optional, Any
import logging

# Add Graph-RAG to path
_graphrag_path = Path(__file__).parent.parent.parent.parent / "graphrag_context" / "Graph-RAG"
if str(_graphrag_path) not in sys.path:
    sys.path.insert(0, str(_graphrag_path))

try:
    from src.hybrid_graph_store import HybridGraphStore
except ImportError as e:
    raise ImportError(
        f"Failed to import Graph-RAG HybridGraphStore. Ensure Graph-RAG is available at {_graphrag_path}. "
        f"Error: {e}"
    )

from finddr.rag.base import VectorStore

logger = logging.getLogger(__name__)


class HybridVectorAdapter(VectorStore):
    """
    Adapter for Graph-RAG HybridGraphStore to FINDDR VectorStore interface.

    This adapter wraps a HybridGraphStore instance and provides the vector search
    methods defined in FINDDR's VectorStore abstract base class.

    Example:
        >>> from src.hybrid_graph_store import HybridGraphStore
        >>> hybrid_store = HybridGraphStore(neo4j_store, embeddings_client)
        >>> adapter = HybridVectorAdapter(hybrid_store)
        >>> query_vector = embeddings_client.embed_query("What is AI?")
        >>> results = adapter.search(query_vector, top_k=5)
    """

    def __init__(self, hybrid_store: HybridGraphStore):
        """
        Initialize the hybrid vector adapter.

        Args:
            hybrid_store: An instance of Graph-RAG's HybridGraphStore

        Raises:
            TypeError: If hybrid_store is not a HybridGraphStore instance
        """
        if not isinstance(hybrid_store, HybridGraphStore):
            raise TypeError(f"Expected HybridGraphStore instance, got {type(hybrid_store)}")

        self.hybrid_store = hybrid_store
        logger.info("HybridVectorAdapter initialized successfully")

    def search(self, query_vector: List[float], top_k: int = 5, **kwargs) -> List[Dict]:
        """
        Search for similar vectors using semantic similarity.

        Args:
            query_vector: Query embedding vector
            top_k: Number of results to return
            **kwargs: Additional search parameters:
                - node_type_filter: Filter by node type
                - sources: Filter by source identifiers
                - similarity_threshold: Minimum similarity score

        Returns:
            List of search results with metadata:
            [
                {
                    'id': str,
                    'score': float,
                    'text': str,
                    'metadata': Dict[str, Any]
                },
                ...
            ]

        Example:
            >>> results = adapter.search(
            ...     query_vector=[0.1, 0.2, ...],
            ...     top_k=10,
            ...     node_type_filter="ORGANIZATION"
            ... )
            >>> for result in results:
            ...     print(f"{result['id']}: {result['score']}")
        """
        try:
            logger.debug(f"Searching for top {top_k} similar vectors")

            # Extract kwargs
            node_type_filter = kwargs.get('node_type_filter')
            sources = kwargs.get('sources', [])
            similarity_threshold = kwargs.get('similarity_threshold', 0.0)

            # Convert vector to query string if needed for hybrid search
            # For pure vector search, we'll use the underlying FAISS store directly

            # Search similar nodes using the hybrid store
            raw_results = self.hybrid_store.faiss_node_store.search(
                query_embedding=query_vector,
                k=top_k * 2,  # Get more for filtering
                filter_fn=self._create_filter_fn(node_type_filter, sources)
            )

            # Convert to FINDDR format
            results = []
            for idx, (node_id, distance, metadata) in enumerate(raw_results):
                # Convert distance to similarity score (lower distance = higher similarity)
                similarity_score = 1.0 / (1.0 + distance)

                # Apply similarity threshold
                if similarity_score < similarity_threshold:
                    continue

                results.append({
                    'id': metadata.get('node_id') or metadata.get('entity_name') or str(node_id),
                    'score': float(similarity_score),
                    'distance': float(distance),
                    'text': metadata.get('text', ''),
                    'metadata': metadata,
                    'rank': idx + 1
                })

                if len(results) >= top_k:
                    break

            logger.info(f"Found {len(results)} results above threshold")
            return results

        except Exception as e:
            logger.error(f"Vector search failed: {e}")
            raise RuntimeError(f"Failed to search vectors: {e}") from e

    def add_documents(self, documents: List[Dict], embeddings: List[List[float]]) -> None:
        """
        Add documents with their embeddings to the store.

        Args:
            documents: List of document dictionaries, each containing:
                - id: Document identifier
                - text: Document text
                - metadata: Additional metadata
            embeddings: List of embedding vectors corresponding to documents

        Raises:
            ValueError: If documents and embeddings have different lengths
            RuntimeError: If adding documents fails

        Example:
            >>> docs = [
            ...     {'id': 'doc1', 'text': 'AI is...', 'metadata': {'type': 'TECH'}},
            ...     {'id': 'doc2', 'text': 'ML is...', 'metadata': {'type': 'TECH'}}
            ... ]
            >>> embeddings = [[0.1, 0.2, ...], [0.3, 0.4, ...]]
            >>> adapter.add_documents(docs, embeddings)
        """
        if len(documents) != len(embeddings):
            raise ValueError(
                f"Documents ({len(documents)}) and embeddings ({len(embeddings)}) "
                "must have the same length"
            )

        try:
            logger.debug(f"Adding {len(documents)} documents to vector store")

            # Prepare metadata for storage
            metadata_list = []
            for doc in documents:
                metadata = {
                    'node_id': doc.get('id'),
                    'text': doc.get('text', ''),
                    'node_type': doc.get('metadata', {}).get('type', 'DOCUMENT'),
                    **doc.get('metadata', {})
                }
                metadata_list.append(metadata)

            # Add to FAISS store
            self.hybrid_store.faiss_node_store.add_embeddings(embeddings, metadata_list)

            # Optionally add to Redis if enabled
            if self.hybrid_store.redis_node_store:
                chunks = [
                    {
                        'id': doc['id'],
                        'text': doc.get('text', ''),
                        'metadata': metadata_list[i]
                    }
                    for i, doc in enumerate(documents)
                ]
                self.hybrid_store.redis_node_store.add_chunks(chunks)

            logger.info(f"Successfully added {len(documents)} documents")

        except Exception as e:
            logger.error(f"Failed to add documents: {e}")
            raise RuntimeError(f"Failed to add documents to vector store: {e}") from e

    def search_with_query_text(
        self,
        query: str,
        top_k: int = 5,
        **kwargs
    ) -> List[Dict]:
        """
        Search using query text (convenience method that generates embedding).

        Args:
            query: Query text string
            top_k: Number of results to return
            **kwargs: Additional search parameters

        Returns:
            List of search results with metadata

        Example:
            >>> results = adapter.search_with_query_text("What is machine learning?", top_k=5)
        """
        try:
            # Generate embedding for query
            query_embedding = self.hybrid_store.embeddings_client.embed_query(query)

            # Perform search
            return self.search(query_embedding, top_k=top_k, **kwargs)

        except Exception as e:
            logger.error(f"Query text search failed: {e}")
            raise RuntimeError(f"Failed to search with query text: {e}") from e

    def hybrid_search(
        self,
        query: str,
        top_k: int = 10,
        expand_graph: bool = True,
        max_depth: int = 2
    ) -> Dict[str, Any]:
        """
        Perform hybrid search combining vector similarity and graph traversal.

        This method leverages the full capabilities of the HybridGraphStore.

        Args:
            query: Search query text
            top_k: Number of results per search type
            expand_graph: Whether to expand results using graph structure
            max_depth: Maximum depth for graph expansion

        Returns:
            Dictionary containing:
            {
                'nodes': List[Dict],
                'edges': List[Dict],
                'expanded_subgraph': Dict
            }

        Example:
            >>> results = adapter.hybrid_search(
            ...     "Tesla electric vehicles",
            ...     top_k=10,
            ...     expand_graph=True
            ... )
            >>> print(f"Found {len(results['nodes'])} nodes")
        """
        try:
            logger.debug(f"Performing hybrid search for: {query}")

            results = self.hybrid_store.hybrid_search(
                query=query,
                k=top_k,
                search_nodes=True,
                search_edges=True,
                expand_graph=expand_graph,
                max_depth=max_depth
            )

            return results

        except Exception as e:
            logger.error(f"Hybrid search failed: {e}")
            raise RuntimeError(f"Failed to perform hybrid search: {e}") from e

    def get_statistics(self) -> Dict[str, Any]:
        """
        Get vector store statistics.

        Returns:
            Dictionary with statistics about the vector store
        """
        try:
            return self.hybrid_store.get_statistics()
        except Exception as e:
            logger.error(f"Failed to get statistics: {e}")
            return {'error': str(e)}

    def _create_filter_fn(
        self,
        node_type_filter: Optional[str] = None,
        sources: Optional[List[str]] = None
    ):
        """
        Create a filter function for vector search.

        Args:
            node_type_filter: Node type to filter by
            sources: Source identifiers to filter by

        Returns:
            Filter function or None
        """
        if not node_type_filter and not sources:
            return None

        def filter_fn(metadata: Dict[str, Any]) -> bool:
            # Check node type
            if node_type_filter:
                if metadata.get('node_type') != node_type_filter:
                    return False

            # Check sources
            if sources:
                doc_id = metadata.get('doc_id') or metadata.get('source')
                if doc_id not in sources:
                    return False

            return True

        return filter_fn

    def save(self, path: str):
        """
        Save vector store to disk.

        Args:
            path: Path to save the vector store
        """
        try:
            self.hybrid_store._save_vector_stores()
            logger.info(f"Vector store saved to {path}")
        except Exception as e:
            logger.error(f"Failed to save vector store: {e}")
            raise RuntimeError(f"Failed to save vector store: {e}") from e

    def load(self, path: str):
        """
        Load vector store from disk.

        Args:
            path: Path to load the vector store from
        """
        try:
            self.hybrid_store.load_vector_stores()
            logger.info(f"Vector store loaded from {path}")
        except Exception as e:
            logger.error(f"Failed to load vector store: {e}")
            raise RuntimeError(f"Failed to load vector store: {e}") from e

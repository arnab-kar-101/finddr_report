"""
Adapters for integrating Graph-RAG components with FINDDR RAG interfaces.

This package provides adapter classes that bridge Graph-RAG's implementation
to FINDDR's abstract RAG interfaces, enabling seamless integration of the
knowledge graph functionality.
"""

from finddr.rag.adapters.neo4j_adapter import Neo4jGraphAdapter
from finddr.rag.adapters.vector_adapter import HybridVectorAdapter
from finddr.rag.adapters.retrieval_adapter import GraphRAGRetrievalAdapter

__all__ = [
    "Neo4jGraphAdapter",
    "HybridVectorAdapter",
    "GraphRAGRetrievalAdapter",
]

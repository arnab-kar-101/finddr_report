"""
RAG (Retrieval-Augmented Generation) module for FINDDR.

Contains interfaces for vector, graph, and hybrid RAG implementations,
as well as memory management and query orchestration. Includes adapters
for integrating Graph-RAG components.
"""

from finddr.rag.base import BaseRAGInterface, VectorStore, GraphDatabase
from finddr.rag.vector import VectorRAGInterface
from finddr.rag.graph import GraphRAGInterface
from finddr.rag.hybrid import HybridRAGInterface
from finddr.rag.memory import RAGMemory, QueryManager

# Adapters for Graph-RAG integration
try:
    from finddr.rag.adapters import (
        Neo4jGraphAdapter,
        HybridVectorAdapter,
        GraphRAGRetrievalAdapter
    )
    from finddr.rag.factory import (
        create_rag_from_graphrag,
        create_rag_from_env,
        create_vector_rag_only,
        create_graph_rag_only,
        load_existing_vector_store
    )
    _ADAPTERS_AVAILABLE = True
except ImportError:
    _ADAPTERS_AVAILABLE = False

__all__ = [
    # Base classes
    "BaseRAGInterface",
    "VectorStore",
    "GraphDatabase",
    # RAG interfaces
    "VectorRAGInterface",
    "GraphRAGInterface",
    "HybridRAGInterface",
    # Memory and orchestration
    "RAGMemory",
    "QueryManager",
]

# Add adapters and factory functions if available
if _ADAPTERS_AVAILABLE:
    __all__.extend([
        # Adapters
        "Neo4jGraphAdapter",
        "HybridVectorAdapter",
        "GraphRAGRetrievalAdapter",
        # Factory functions
        "create_rag_from_graphrag",
        "create_rag_from_env",
        "create_vector_rag_only",
        "create_graph_rag_only",
        "load_existing_vector_store",
    ])

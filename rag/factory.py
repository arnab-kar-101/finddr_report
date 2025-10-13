"""
Factory functions for creating FINDDR RAG interfaces from Graph-RAG components.

This module provides convenient factory functions to initialize and configure
FINDDR RAG interfaces using Graph-RAG components.
"""

import sys
import os
from pathlib import Path
from typing import Dict, Any, Optional, Tuple
import logging

# Add Graph-RAG to path
_graphrag_path = Path(__file__).parent.parent.parent / "graphrag_context" / "Graph-RAG"
if str(_graphrag_path) not in sys.path:
    sys.path.insert(0, str(_graphrag_path))

try:
    from src.neo4j_store import Neo4jStore, create_neo4j_store
    from src.embeddings_client import EmbeddingsClient, create_embeddings_client
    from src.hybrid_graph_store import HybridGraphStore
    from src.query_processor import QueryProcessor, create_query_processor
    from src.retrieval_engine import RetrievalEngine, create_retrieval_engine
except ImportError as e:
    raise ImportError(
        f"Failed to import Graph-RAG components. Ensure Graph-RAG is available at {_graphrag_path}. "
        f"Error: {e}"
    )

from finddr.rag.adapters import Neo4jGraphAdapter, HybridVectorAdapter, GraphRAGRetrievalAdapter
from finddr.rag.vector import VectorRAGInterface
from finddr.rag.graph import GraphRAGInterface
from finddr.rag.hybrid import HybridRAGInterface

logger = logging.getLogger(__name__)


def create_rag_from_graphrag(
    config_path: Optional[str] = None,
    neo4j_uri: Optional[str] = None,
    neo4j_user: Optional[str] = None,
    neo4j_password: Optional[str] = None,
    embedding_backend: str = "hf",
    embedding_model: Optional[str] = None,
    vector_store_path: Optional[str] = None,
    use_redis: bool = False,
    redis_url: Optional[str] = None,
    index_graph: bool = False
) -> Tuple[VectorRAGInterface, GraphRAGInterface, HybridRAGInterface, Dict[str, Any]]:
    """
    Create fully configured FINDDR RAG interfaces from Graph-RAG components.

    This factory function initializes all necessary Graph-RAG components and wraps
    them in FINDDR-compatible adapters.

    Args:
        config_path: Optional path to configuration file
        neo4j_uri: Neo4j connection URI (defaults to environment variable NEO4J_URI)
        neo4j_user: Neo4j username (defaults to environment variable NEO4J_USER)
        neo4j_password: Neo4j password (defaults to environment variable NEO4J_PASSWORD)
        embedding_backend: Embedding backend ("hf" or "openai")
        embedding_model: Model name/path for embeddings
        vector_store_path: Path for persisting vector store
        use_redis: Whether to use Redis for vector storage
        redis_url: Redis connection URL (if use_redis=True)
        index_graph: Whether to index the graph on initialization

    Returns:
        Tuple of (VectorRAGInterface, GraphRAGInterface, HybridRAGInterface, components_dict)
        where components_dict contains the underlying Graph-RAG components

    Example:
        >>> vector_rag, graph_rag, hybrid_rag, components = create_rag_from_graphrag(
        ...     neo4j_uri="bolt://localhost:7687",
        ...     neo4j_user="neo4j",
        ...     neo4j_password="password",
        ...     embedding_backend="hf",
        ...     index_graph=True
        ... )
        >>> results = hybrid_rag.query("What is AI?", ["docs"])
    """
    logger.info("Initializing FINDDR RAG interfaces from Graph-RAG components...")

    # Step 1: Initialize Neo4j store
    logger.info("Connecting to Neo4j database...")
    neo4j_store = create_neo4j_store(
        uri=neo4j_uri,
        user=neo4j_user,
        password=neo4j_password
    )

    # Step 2: Initialize embeddings client
    logger.info(f"Initializing embeddings client with backend: {embedding_backend}")
    embeddings_client = create_embeddings_client(
        backend=embedding_backend,
        model_name=embedding_model
    )

    # Step 3: Initialize hybrid graph store
    logger.info("Initializing hybrid graph store...")
    hybrid_store = HybridGraphStore(
        neo4j_store=neo4j_store,
        embeddings_client=embeddings_client,
        use_redis=use_redis,
        redis_url=redis_url,
        vector_store_path=vector_store_path
    )

    # Step 4: Optionally index the graph
    if index_graph:
        logger.info("Indexing graph with embeddings...")
        stats = hybrid_store.index_graph()
        logger.info(f"Graph indexed: {stats}")

    # Step 5: Initialize query processor
    logger.info("Initializing query processor...")
    query_processor = create_query_processor(
        embeddings_client=embeddings_client,
        neo4j_store=neo4j_store
    )

    # Step 6: Initialize retrieval engine
    logger.info("Initializing retrieval engine...")
    retrieval_engine = create_retrieval_engine(
        hybrid_store=hybrid_store,
        query_processor=query_processor
    )

    # Step 7: Create adapters
    logger.info("Creating FINDDR adapters...")
    neo4j_adapter = Neo4jGraphAdapter(neo4j_store)
    vector_adapter = HybridVectorAdapter(hybrid_store)
    retrieval_adapter = GraphRAGRetrievalAdapter(retrieval_engine)

    # Step 8: Create FINDDR RAG interfaces
    logger.info("Creating FINDDR RAG interfaces...")
    vector_rag = VectorRAGInterface(
        embedding_model=embedding_model or f"{embedding_backend}_default",
        vector_store=vector_adapter
    )

    graph_rag = GraphRAGInterface(
        graph_db=neo4j_adapter
    )

    hybrid_rag = HybridRAGInterface(
        vector_rag=vector_rag,
        graph_rag=graph_rag,
        retrieval_adapter=retrieval_adapter
    )

    # Package components for reference
    components = {
        'neo4j_store': neo4j_store,
        'embeddings_client': embeddings_client,
        'hybrid_store': hybrid_store,
        'query_processor': query_processor,
        'retrieval_engine': retrieval_engine,
        'neo4j_adapter': neo4j_adapter,
        'vector_adapter': vector_adapter,
        'retrieval_adapter': retrieval_adapter
    }

    logger.info("FINDDR RAG interfaces successfully created!")

    return vector_rag, graph_rag, hybrid_rag, components


def create_rag_from_env() -> Tuple[VectorRAGInterface, GraphRAGInterface, HybridRAGInterface, Dict[str, Any]]:
    """
    Create FINDDR RAG interfaces using environment variables for configuration.

    Expected environment variables:
    - NEO4J_URI: Neo4j connection URI
    - NEO4J_USER: Neo4j username
    - NEO4J_PASSWORD: Neo4j password
    - EMBEDDING_BACKEND: Embedding backend (default: "hf")
    - EMBEDDING_MODEL: Model name/path (optional)
    - VECTOR_STORE_PATH: Path for vector store (optional)
    - USE_REDIS: Whether to use Redis ("true"/"false", default: "false")
    - REDIS_URL: Redis connection URL (if USE_REDIS=true)

    Returns:
        Tuple of (VectorRAGInterface, GraphRAGInterface, HybridRAGInterface, components_dict)

    Example:
        >>> # Set environment variables first
        >>> os.environ["NEO4J_URI"] = "bolt://localhost:7687"
        >>> os.environ["NEO4J_PASSWORD"] = "password"
        >>> vector_rag, graph_rag, hybrid_rag, components = create_rag_from_env()
    """
    logger.info("Creating RAG interfaces from environment variables...")

    return create_rag_from_graphrag(
        neo4j_uri=os.getenv('NEO4J_URI'),
        neo4j_user=os.getenv('NEO4J_USER'),
        neo4j_password=os.getenv('NEO4J_PASSWORD'),
        embedding_backend=os.getenv('EMBEDDING_BACKEND', 'hf'),
        embedding_model=os.getenv('EMBEDDING_MODEL'),
        vector_store_path=os.getenv('VECTOR_STORE_PATH'),
        use_redis=os.getenv('USE_REDIS', 'false').lower() == 'true',
        redis_url=os.getenv('REDIS_URL')
    )


def create_vector_rag_only(
    neo4j_uri: Optional[str] = None,
    neo4j_user: Optional[str] = None,
    neo4j_password: Optional[str] = None,
    embedding_backend: str = "hf",
    embedding_model: Optional[str] = None,
    vector_store_path: Optional[str] = None
) -> Tuple[VectorRAGInterface, Dict[str, Any]]:
    """
    Create only VectorRAGInterface with minimal Graph-RAG components.

    Args:
        neo4j_uri: Neo4j connection URI
        neo4j_user: Neo4j username
        neo4j_password: Neo4j password
        embedding_backend: Embedding backend
        embedding_model: Model name/path
        vector_store_path: Path for vector store

    Returns:
        Tuple of (VectorRAGInterface, components_dict)

    Example:
        >>> vector_rag, components = create_vector_rag_only(
        ...     neo4j_uri="bolt://localhost:7687",
        ...     embedding_backend="hf"
        ... )
        >>> results = vector_rag.query("What is AI?", ["docs"])
    """
    logger.info("Creating VectorRAGInterface only...")

    # Initialize minimal components
    neo4j_store = create_neo4j_store(neo4j_uri, neo4j_user, neo4j_password)
    embeddings_client = create_embeddings_client(embedding_backend, model_name=embedding_model)

    hybrid_store = HybridGraphStore(
        neo4j_store=neo4j_store,
        embeddings_client=embeddings_client,
        vector_store_path=vector_store_path
    )

    vector_adapter = HybridVectorAdapter(hybrid_store)

    vector_rag = VectorRAGInterface(
        embedding_model=embedding_model or f"{embedding_backend}_default",
        vector_store=vector_adapter
    )

    components = {
        'neo4j_store': neo4j_store,
        'embeddings_client': embeddings_client,
        'hybrid_store': hybrid_store,
        'vector_adapter': vector_adapter
    }

    logger.info("VectorRAGInterface created successfully!")
    return vector_rag, components


def create_graph_rag_only(
    neo4j_uri: Optional[str] = None,
    neo4j_user: Optional[str] = None,
    neo4j_password: Optional[str] = None
) -> Tuple[GraphRAGInterface, Dict[str, Any]]:
    """
    Create only GraphRAGInterface with minimal Graph-RAG components.

    Args:
        neo4j_uri: Neo4j connection URI
        neo4j_user: Neo4j username
        neo4j_password: Neo4j password

    Returns:
        Tuple of (GraphRAGInterface, components_dict)

    Example:
        >>> graph_rag, components = create_graph_rag_only(
        ...     neo4j_uri="bolt://localhost:7687"
        ... )
        >>> results = graph_rag.query("MATCH (n) RETURN n LIMIT 10")
    """
    logger.info("Creating GraphRAGInterface only...")

    neo4j_store = create_neo4j_store(neo4j_uri, neo4j_user, neo4j_password)
    neo4j_adapter = Neo4jGraphAdapter(neo4j_store)

    graph_rag = GraphRAGInterface(graph_db=neo4j_adapter)

    components = {
        'neo4j_store': neo4j_store,
        'neo4j_adapter': neo4j_adapter
    }

    logger.info("GraphRAGInterface created successfully!")
    return graph_rag, components


def load_existing_vector_store(
    vector_store_path: str,
    neo4j_uri: Optional[str] = None,
    neo4j_user: Optional[str] = None,
    neo4j_password: Optional[str] = None,
    embedding_backend: str = "hf",
    embedding_model: Optional[str] = None
) -> Tuple[VectorRAGInterface, Dict[str, Any]]:
    """
    Load an existing vector store and create VectorRAGInterface.

    Args:
        vector_store_path: Path to saved vector store
        neo4j_uri: Neo4j connection URI
        neo4j_user: Neo4j username
        neo4j_password: Neo4j password
        embedding_backend: Embedding backend
        embedding_model: Model name/path

    Returns:
        Tuple of (VectorRAGInterface, components_dict)

    Example:
        >>> vector_rag, components = load_existing_vector_store(
        ...     vector_store_path="/path/to/vector/store",
        ...     neo4j_uri="bolt://localhost:7687"
        ... )
    """
    logger.info(f"Loading existing vector store from {vector_store_path}...")

    neo4j_store = create_neo4j_store(neo4j_uri, neo4j_user, neo4j_password)
    embeddings_client = create_embeddings_client(embedding_backend, model_name=embedding_model)

    hybrid_store = HybridGraphStore(
        neo4j_store=neo4j_store,
        embeddings_client=embeddings_client,
        vector_store_path=vector_store_path
    )

    # Load existing vector stores
    success = hybrid_store.load_vector_stores()
    if not success:
        logger.warning("Failed to load vector stores, starting with empty store")

    vector_adapter = HybridVectorAdapter(hybrid_store)

    vector_rag = VectorRAGInterface(
        embedding_model=embedding_model or f"{embedding_backend}_default",
        vector_store=vector_adapter
    )

    components = {
        'neo4j_store': neo4j_store,
        'embeddings_client': embeddings_client,
        'hybrid_store': hybrid_store,
        'vector_adapter': vector_adapter,
        'loaded': success
    }

    logger.info("Vector store loaded and VectorRAGInterface created!")
    return vector_rag, components

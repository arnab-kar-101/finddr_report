"""
Base classes and abstract interfaces for RAG components.

This module defines the abstract base classes and common interfaces
for all RAG implementations in the FINDDR system.
"""

from abc import ABC, abstractmethod
from typing import Any, Dict, List, Optional


class VectorStore(ABC):
    """Abstract base class for vector storage systems."""

    @abstractmethod
    def search(self, query_vector: List[float], top_k: int = 5, **kwargs) -> List[Dict]:
        """
        Search for similar vectors.

        Args:
            query_vector: Query embedding vector
            top_k: Number of results to return
            **kwargs: Additional parameters for the search

        Returns:
            List of search results with metadata
        """
        pass

    @abstractmethod
    def add_documents(self, documents: List[Dict], embeddings: List[List[float]]) -> None:
        """
        Add documents with their embeddings to the store.

        Args:
            documents: List of document dictionaries
            embeddings: List of embedding vectors
        """
        pass


class GraphDatabase(ABC):
    """Abstract base class for graph database systems."""

    @abstractmethod
    def execute_query(self, query: str, params: Optional[Dict] = None) -> Dict:
        """
        Execute a graph query.

        Args:
            query: Query string (e.g., Cypher query)
            params: Optional parameters for the query

        Returns:
            Query results as a dictionary
        """
        pass

    @abstractmethod
    def traverse(self, start_node: str, relationship_type: str, depth: int = 2) -> Dict:
        """
        Traverse relationships in the graph.

        Args:
            start_node: Starting node identifier
            relationship_type: Type of relationship to follow
            depth: Maximum traversal depth

        Returns:
            Traversal results
        """
        pass

    @abstractmethod
    def get_entity_context(self, entity: str, fields: List[str]) -> Dict:
        """
        Get contextual information for an entity.

        Args:
            entity: Entity identifier
            fields: Fields to retrieve

        Returns:
            Entity context dictionary
        """
        pass


class BaseRAGInterface(ABC):
    """Abstract base class for all RAG interfaces."""

    @abstractmethod
    def query(self, query_text: str, **kwargs) -> Any:
        """
        Execute a query through the RAG system.

        Args:
            query_text: Query string
            **kwargs: Additional query parameters

        Returns:
            Query results
        """
        pass

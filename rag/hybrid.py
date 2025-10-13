"""
Hybrid RAG Interface for intelligent query routing.

This module provides hybrid RAG functionality that automatically selects
between vector and graph RAG based on query characteristics.
"""

from typing import Dict, List, Optional
from datetime import datetime

from finddr.rag.vector import VectorRAGInterface
from finddr.rag.graph import GraphRAGInterface


class HybridRAGInterface:
    """
    Automatically selects between VectorRAG and GraphRAG based on query characteristics.

    This class analyzes query intent and complexity to route queries to the most appropriate
    RAG interface for optimal results.

    Example:
        >>> hybrid_rag = HybridRAGInterface(vector_rag, graph_rag)
        >>> results = hybrid_rag.query("What are renewable energy sources?", ["doc1"])
        >>> print(results)
    """

    def __init__(self, vector_rag: VectorRAGInterface, graph_rag: GraphRAGInterface, retrieval_adapter=None):
        """
        Initialize the HybridRAGInterface.

        Args:
            vector_rag: Instance of VectorRAGInterface
            graph_rag: Instance of GraphRAGInterface
            retrieval_adapter: Optional GraphRAGRetrievalAdapter for advanced hybrid retrieval
        """
        self.vector_rag = vector_rag
        self.graph_rag = graph_rag
        self.retrieval_adapter = retrieval_adapter

    def query(self, query_text: str, sources: List[str],
             context: Optional[Dict] = None) -> Dict:
        """
        Route query to appropriate RAG based on analysis.

        Args:
            query_text: Text query to process
            sources: List of source identifiers to search within
            context: Optional context dictionary for additional parameters

        Returns:
            Dictionary containing combined results from selected RAG approach

        Example:
            >>> results = hybrid_rag.query("How does machine learning relate to data science?",
            ...                          ["docs"], {"conversation_history": []})
            >>> print(results["type"])  # Will indicate which approach was used
        """
        # If retrieval adapter is available and context requests true hybrid mode, use it
        if self.retrieval_adapter and context and context.get('use_hybrid', False):
            try:
                hybrid_results = self.retrieval_adapter.hybrid_query(query_text, k=context.get('top_k', 10))
                return {
                    "type": "hybrid",
                    "results": hybrid_results,
                    "timestamp": datetime.now().isoformat()
                }
            except Exception as e:
                # Fall back to simple routing if hybrid query fails
                pass

        # Determine query type using simple heuristics
        query_type = self.analyze_query_complexity(query_text)

        if query_type == "graph":
            # Use graph RAG for relationship-focused queries
            return {
                "type": "graph",
                "results": self.graph_rag.query(query_text, context),
                "timestamp": datetime.now().isoformat()
            }
        else:
            # Use vector RAG for factual queries
            return {
                "type": "vector",
                "results": self.vector_rag.query(query_text, sources),
                "timestamp": datetime.now().isoformat()
            }

    def analyze_query_complexity(self, query_text: str) -> str:
        """
        Determine if query requires vector or graph approach.

        Args:
            query_text: Text query to analyze

        Returns:
            String indicating approach type ("vector" or "graph")

        Example:
            >>> complexity = hybrid_rag.analyze_query_complexity("What are the causes of climate change?")
            >>> print(complexity)  # Will likely return "vector"
        """
        # Simple heuristic-based analysis
        graph_indicators = ["relationship", "connected to", "related to", "how", "why"]
        vector_indicators = ["what", "when", "where", "how much", "how many"]

        query_lower = query_text.lower()

        # Check for graph indicators
        for indicator in graph_indicators:
            if indicator in query_lower:
                return "graph"

        # Check for vector indicators
        for indicator in vector_indicators:
            if indicator in query_lower:
                return "vector"

        # Default to vector for general factual questions
        return "vector"

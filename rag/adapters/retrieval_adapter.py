"""
Retrieval adapter for wrapping Graph-RAG's RetrievalEngine.

This module provides a unified adapter that wraps Graph-RAG's RetrievalEngine
and provides convenient methods for all retrieval strategies.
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
    from src.retrieval_engine import RetrievalEngine, RetrievalStrategy, RetrievalResult
except ImportError as e:
    raise ImportError(
        f"Failed to import Graph-RAG RetrievalEngine. Ensure Graph-RAG is available at {_graphrag_path}. "
        f"Error: {e}"
    )

logger = logging.getLogger(__name__)


class GraphRAGRetrievalAdapter:
    """
    Unified adapter that wraps Graph-RAG's RetrievalEngine.

    This adapter provides convenient methods for different retrieval strategies
    and converts Graph-RAG's results to FINDDR-compatible formats.

    Example:
        >>> from src.retrieval_engine import RetrievalEngine
        >>> retrieval_engine = RetrievalEngine(hybrid_store, query_processor)
        >>> adapter = GraphRAGRetrievalAdapter(retrieval_engine)
        >>> results = adapter.vector_query("What is AI?", k=10)
    """

    def __init__(self, retrieval_engine: RetrievalEngine):
        """
        Initialize the retrieval adapter.

        Args:
            retrieval_engine: An instance of Graph-RAG's RetrievalEngine

        Raises:
            TypeError: If retrieval_engine is not a RetrievalEngine instance
        """
        if not isinstance(retrieval_engine, RetrievalEngine):
            raise TypeError(f"Expected RetrievalEngine instance, got {type(retrieval_engine)}")

        self.retrieval_engine = retrieval_engine
        logger.info("GraphRAGRetrievalAdapter initialized successfully")

    def vector_query(self, query: str, k: int = 10, **kwargs) -> List[Dict]:
        """
        Execute a vector-only retrieval query.

        Args:
            query: Query text string
            k: Number of results to return
            **kwargs: Additional query parameters (filters, etc.)

        Returns:
            List of retrieved nodes with scores and metadata

        Example:
            >>> results = adapter.vector_query("machine learning applications", k=5)
            >>> for result in results:
            ...     print(f"{result['id']}: {result['score']}")
        """
        try:
            logger.debug(f"Executing vector query: {query}")

            result = self.retrieval_engine.retrieve(
                query=query,
                strategy=RetrievalStrategy.VECTOR_ONLY,
                k=k,
                filters=kwargs.get('filters')
            )

            return self._format_nodes(result)

        except Exception as e:
            logger.error(f"Vector query failed: {e}")
            raise RuntimeError(f"Failed to execute vector query: {e}") from e

    def graph_query(self, query: str, context: Optional[Dict] = None, k: int = 10) -> Dict:
        """
        Execute a graph-only retrieval query.

        Args:
            query: Query text string
            context: Optional context dictionary with additional parameters
            k: Number of results to return

        Returns:
            Dictionary containing nodes and edges from graph traversal:
            {
                'nodes': List[Dict],
                'edges': List[Dict],
                'scores': Dict[str, float],
                'metadata': Dict[str, Any]
            }

        Example:
            >>> context = {"start_entity": "Tesla", "depth": 2}
            >>> results = adapter.graph_query("Tesla relationships", context)
            >>> print(f"Found {len(results['nodes'])} nodes and {len(results['edges'])} edges")
        """
        try:
            logger.debug(f"Executing graph query: {query}")

            result = self.retrieval_engine.retrieve(
                query=query,
                strategy=RetrievalStrategy.GRAPH_ONLY,
                k=k,
                filters=context
            )

            return {
                'nodes': self._format_nodes(result),
                'edges': self._format_edges(result),
                'scores': result.scores,
                'metadata': result.metadata,
                'strategy': result.strategy_used.value
            }

        except Exception as e:
            logger.error(f"Graph query failed: {e}")
            raise RuntimeError(f"Failed to execute graph query: {e}") from e

    def hybrid_query(self, query: str, k: int = 10, expand_graph: bool = True) -> Dict:
        """
        Execute a hybrid retrieval query combining vector and graph approaches.

        Args:
            query: Query text string
            k: Number of results to return
            expand_graph: Whether to expand results using graph structure

        Returns:
            Dictionary containing combined results:
            {
                'nodes': List[Dict],
                'edges': List[Dict],
                'scores': Dict[str, float],
                'expanded_subgraph': Dict,
                'metadata': Dict[str, Any]
            }

        Example:
            >>> results = adapter.hybrid_query("Tesla electric vehicles", k=10)
            >>> print(f"Vector nodes: {len(results['nodes'])}")
            >>> print(f"Graph edges: {len(results['edges'])}")
        """
        try:
            logger.debug(f"Executing hybrid query: {query}")

            result = self.retrieval_engine.retrieve(
                query=query,
                strategy=RetrievalStrategy.HYBRID,
                k=k,
                filters={'expand_graph': expand_graph}
            )

            return {
                'nodes': self._format_nodes(result),
                'edges': self._format_edges(result),
                'chunks': result.chunks,
                'scores': result.scores,
                'expanded_subgraph': result.metadata.get('expanded_subgraph'),
                'metadata': result.metadata,
                'strategy': result.strategy_used.value
            }

        except Exception as e:
            logger.error(f"Hybrid query failed: {e}")
            raise RuntimeError(f"Failed to execute hybrid query: {e}") from e

    def adaptive_query(self, query: str, k: int = 10) -> Dict:
        """
        Execute an adaptive retrieval query that automatically selects the best strategy.

        The retrieval engine analyzes the query and chooses between vector, graph,
        or hybrid approaches based on query intent and characteristics.

        Args:
            query: Query text string
            k: Number of results to return

        Returns:
            Dictionary containing results and information about selected strategy

        Example:
            >>> results = adapter.adaptive_query("How is Tesla related to electric vehicles?")
            >>> print(f"Used strategy: {results['strategy']}")
        """
        try:
            logger.debug(f"Executing adaptive query: {query}")

            result = self.retrieval_engine.retrieve(
                query=query,
                strategy=RetrievalStrategy.ADAPTIVE,
                k=k
            )

            return {
                'nodes': self._format_nodes(result),
                'edges': self._format_edges(result),
                'chunks': result.chunks,
                'scores': result.scores,
                'metadata': result.metadata,
                'strategy': result.strategy_used.value,
                'adaptive': True
            }

        except Exception as e:
            logger.error(f"Adaptive query failed: {e}")
            raise RuntimeError(f"Failed to execute adaptive query: {e}") from e

    def query(
        self,
        query: str,
        strategy: str = "hybrid",
        k: int = 10,
        **kwargs
    ) -> Dict:
        """
        General query method that accepts strategy as a parameter.

        Args:
            query: Query text string
            strategy: Retrieval strategy ("vector", "graph", "hybrid", "adaptive")
            k: Number of results to return
            **kwargs: Additional strategy-specific parameters

        Returns:
            Dictionary containing query results

        Example:
            >>> results = adapter.query("What is Tesla?", strategy="vector", k=5)
        """
        strategy_map = {
            "vector": self.vector_query,
            "graph": self.graph_query,
            "hybrid": self.hybrid_query,
            "adaptive": self.adaptive_query
        }

        if strategy not in strategy_map:
            raise ValueError(
                f"Unknown strategy: {strategy}. "
                f"Available strategies: {list(strategy_map.keys())}"
            )

        query_fn = strategy_map[strategy]

        try:
            if strategy == "vector":
                return {'nodes': query_fn(query, k=k, **kwargs), 'strategy': strategy}
            else:
                return query_fn(query, k=k, **kwargs)
        except Exception as e:
            logger.error(f"Query execution failed: {e}")
            raise

    def batch_query(
        self,
        queries: List[str],
        strategy: str = "hybrid",
        k: int = 10
    ) -> Dict[str, Dict]:
        """
        Execute multiple queries in batch.

        Args:
            queries: List of query text strings
            strategy: Retrieval strategy to use for all queries
            k: Number of results per query

        Returns:
            Dictionary mapping each query to its results

        Example:
            >>> queries = ["What is AI?", "What is ML?", "What is DL?"]
            >>> results = adapter.batch_query(queries, strategy="vector", k=5)
            >>> for query, result in results.items():
            ...     print(f"{query}: {len(result['nodes'])} results")
        """
        try:
            logger.info(f"Executing batch query with {len(queries)} queries")

            results = {}
            for query in queries:
                try:
                    results[query] = self.query(query, strategy=strategy, k=k)
                except Exception as e:
                    logger.error(f"Query failed for '{query}': {e}")
                    results[query] = {'error': str(e)}

            return results

        except Exception as e:
            logger.error(f"Batch query failed: {e}")
            raise RuntimeError(f"Failed to execute batch query: {e}") from e

    def _format_nodes(self, result: RetrievalResult) -> List[Dict]:
        """
        Format nodes from RetrievalResult to FINDDR format.

        Args:
            result: RetrievalResult from retrieval engine

        Returns:
            List of formatted node dictionaries
        """
        formatted_nodes = []

        for node in result.nodes:
            formatted_node = {
                'id': node.get('id'),
                'score': node.get('score', node.get('final_score', 0.0)),
                'metadata': node.get('metadata', {}),
                'retrieval_method': node.get('retrieval_method', 'unknown'),
                'text': node.get('metadata', {}).get('text', ''),
                'type': node.get('metadata', {}).get('node_type', 'UNKNOWN')
            }

            # Add additional fields if available
            if 'boost_applied' in node:
                formatted_node['boost_applied'] = node['boost_applied']

            formatted_nodes.append(formatted_node)

        return formatted_nodes

    def _format_edges(self, result: RetrievalResult) -> List[Dict]:
        """
        Format edges from RetrievalResult to FINDDR format.

        Args:
            result: RetrievalResult from retrieval engine

        Returns:
            List of formatted edge dictionaries
        """
        formatted_edges = []

        for edge in result.edges:
            formatted_edge = {
                'id': edge.get('id'),
                'source': edge.get('metadata', {}).get('source'),
                'target': edge.get('metadata', {}).get('target'),
                'type': edge.get('metadata', {}).get('relationship_type', 'UNKNOWN'),
                'score': edge.get('score', edge.get('final_score', 0.0)),
                'metadata': edge.get('metadata', {}),
                'retrieval_method': edge.get('retrieval_method', 'unknown')
            }

            formatted_edges.append(formatted_edge)

        return formatted_edges

    def get_statistics(self) -> Dict[str, Any]:
        """
        Get retrieval engine statistics.

        Returns:
            Dictionary with statistics
        """
        try:
            return self.retrieval_engine.get_statistics()
        except Exception as e:
            logger.error(f"Failed to get statistics: {e}")
            return {'error': str(e)}

"""
Graph RAG Interface for knowledge graph traversal.

This module provides graph-based RAG functionality for contextual understanding
and relationship analysis using knowledge graph traversal.
"""

from typing import Dict, List, Optional, Any


class GraphRAGInterface:
    """
    Performs knowledge graph traversal for contextual understanding and relationship analysis.

    This class executes graph queries using Cypher-like syntax to traverse relationships
    between entities in a knowledge graph.

    Example:
        >>> graph_rag = GraphRAGInterface(graph_database)
        >>> results = graph_rag.query("Find companies related to AI", {"entity": "AI"})
        >>> print(results)
    """

    def __init__(self, graph_db: Any):
        """
        Initialize the GraphRAGInterface.

        Args:
            graph_db: Graph database instance for traversal operations
                     Can be a Neo4jGraphAdapter or any GraphDatabase implementation
        """
        self.graph_db = graph_db

    def query(self, query_text: str, context: Optional[Dict] = None) -> Dict:
        """
        Execute graph traversal query.

        Args:
            query_text: Natural language query describing desired graph traversal
            context: Optional context dictionary providing additional parameters
                    Supported keys:
                    - cypher_query: Direct Cypher query to execute
                    - params: Parameters for the Cypher query

        Returns:
            Dictionary containing graph traversal results

        Example:
            >>> context = {"start_node": "Machine Learning", "depth": 2}
            >>> results = graph_rag.query("Related technologies", context)
            >>> print(results["nodes"])
        """
        try:
            context = context or {}

            # If a direct Cypher query is provided, execute it
            if 'cypher_query' in context:
                results = self.graph_db.execute_query(
                    context['cypher_query'],
                    context.get('params')
                )
                return results

            # Otherwise, convert natural language query to graph operations
            # For now, use execute_query as a passthrough
            results = self.graph_db.execute_query(query_text, context)
            return results

        except Exception as e:
            raise RuntimeError(f"Graph query failed: {str(e)}")

    def traverse_relationships(self, start_node: str, relationship_type: str,
                              depth: int = 2) -> Dict:
        """
        Traverse relationships in knowledge graph.

        Args:
            start_node: Node identifier to begin traversal
            relationship_type: Type of relationships to follow (use '*' for all types)
            depth: Maximum depth of traversal

        Returns:
            Dictionary containing traversal results with nodes and relationships

        Example:
            >>> results = graph_rag.traverse_relationships("Python", "language_used_in", 3)
            >>> print(results["relationships"])
        """
        try:
            # Use the graph database's traverse method
            results = self.graph_db.traverse(start_node, relationship_type, depth)
            return results
        except Exception as e:
            raise RuntimeError(f"Relationship traversal failed: {str(e)}")

    def get_entity_context(self, entity: str, context_fields: List[str]) -> Dict:
        """
        Retrieve contextual information about specific entity.

        Args:
            entity: Entity identifier to retrieve context for
            context_fields: List of fields to include in context (empty list returns all fields)

        Returns:
            Dictionary containing entity context information including:
            - properties: Entity properties
            - neighbors: Connected entities
            - relationships: Relationships to other entities

        Example:
            >>> context = graph_rag.get_entity_context("Climate Change", ["impact", "solution"])
            >>> print(context["properties"])
        """
        try:
            # Use the graph database's get_entity_context method
            results = self.graph_db.get_entity_context(entity, context_fields)
            return results
        except Exception as e:
            raise RuntimeError(f"Entity context retrieval failed: {str(e)}")

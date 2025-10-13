"""
Neo4j adapter for bridging Graph-RAG's Neo4jStore to FINDDR's GraphDatabase interface.

This module provides an adapter that wraps Graph-RAG's Neo4jStore implementation
to conform to FINDDR's abstract GraphDatabase interface.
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
    from src.neo4j_store import Neo4jStore
except ImportError as e:
    raise ImportError(
        f"Failed to import Graph-RAG Neo4jStore. Ensure Graph-RAG is available at {_graphrag_path}. "
        f"Error: {e}"
    )

from finddr.rag.base import GraphDatabase

logger = logging.getLogger(__name__)


class Neo4jGraphAdapter(GraphDatabase):
    """
    Adapter for Graph-RAG Neo4jStore to FINDDR GraphDatabase interface.

    This adapter wraps a Neo4jStore instance and provides the methods
    defined in FINDDR's GraphDatabase abstract base class.

    Example:
        >>> from src.neo4j_store import Neo4jStore
        >>> neo4j_store = Neo4jStore(uri="bolt://localhost:7687", user="neo4j", password="password")
        >>> adapter = Neo4jGraphAdapter(neo4j_store)
        >>> results = adapter.execute_query("MATCH (n) RETURN n LIMIT 10")
    """

    def __init__(self, neo4j_store: Neo4jStore):
        """
        Initialize the Neo4j graph adapter.

        Args:
            neo4j_store: An instance of Graph-RAG's Neo4jStore

        Raises:
            TypeError: If neo4j_store is not a Neo4jStore instance
        """
        if not isinstance(neo4j_store, Neo4jStore):
            raise TypeError(f"Expected Neo4jStore instance, got {type(neo4j_store)}")

        self.neo4j_store = neo4j_store
        logger.info("Neo4jGraphAdapter initialized successfully")

    def execute_query(self, query: str, params: Optional[Dict] = None) -> Dict:
        """
        Execute a Cypher query on the Neo4j database.

        Args:
            query: Cypher query string
            params: Optional parameters for the query

        Returns:
            Dictionary containing query results and metadata
            Format: {
                'records': List[Dict[str, Any]],
                'count': int,
                'query': str
            }

        Raises:
            RuntimeError: If query execution fails

        Example:
            >>> query = "MATCH (n:ENTITY {name: $name}) RETURN n"
            >>> params = {"name": "Tesla"}
            >>> results = adapter.execute_query(query, params)
            >>> print(results['records'])
        """
        try:
            logger.debug(f"Executing query: {query[:100]}...")
            records = self.neo4j_store.query(query, params)

            return {
                'records': records,
                'count': len(records),
                'query': query,
                'params': params or {}
            }
        except Exception as e:
            logger.error(f"Query execution failed: {e}")
            raise RuntimeError(f"Failed to execute query: {e}") from e

    def traverse(self, start_node: str, relationship_type: str, depth: int = 2) -> Dict:
        """
        Traverse relationships in the graph starting from a node.

        Args:
            start_node: Name/identifier of the starting node
            relationship_type: Type of relationships to follow (use '*' for all types)
            depth: Maximum traversal depth (default: 2)

        Returns:
            Dictionary containing traversal results:
            {
                'start_node': str,
                'nodes': List[Dict],
                'relationships': List[Dict],
                'depth': int
            }

        Example:
            >>> results = adapter.traverse("Tesla", "PRODUCES", depth=2)
            >>> print(f"Found {len(results['nodes'])} nodes")
        """
        try:
            logger.debug(f"Traversing from {start_node} via {relationship_type} (depth={depth})")

            # Build Cypher query for traversal
            if relationship_type == '*':
                rel_pattern = ""
            else:
                # Sanitize relationship type
                safe_rel_type = relationship_type.replace(' ', '_').replace('-', '_').upper()
                rel_pattern = f":{safe_rel_type}"

            # Query for traversal
            query = f"""
            MATCH path = (start {{name: $start_node}})-[{rel_pattern}*1..{depth}]-(connected)
            WITH start, connected, relationships(path) as rels
            RETURN DISTINCT
                connected.name as node_name,
                labels(connected) as node_labels,
                properties(connected) as node_properties,
                [r in rels | {{
                    type: type(r),
                    source: startNode(r).name,
                    target: endNode(r).name,
                    properties: properties(r)
                }}] as relationships
            LIMIT 100
            """

            results = self.neo4j_store.query(query, {'start_node': start_node})

            # Process results
            nodes = []
            relationships = []

            for record in results:
                if record.get('node_name'):
                    nodes.append({
                        'name': record['node_name'],
                        'labels': record.get('node_labels', []),
                        'properties': record.get('node_properties', {})
                    })

                for rel in record.get('relationships', []):
                    if rel not in relationships:
                        relationships.append(rel)

            return {
                'start_node': start_node,
                'nodes': nodes,
                'relationships': relationships,
                'depth': depth,
                'node_count': len(nodes),
                'relationship_count': len(relationships)
            }

        except Exception as e:
            logger.error(f"Traversal failed: {e}")
            raise RuntimeError(f"Failed to traverse graph: {e}") from e

    def get_entity_context(self, entity: str, fields: List[str]) -> Dict:
        """
        Get contextual information for a specific entity.

        Args:
            entity: Entity name/identifier
            fields: List of fields/properties to retrieve

        Returns:
            Dictionary containing entity context:
            {
                'entity': str,
                'properties': Dict[str, Any],
                'neighbors': List[Dict],
                'relationships': List[Dict]
            }

        Example:
            >>> context = adapter.get_entity_context("Tesla", ["name", "type", "industry"])
            >>> print(context['properties'])
        """
        try:
            logger.debug(f"Getting context for entity: {entity}")

            # Get the entity itself
            entity_data = self.neo4j_store.get_entity(entity)

            if not entity_data:
                logger.warning(f"Entity not found: {entity}")
                return {
                    'entity': entity,
                    'found': False,
                    'properties': {},
                    'neighbors': [],
                    'relationships': []
                }

            # Filter properties if specific fields requested
            if fields:
                properties = {k: v for k, v in entity_data.items() if k in fields}
            else:
                properties = entity_data

            # Get neighboring entities
            neighbors = self.neo4j_store.get_entity_neighbors(entity, max_depth=1)

            # Get relationships
            relationships = self.neo4j_store.get_relationships(entity1=entity)

            return {
                'entity': entity,
                'found': True,
                'properties': properties,
                'neighbors': neighbors[:10],  # Limit neighbors
                'relationships': relationships,
                'neighbor_count': len(neighbors),
                'relationship_count': len(relationships)
            }

        except Exception as e:
            logger.error(f"Failed to get entity context: {e}")
            raise RuntimeError(f"Failed to retrieve entity context: {e}") from e

    def get_related_entities(
        self,
        entity: str,
        max_depth: int = 2,
        limit: int = 50
    ) -> Dict[str, Any]:
        """
        Get related entities and their relationships (delegates to Neo4jStore).

        Args:
            entity: Entity name
            max_depth: Maximum traversal depth
            limit: Maximum number of results

        Returns:
            Dictionary with nodes and edges
        """
        try:
            return self.neo4j_store.get_related_entities(entity, max_depth, limit)
        except Exception as e:
            logger.error(f"Failed to get related entities: {e}")
            raise RuntimeError(f"Failed to get related entities: {e}") from e

    def get_statistics(self) -> Dict[str, Any]:
        """
        Get graph database statistics.

        Returns:
            Dictionary with database statistics
        """
        try:
            return self.neo4j_store.get_statistics()
        except Exception as e:
            logger.error(f"Failed to get statistics: {e}")
            return {'error': str(e)}

    def close(self):
        """Close the Neo4j connection."""
        try:
            self.neo4j_store.close()
            logger.info("Neo4j connection closed")
        except Exception as e:
            logger.error(f"Failed to close connection: {e}")

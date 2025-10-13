"""
Basic usage examples for FINDDR RAG with Graph-RAG integration.

This script demonstrates how to initialize and use the RAG interfaces.
"""

import os
import sys
from pathlib import Path

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent.parent.parent))

def example_1_quick_setup():
    """Example 1: Quick setup with default configuration."""
    print("=" * 60)
    print("Example 1: Quick Setup")
    print("=" * 60)

    from finddr.rag import create_rag_from_graphrag

    try:
        # Create all RAG interfaces
        vector_rag, graph_rag, hybrid_rag, components = create_rag_from_graphrag(
            neo4j_uri="bolt://localhost:7687",
            neo4j_user="neo4j",
            neo4j_password="password",
            embedding_backend="hf",
            index_graph=False  # Set to True to index existing graph
        )

        print("✓ RAG interfaces created successfully!")
        print(f"✓ Neo4j connected: {components['neo4j_store'].uri}")
        print(f"✓ Embeddings backend: {components['embeddings_client'].backend}")

        # Get statistics
        stats = components['neo4j_adapter'].get_statistics()
        print(f"✓ Graph statistics: {stats}")

        # Cleanup
        components['neo4j_adapter'].close()

    except Exception as e:
        print(f"✗ Error: {e}")


def example_2_vector_search():
    """Example 2: Vector similarity search."""
    print("\n" + "=" * 60)
    print("Example 2: Vector Search")
    print("=" * 60)

    from finddr.rag import create_vector_rag_only

    try:
        vector_rag, components = create_vector_rag_only(
            neo4j_uri="bolt://localhost:7687",
            embedding_backend="hf"
        )

        print("✓ VectorRAG interface created")

        # Example query (will fail without indexed data, but shows the interface)
        print("\nAttempting vector search...")
        try:
            results = vector_rag.query(
                query_text="What is machine learning?",
                sources=["docs"],
                top_k=5
            )
            print(f"✓ Found {len(results)} results")
            for i, result in enumerate(results[:3], 1):
                print(f"  {i}. Score: {result['score']:.3f} - {result['text'][:100]}...")
        except Exception as e:
            print(f"  Note: {e}")
            print("  (This is expected if no documents are indexed)")

        # Cleanup
        components['neo4j_store'].close()

    except Exception as e:
        print(f"✗ Error: {e}")


def example_3_graph_traversal():
    """Example 3: Graph traversal and entity context."""
    print("\n" + "=" * 60)
    print("Example 3: Graph Traversal")
    print("=" * 60)

    from finddr.rag import create_graph_rag_only

    try:
        graph_rag, components = create_graph_rag_only(
            neo4j_uri="bolt://localhost:7687"
        )

        print("✓ GraphRAG interface created")

        # Get database statistics
        stats = components['neo4j_adapter'].get_statistics()
        print(f"\nDatabase Statistics:")
        print(f"  Total nodes: {stats.get('total_nodes', 0)}")
        print(f"  Total relationships: {stats.get('total_relationships', 0)}")

        # Execute a simple query
        print("\nExecuting Cypher query...")
        try:
            results = graph_rag.query(
                query_text="",
                context={
                    "cypher_query": "MATCH (n) RETURN n LIMIT 5",
                    "params": {}
                }
            )
            print(f"✓ Query returned {results['count']} records")
        except Exception as e:
            print(f"  Note: {e}")

        # Cleanup
        components['neo4j_adapter'].close()

    except Exception as e:
        print(f"✗ Error: {e}")


def example_4_hybrid_retrieval():
    """Example 4: Hybrid retrieval combining vector and graph."""
    print("\n" + "=" * 60)
    print("Example 4: Hybrid Retrieval")
    print("=" * 60)

    from finddr.rag import create_rag_from_graphrag

    try:
        vector_rag, graph_rag, hybrid_rag, components = create_rag_from_graphrag(
            neo4j_uri="bolt://localhost:7687",
            embedding_backend="hf"
        )

        print("✓ Hybrid RAG interface created")

        # Try different query types
        queries = [
            ("What is artificial intelligence?", "factual - should use vector"),
            ("How is X related to Y?", "relationship - should use graph")
        ]

        print("\nQuery routing examples:")
        for query, description in queries:
            print(f"\nQuery: '{query}'")
            print(f"Expected: {description}")

            try:
                result = hybrid_rag.query(
                    query_text=query,
                    sources=["docs"],
                    context={"use_hybrid": False}
                )
                print(f"✓ Routed to: {result['type']}")
            except Exception as e:
                print(f"  Note: {e}")

        # Cleanup
        components['neo4j_adapter'].close()

    except Exception as e:
        print(f"✗ Error: {e}")


def example_5_retrieval_adapter():
    """Example 5: Using the retrieval adapter directly."""
    print("\n" + "=" * 60)
    print("Example 5: Retrieval Adapter")
    print("=" * 60)

    from finddr.rag import create_rag_from_graphrag

    try:
        vector_rag, graph_rag, hybrid_rag, components = create_rag_from_graphrag(
            neo4j_uri="bolt://localhost:7687",
            embedding_backend="hf"
        )

        retrieval_adapter = components['retrieval_adapter']
        print("✓ Retrieval adapter accessed")

        # Show available strategies
        print("\nAvailable retrieval strategies:")
        strategies = retrieval_adapter.get_statistics()
        print(f"  {strategies}")

        # Demonstrate batch querying
        print("\nBatch query example:")
        queries = ["What is AI?", "What is ML?"]

        try:
            results = retrieval_adapter.batch_query(
                queries=queries,
                strategy="vector",
                k=5
            )
            for query, result in results.items():
                status = "success" if "error" not in result else f"failed: {result['error']}"
                print(f"  '{query}': {status}")
        except Exception as e:
            print(f"  Note: {e}")

        # Cleanup
        components['neo4j_adapter'].close()

    except Exception as e:
        print(f"✗ Error: {e}")


def example_6_environment_config():
    """Example 6: Using environment variables for configuration."""
    print("\n" + "=" * 60)
    print("Example 6: Environment Configuration")
    print("=" * 60)

    # Set environment variables
    os.environ["NEO4J_URI"] = "bolt://localhost:7687"
    os.environ["NEO4J_USER"] = "neo4j"
    os.environ["NEO4J_PASSWORD"] = "password"
    os.environ["EMBEDDING_BACKEND"] = "hf"

    from finddr.rag import create_rag_from_env

    try:
        vector_rag, graph_rag, hybrid_rag, components = create_rag_from_env()

        print("✓ RAG interfaces created from environment variables")
        print(f"  Neo4j URI: {os.getenv('NEO4J_URI')}")
        print(f"  Embedding backend: {os.getenv('EMBEDDING_BACKEND')}")

        # Cleanup
        components['neo4j_adapter'].close()

    except Exception as e:
        print(f"✗ Error: {e}")


def main():
    """Run all examples."""
    print("\n" + "=" * 60)
    print("FINDDR RAG Integration Examples")
    print("=" * 60)

    examples = [
        example_1_quick_setup,
        example_2_vector_search,
        example_3_graph_traversal,
        example_4_hybrid_retrieval,
        example_5_retrieval_adapter,
        example_6_environment_config
    ]

    for example in examples:
        try:
            example()
        except Exception as e:
            print(f"\n✗ Example failed with error: {e}")
            import traceback
            traceback.print_exc()

    print("\n" + "=" * 60)
    print("Examples completed!")
    print("=" * 60)
    print("\nNote: Some examples may show errors if:")
    print("  - Neo4j is not running")
    print("  - No data is indexed in the graph")
    print("  - Required packages are not installed")
    print("\nThese are expected and demonstrate error handling.")


if __name__ == "__main__":
    main()

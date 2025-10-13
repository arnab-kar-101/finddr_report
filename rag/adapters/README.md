# Graph-RAG Adapters

This directory contains adapter classes that bridge Graph-RAG components to FINDDR's abstract RAG interfaces.

## Adapters

### Neo4jGraphAdapter
**File**: `neo4j_adapter.py`

Adapts Graph-RAG's `Neo4jStore` to FINDDR's `GraphDatabase` interface.

```python
from finddr.rag.adapters import Neo4jGraphAdapter
from src.neo4j_store import Neo4jStore

neo4j_store = Neo4jStore(uri="bolt://localhost:7687", user="neo4j", password="password")
adapter = Neo4jGraphAdapter(neo4j_store)

# Use FINDDR interface methods
results = adapter.execute_query("MATCH (n) RETURN n LIMIT 10")
traversal = adapter.traverse("Tesla", "PRODUCES", depth=2)
context = adapter.get_entity_context("Tesla", ["name", "industry"])
```

### HybridVectorAdapter
**File**: `vector_adapter.py`

Adapts Graph-RAG's `HybridGraphStore` to FINDDR's `VectorStore` interface.

```python
from finddr.rag.adapters import HybridVectorAdapter
from src.hybrid_graph_store import HybridGraphStore

hybrid_store = HybridGraphStore(neo4j_store, embeddings_client)
adapter = HybridVectorAdapter(hybrid_store)

# Use FINDDR interface methods
query_vector = embeddings_client.embed_query("What is AI?")
results = adapter.search(query_vector, top_k=10)

# Or use convenience method
results = adapter.search_with_query_text("What is AI?", top_k=10)

# Full hybrid search
results = adapter.hybrid_search("Tesla electric vehicles", top_k=10, expand_graph=True)
```

### GraphRAGRetrievalAdapter
**File**: `retrieval_adapter.py`

Wraps Graph-RAG's `RetrievalEngine` for unified multi-strategy retrieval.

```python
from finddr.rag.adapters import GraphRAGRetrievalAdapter
from src.retrieval_engine import RetrievalEngine

retrieval_engine = RetrievalEngine(hybrid_store, query_processor)
adapter = GraphRAGRetrievalAdapter(retrieval_engine)

# Different retrieval strategies
vector_results = adapter.vector_query("What is AI?", k=10)
graph_results = adapter.graph_query("Tesla relationships", k=10)
hybrid_results = adapter.hybrid_query("Tesla electric vehicles", k=10)
adaptive_results = adapter.adaptive_query("How does X relate to Y?", k=10)

# Batch processing
queries = ["Query 1", "Query 2", "Query 3"]
batch_results = adapter.batch_query(queries, strategy="hybrid", k=5)
```

## Path Resolution

The adapters automatically handle path resolution to import Graph-RAG components:

```python
# This is done automatically in each adapter
_graphrag_path = Path(__file__).parent.parent.parent.parent / "graphrag_context" / "Graph-RAG"
sys.path.insert(0, str(_graphrag_path))
```

If you encounter import errors, verify that the Graph-RAG directory is located at:
```
/Users/arnabkar101/Documents/development/finddr-dev/Paper2Code/graphrag_context/Graph-RAG/
```

## Usage with Factory Functions

Instead of creating adapters manually, use the factory functions for automatic configuration:

```python
from finddr.rag import create_rag_from_graphrag

vector_rag, graph_rag, hybrid_rag, components = create_rag_from_graphrag(
    neo4j_uri="bolt://localhost:7687",
    neo4j_password="password",
    embedding_backend="hf"
)

# Adapters are available in components
neo4j_adapter = components['neo4j_adapter']
vector_adapter = components['vector_adapter']
retrieval_adapter = components['retrieval_adapter']
```

## Error Handling

All adapters include comprehensive error handling:

```python
try:
    adapter = Neo4jGraphAdapter(neo4j_store)
    results = adapter.execute_query("MATCH (n) RETURN n")
except TypeError as e:
    print(f"Invalid store type: {e}")
except RuntimeError as e:
    print(f"Query execution failed: {e}")
```

## Logging

Adapters use Python's logging module:

```python
import logging
logging.basicConfig(level=logging.DEBUG)

# Now adapter operations will log detailed information
adapter = Neo4jGraphAdapter(neo4j_store)
```

## See Also

- `../INTEGRATION_GUIDE.md` - Comprehensive integration guide
- `../INTEGRATION_SUMMARY.md` - Implementation summary
- `../factory.py` - Factory functions for creating RAG interfaces
- `../examples/basic_usage.py` - Usage examples

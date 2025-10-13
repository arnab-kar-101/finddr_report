# Graph-RAG Integration with FINDDR

This guide explains how to use the Graph-RAG integration adapters with FINDDR's RAG interfaces.

## Overview

The integration adapters bridge Graph-RAG's knowledge graph components with FINDDR's abstract RAG interfaces, enabling:

- **Vector Search**: Semantic similarity search using embeddings
- **Graph Traversal**: Relationship-based entity exploration
- **Hybrid Retrieval**: Combined vector + graph approaches
- **Adaptive Querying**: Automatic strategy selection based on query intent

## Architecture

```
FINDDR RAG Interfaces          Adapters                    Graph-RAG Components
━━━━━━━━━━━━━━━━━━━━          ━━━━━━━━                    ━━━━━━━━━━━━━━━━━━━━
VectorRAGInterface      <-->   HybridVectorAdapter   <-->  HybridGraphStore
GraphRAGInterface       <-->   Neo4jGraphAdapter     <-->  Neo4jStore
HybridRAGInterface      <-->   GraphRAGRetrievalAdapter    RetrievalEngine
```

## Quick Start

### 1. Basic Setup

```python
from finddr.rag import create_rag_from_graphrag

# Create all RAG interfaces at once
vector_rag, graph_rag, hybrid_rag, components = create_rag_from_graphrag(
    neo4j_uri="bolt://localhost:7687",
    neo4j_user="neo4j",
    neo4j_password="password",
    embedding_backend="hf",  # or "openai"
    index_graph=True  # Index existing graph on startup
)
```

### 2. Using Environment Variables

```python
import os
from finddr.rag import create_rag_from_env

# Set environment variables
os.environ["NEO4J_URI"] = "bolt://localhost:7687"
os.environ["NEO4J_USER"] = "neo4j"
os.environ["NEO4J_PASSWORD"] = "password"
os.environ["EMBEDDING_BACKEND"] = "hf"

# Create RAG interfaces
vector_rag, graph_rag, hybrid_rag, components = create_rag_from_env()
```

### 3. Individual Components

```python
from finddr.rag import create_vector_rag_only, create_graph_rag_only

# Create only vector RAG
vector_rag, components = create_vector_rag_only(
    neo4j_uri="bolt://localhost:7687",
    embedding_backend="hf"
)

# Create only graph RAG
graph_rag, components = create_graph_rag_only(
    neo4j_uri="bolt://localhost:7687"
)
```

## Usage Examples

### Vector Search

```python
# Query using semantic similarity
results = vector_rag.query(
    query_text="What are the applications of machine learning?",
    sources=["document_1", "document_2"],
    top_k=10
)

for result in results:
    print(f"Score: {result['score']:.3f}")
    print(f"Text: {result['text']}")
    print(f"Metadata: {result['metadata']}")
    print("---")
```

### Graph Traversal

```python
# Direct Cypher query
results = graph_rag.query(
    query_text="",
    context={
        "cypher_query": "MATCH (n:ORGANIZATION)-[r]->(m) RETURN n, r, m LIMIT 10",
        "params": {}
    }
)

# Traverse relationships
traversal_results = graph_rag.traverse_relationships(
    start_node="Tesla",
    relationship_type="PRODUCES",
    depth=2
)

print(f"Found {traversal_results['node_count']} nodes")
print(f"Found {traversal_results['relationship_count']} relationships")

# Get entity context
context = graph_rag.get_entity_context(
    entity="Tesla",
    context_fields=["name", "industry", "founded"]
)

print(f"Entity properties: {context['properties']}")
print(f"Neighbors: {len(context['neighbors'])} entities")
```

### Hybrid Retrieval

```python
# Automatic routing (vector vs graph)
results = hybrid_rag.query(
    query_text="How is Tesla related to electric vehicles?",
    sources=["docs"],
    context={"use_hybrid": False}  # Uses simple routing
)

print(f"Strategy used: {results['type']}")  # 'vector' or 'graph'

# True hybrid mode (combines vector + graph)
results = hybrid_rag.query(
    query_text="Tesla electric vehicle innovations",
    sources=["docs"],
    context={
        "use_hybrid": True,  # Enable true hybrid retrieval
        "top_k": 10
    }
)

print(f"Strategy used: {results['type']}")  # 'hybrid'
print(f"Nodes found: {len(results['results']['nodes'])}")
print(f"Edges found: {len(results['results']['edges'])}")
if results['results'].get('expanded_subgraph'):
    print(f"Subgraph: {results['results']['expanded_subgraph']}")
```

### Advanced Retrieval Adapter Usage

```python
# Access the retrieval adapter directly
retrieval_adapter = components['retrieval_adapter']

# Vector-only retrieval
vector_results = retrieval_adapter.vector_query(
    query="machine learning applications",
    k=10
)

# Graph-only retrieval
graph_results = retrieval_adapter.graph_query(
    query="Tesla relationships",
    context={"start_entity": "Tesla", "depth": 2},
    k=10
)

# Hybrid retrieval
hybrid_results = retrieval_adapter.hybrid_query(
    query="Tesla electric vehicles",
    k=10,
    expand_graph=True
)

# Adaptive retrieval (automatic strategy selection)
adaptive_results = retrieval_adapter.adaptive_query(
    query="How does Tesla compare to other EV manufacturers?",
    k=10
)

print(f"Strategy selected: {adaptive_results['strategy']}")

# Batch queries
queries = [
    "What is AI?",
    "What is machine learning?",
    "What is deep learning?"
]

batch_results = retrieval_adapter.batch_query(
    queries=queries,
    strategy="hybrid",
    k=5
)

for query, result in batch_results.items():
    print(f"{query}: {len(result.get('nodes', []))} results")
```

## Configuration Options

### Embedding Backends

#### HuggingFace (Default)
```python
vector_rag, graph_rag, hybrid_rag, components = create_rag_from_graphrag(
    embedding_backend="hf",
    embedding_model="sentence-transformers/all-MiniLM-L6-v2"  # Default
)
```

#### OpenAI
```python
import os
os.environ["OPENAI_API_KEY"] = "your-api-key"

vector_rag, graph_rag, hybrid_rag, components = create_rag_from_graphrag(
    embedding_backend="openai",
    embedding_model="text-embedding-ada-002"
)
```

### Vector Store Persistence

```python
# Save vector store on creation
vector_rag, graph_rag, hybrid_rag, components = create_rag_from_graphrag(
    vector_store_path="/path/to/vector/store",
    index_graph=True
)

# Load existing vector store
from finddr.rag import load_existing_vector_store

vector_rag, components = load_existing_vector_store(
    vector_store_path="/path/to/vector/store",
    neo4j_uri="bolt://localhost:7687"
)
```

### Redis Integration (Production)

```python
vector_rag, graph_rag, hybrid_rag, components = create_rag_from_graphrag(
    use_redis=True,
    redis_url="redis://localhost:6379"
)
```

## Adapter Details

### Neo4jGraphAdapter

Wraps `Neo4jStore` to implement FINDDR's `GraphDatabase` interface.

**Methods:**
- `execute_query(query, params)` - Execute Cypher queries
- `traverse(start_node, relationship_type, depth)` - Traverse relationships
- `get_entity_context(entity, fields)` - Get entity information
- `get_statistics()` - Get database statistics

### HybridVectorAdapter

Wraps `HybridGraphStore` to implement FINDDR's `VectorStore` interface.

**Methods:**
- `search(query_vector, top_k, **kwargs)` - Vector similarity search
- `add_documents(documents, embeddings)` - Add documents to store
- `search_with_query_text(query, top_k)` - Convenience method
- `hybrid_search(query, top_k, expand_graph)` - Full hybrid search

### GraphRAGRetrievalAdapter

Wraps `RetrievalEngine` for unified retrieval across strategies.

**Methods:**
- `vector_query(query, k)` - Vector-only retrieval
- `graph_query(query, context, k)` - Graph-only retrieval
- `hybrid_query(query, k)` - Hybrid retrieval
- `adaptive_query(query, k)` - Adaptive strategy selection
- `batch_query(queries, strategy, k)` - Batch processing

## Component Access

The `components` dictionary returned by factory functions contains all underlying Graph-RAG components:

```python
vector_rag, graph_rag, hybrid_rag, components = create_rag_from_graphrag(...)

# Access Graph-RAG components directly
neo4j_store = components['neo4j_store']
embeddings_client = components['embeddings_client']
hybrid_store = components['hybrid_store']
query_processor = components['query_processor']
retrieval_engine = components['retrieval_engine']

# Access adapters
neo4j_adapter = components['neo4j_adapter']
vector_adapter = components['vector_adapter']
retrieval_adapter = components['retrieval_adapter']

# Use them directly if needed
stats = neo4j_store.get_statistics()
print(f"Total nodes: {stats['total_nodes']}")

# Get embedding dimension
dim = embeddings_client.get_embedding_dimension()
print(f"Embedding dimension: {dim}")
```

## Error Handling

```python
try:
    vector_rag, graph_rag, hybrid_rag, components = create_rag_from_graphrag(
        neo4j_uri="bolt://localhost:7687",
        neo4j_password="wrong_password"
    )
except Exception as e:
    print(f"Failed to initialize RAG: {e}")

# Query with error handling
try:
    results = vector_rag.query("What is AI?", sources=["docs"])
except RuntimeError as e:
    print(f"Query failed: {e}")
```

## Best Practices

1. **Environment Variables**: Use environment variables for credentials
2. **Connection Pooling**: Reuse the same RAG instances across requests
3. **Vector Store Persistence**: Save indexed graphs to avoid re-indexing
4. **Error Handling**: Wrap queries in try-except blocks
5. **Resource Cleanup**: Close connections when done

```python
# Good: Connection cleanup
vector_rag, graph_rag, hybrid_rag, components = create_rag_from_graphrag(...)

try:
    # Use RAG interfaces
    results = vector_rag.query("query", ["sources"])
finally:
    # Clean up
    components['neo4j_adapter'].close()
```

## Troubleshooting

### Import Errors
If you see import errors for Graph-RAG components:
```python
# The adapters should handle path resolution automatically
# But if issues persist, manually add to path:
import sys
from pathlib import Path

graphrag_path = Path(__file__).parent.parent / "graphrag_context" / "Graph-RAG"
sys.path.insert(0, str(graphrag_path))
```

### Connection Issues
```python
# Test Neo4j connection
from src.neo4j_store import create_neo4j_store

try:
    store = create_neo4j_store(
        uri="bolt://localhost:7687",
        user="neo4j",
        password="password"
    )
    print("Connected successfully!")
except Exception as e:
    print(f"Connection failed: {e}")
```

### Embedding Issues
```python
# Test embeddings
from src.embeddings_client import create_embeddings_client

client = create_embeddings_client(backend="hf")
embedding = client.embed_query("test")
print(f"Embedding dimension: {len(embedding)}")
```

## Example: Complete Workflow

```python
import os
from finddr.rag import create_rag_from_graphrag

# 1. Set up environment
os.environ["NEO4J_URI"] = "bolt://localhost:7687"
os.environ["NEO4J_PASSWORD"] = "password"

# 2. Initialize RAG interfaces
vector_rag, graph_rag, hybrid_rag, components = create_rag_from_graphrag(
    embedding_backend="hf",
    vector_store_path="./vector_store",
    index_graph=True
)

# 3. Vector search
print("=== Vector Search ===")
vector_results = vector_rag.query(
    "machine learning applications",
    sources=["docs"],
    top_k=5
)
for r in vector_results:
    print(f"- {r['text'][:100]}... (score: {r['score']:.3f})")

# 4. Graph traversal
print("\n=== Graph Traversal ===")
graph_results = graph_rag.traverse_relationships(
    start_node="Tesla",
    relationship_type="*",
    depth=2
)
print(f"Found {graph_results['node_count']} related entities")

# 5. Hybrid retrieval
print("\n=== Hybrid Retrieval ===")
hybrid_results = hybrid_rag.query(
    "Tesla electric vehicle technology",
    sources=["docs"],
    context={"use_hybrid": True, "top_k": 10}
)
print(f"Strategy: {hybrid_results['type']}")
print(f"Nodes: {len(hybrid_results['results']['nodes'])}")
print(f"Edges: {len(hybrid_results['results']['edges'])}")

# 6. Cleanup
components['neo4j_adapter'].close()
print("\nDone!")
```

## Integration with FINDDR Workflows

The RAG interfaces can be used in FINDDR's planning, analyzing, and coding stages:

```python
from finddr.rag import create_rag_from_env

# Initialize once
vector_rag, graph_rag, hybrid_rag, components = create_rag_from_env()

# Use in planning stage
def plan_implementation(requirements):
    # Search for relevant code patterns
    patterns = vector_rag.query(requirements, sources=["code_patterns"])
    return patterns

# Use in analysis stage
def analyze_dependencies(module_name):
    # Traverse dependency graph
    deps = graph_rag.traverse_relationships(
        start_node=module_name,
        relationship_type="DEPENDS_ON",
        depth=3
    )
    return deps

# Use in coding stage
def generate_code(specification):
    # Hybrid search for examples and context
    context = hybrid_rag.query(
        specification,
        sources=["examples"],
        context={"use_hybrid": True}
    )
    return context
```

## API Reference

See the docstrings in:
- `/Users/arnabkar101/Documents/development/finddr-dev/Paper2Code/finddr/rag/adapters/neo4j_adapter.py`
- `/Users/arnabkar101/Documents/development/finddr-dev/Paper2Code/finddr/rag/adapters/vector_adapter.py`
- `/Users/arnabkar101/Documents/development/finddr-dev/Paper2Code/finddr/rag/adapters/retrieval_adapter.py`
- `/Users/arnabkar101/Documents/development/finddr-dev/Paper2Code/finddr/rag/factory.py`

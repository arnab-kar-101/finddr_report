# Graph-RAG + FINDDR Quick Start

## Installation

Ensure you have the required dependencies:
```bash
pip install neo4j faiss-cpu sentence-transformers langchain langchain-huggingface langchain-openai
```

## 1-Minute Setup

```python
from finddr.rag import create_rag_from_graphrag

# Create all RAG interfaces
vector_rag, graph_rag, hybrid_rag, components = create_rag_from_graphrag(
    neo4j_uri="bolt://localhost:7687",
    neo4j_user="neo4j",
    neo4j_password="password",
    embedding_backend="hf",
    index_graph=True
)

# Use them!
results = hybrid_rag.query("What is AI?", ["docs"])
```

## Common Operations

### Vector Search
```python
results = vector_rag.query(
    query_text="machine learning applications",
    sources=["document_1"],
    top_k=10
)
```

### Graph Traversal
```python
results = graph_rag.traverse_relationships(
    start_node="Tesla",
    relationship_type="PRODUCES",
    depth=2
)
```

### Hybrid Retrieval
```python
results = hybrid_rag.query(
    query_text="Tesla electric vehicles",
    sources=["docs"],
    context={"use_hybrid": True, "top_k": 10}
)
```

### Adaptive Query
```python
retrieval_adapter = components['retrieval_adapter']
results = retrieval_adapter.adaptive_query("How does X relate to Y?", k=10)
```

## Environment Variables Setup

```bash
export NEO4J_URI="bolt://localhost:7687"
export NEO4J_USER="neo4j"
export NEO4J_PASSWORD="password"
export EMBEDDING_BACKEND="hf"
```

```python
from finddr.rag import create_rag_from_env
vector_rag, graph_rag, hybrid_rag, components = create_rag_from_env()
```

## File Locations

- **Adapters**: `/Users/arnabkar101/Documents/development/finddr-dev/Paper2Code/finddr/rag/adapters/`
- **Factory**: `/Users/arnabkar101/Documents/development/finddr-dev/Paper2Code/finddr/rag/factory.py`
- **Examples**: `/Users/arnabkar101/Documents/development/finddr-dev/Paper2Code/finddr/rag/examples/basic_usage.py`
- **Full Guide**: `/Users/arnabkar101/Documents/development/finddr-dev/Paper2Code/finddr/rag/INTEGRATION_GUIDE.md`

## Run Examples

```bash
cd /Users/arnabkar101/Documents/development/finddr-dev/Paper2Code
python -m finddr.rag.examples.basic_usage
```

## Troubleshooting

**Connection Error?**
- Ensure Neo4j is running: `docker run -p 7687:7687 -p 7474:7474 neo4j`
- Check credentials in environment variables

**Import Error?**
- Verify Graph-RAG is at: `graphrag_context/Graph-RAG/`
- Adapters handle path resolution automatically

**Empty Results?**
- Index the graph: `index_graph=True`
- Ensure data is loaded in Neo4j

## Next Steps

1. Read the full guide: `INTEGRATION_GUIDE.md`
2. Review implementation: `INTEGRATION_SUMMARY.md`
3. Check examples: `examples/basic_usage.py`
4. Explore adapters: `adapters/README.md`

# Reverse Labeling System for Document Relevance

This system performs reverse labeling of document sections to identify their relevance for specific report sections, using RAG (Retrieval-Augmented Generation) and reranking.

## Overview

The system:
1. Parses structured documents (DoclingDocument JSON format)
2. Ingests them into LightRAG with section metadata
3. Uses questions from `complete_rag_questions.md` to query relevant content
4. Reranks results using Mixbread AI reranker (or local fallback)
5. Assigns relevance scores to document paragraphs for each report section
6. Outputs a CSV mapping of paragraph → report section relevance

## Architecture

```
Document (10.json)
    ↓
Document Parser → Enriched Chunks (text + metadata)
    ↓
LightRAG → Vector + Graph Storage
    ↓
Question Parser → Questions by Report Section
    ↓
RAG Retrieval → Retrieved Contexts
    ↓
Reranker (Mixbread) → Relevance Scores
    ↓
CSV Output (paragraph_id, page, section, report_section, score)
```

## Components

### 1. `document_parser.py`
Parses DoclingDocument JSON format:
- Extracts text chunks with page, section, bbox metadata
- Tracks section hierarchy
- Creates enriched chunks for RAG ingestion

### 2. `lightrag_integration.py`
LightRAG wrapper:
- Custom text ingestion with metadata
- Query interface with multiple modes (naive, local, global, hybrid)
- Context retrieval for reranking

### 3. `reranker.py`
Reranking functionality:
- **MixbreadReranker**: Integration with Mixbread AI API
- **LocalReranker**: Simple fallback using Jaccard similarity

### 4. `question_parser.py`
Parses `complete_rag_questions.md`:
- Extracts base and nested questions
- Maps questions to report sections
- Provides query type metadata ([V], [G], [H], [C])

### 5. `reverse_labeling_pipeline.py`
Main pipeline orchestrator:
- Coordinates all components
- Scores chunk relevance for each report section
- Generates CSV output with mappings

### 6. `hybrid_rag_placeholder.py`
Placeholder for future hybrid RAG combining:
- Text chunks with metadata
- Table identifiers
- Knowledge graph triples (entity-relationship-entity)

## Setup

### Requirements

```bash
pip install -r requirements.txt
```

### Environment Variables

Create a `.env` file:

#### Option 1: OpenAI API (Default)

```bash
# OpenAI API (for LLM and Embeddings)
OPENAI_API_KEY=your_openai_key

# LLM Configuration
LLM_MODEL=gpt-4o-mini
LLM_BASE_URL=https://api.openai.com/v1  # Optional

# Embedding Configuration
EMBEDDING_MODEL=text-embedding-3-small
EMBEDDING_DIM=1536
```

#### Option 2: Hugging Face Inference API

```bash
# Hugging Face Inference API
HF_TOKEN=hf_xxxxxxxxxxxxxxxxxxxxx
USE_HF_INFERENCE=true

# Model Configuration
HF_LLM_MODEL=deepseek-ai/DeepSeek-V3-0324
HF_EMBED_MODEL=sentence-transformers/all-MiniLM-L6-v2
HF_EMBED_DIM=384
```

See [HF_INFERENCE_GUIDE.md](HF_INFERENCE_GUIDE.md) for detailed Hugging Face setup.

# Mixbread Reranker (Optional)
RERANK_API_KEY=your_mixbread_key
RERANK_MODEL=mixedbread-ai/mxbai-rerank-base-v2
RERANK_BASE_URL=https://api.mixedbread.ai/v1
RERANK_TOP_N=10

# RAG Configuration
RAG_TOP_K=20
RAG_CHUNK_TOP_K=10
```

## Usage

### Step 1: Parse and Test Document

```bash
python document_parser.py ../context/data/10.json
```

### Step 2: Test LightRAG Integration

```bash
python lightrag_integration.py
```

### Step 3: Test Reranker

```bash
python reranker.py
```

### Step 4: Test Question Parser

```bash
python question_parser.py
```

### Step 5: Run Full Pipeline

```bash
# Use local reranker (no API key needed)
python reverse_labeling_pipeline.py ../context/data/10.json

# Or with Mixbread reranker (set RERANK_API_KEY first)
python reverse_labeling_pipeline.py ../context/data/10.json
```

### Step 6: View Hybrid RAG Demo

```bash
python hybrid_rag_placeholder.py
```

## Output

The pipeline generates a CSV file in `output/` with the following structure:

| Column | Description |
|--------|-------------|
| `chunk_id` | Unique identifier for text chunk (e.g., `text_123`) |
| `page_no` | Page number in original document |
| `section` | Section hierarchy in original document |
| `text` | Text content (truncated) |
| `report_section` | Target report section (e.g., "Financial Performance") |
| `max_relevance_score` | Highest relevance score across all questions |
| `avg_relevance_score` | Average relevance score |
| `num_relevant_questions` | Number of questions with score > threshold |
| `relevant_questions` | Comma-separated question codes (e.g., "Q2.1.1, Q2.4.1") |

## Report Sections

The system maps to these report sections:

1. **Executive Summary**
2. **Company Overview**
3. **Financial Performance**
4. **Business Analysis**
5. **Risk Factors**
6. **Corporate Governance**
7. **Future Outlook**

## Question Types

Questions are classified by query type:
- **[V]**: VectorRAG (Factual extraction)
- **[G]**: GraphRAG (Contextual/relational)
- **[H]**: Hybrid (Both VectorRAG and GraphRAG)
- **[C]**: Calculated (Requires computation)

## Configuration

Edit `config.py` to customize:
- File paths
- Model settings
- Report sections
- Relevance thresholds
- Batch sizes

## Performance Optimization

For large documents:

1. **Increase batch size** in `reverse_labeling_pipeline.py`:
   ```python
   pipeline = ReverseLabelingPipeline(
       document_json=document_json,
       batch_size=50,  # Process more chunks at once
   )
   ```

2. **Use only base questions** (default behavior):
   - Reduces API calls by ~80%
   - Base questions capture main topics

3. **Adjust relevance threshold**:
   ```python
   await pipeline.run_full_pipeline(relevance_threshold=0.5)
   ```

4. **Use local reranker** for testing:
   ```python
   pipeline = ReverseLabelingPipeline(
       use_mixbread=False,  # No API calls
   )
   ```

## Future Enhancements

### Hybrid RAG Integration

The `hybrid_rag_placeholder.py` module provides a template for:

1. **Text Chunks**: With section metadata and relevance scores
2. **Table Metadata**: Position, headers, financial data flags
3. **Knowledge Graph**: Entity-relationship triples with provenance

To implement:
- Integrate with Neo4j for graph storage
- Use structured DB (Postgres) for table metadata
- Combine vector search + graph traversal for retrieval

### Advanced Reranking

- Fine-tune reranker on domain-specific data
- Multi-stage reranking (coarse → fine)
- Context-aware reranking (consider section hierarchy)

### Question Expansion

- Use LLM to generate question variations
- Include nested questions for deeper analysis
- Multi-hop reasoning across questions

## Troubleshooting

### API Key Issues

If you see authentication errors:
```bash
export OPENAI_API_KEY=your_key
export RERANK_API_KEY=your_mixbread_key
```

### LightRAG Storage Issues

Clear old storage:
```bash
rm -rf reverse_labeling/output/lightrag_storage/*
```

### Memory Issues

For very large documents:
- Reduce `batch_size`
- Process sections separately
- Use streaming ingestion

## License

[Your License Here]

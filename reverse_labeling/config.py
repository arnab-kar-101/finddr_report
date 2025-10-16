"""
Configuration for reverse labeling system
"""
import os
from pathlib import Path

# Paths
PROJECT_ROOT = Path(__file__).parent.parent
DATA_DIR = PROJECT_ROOT / "context" / "data"
QUESTIONS_FILE = PROJECT_ROOT / "context" / "preprocessing_context" / "complete_rag_questions.md"
OUTPUT_DIR = PROJECT_ROOT / "reverse_labeling" / "output"
LIGHTRAG_DIR = OUTPUT_DIR / "lightrag_storage"

# Create directories
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
LIGHTRAG_DIR.mkdir(parents=True, exist_ok=True)

# Backend Selection
USE_HF_INFERENCE = os.getenv("USE_HF_INFERENCE", "false").lower() == "true"

# OpenAI Configuration
LLM_MODEL = os.getenv("LLM_MODEL", "gpt-4o-mini")
LLM_API_KEY = os.getenv("OPENAI_API_KEY", "")
LLM_BASE_URL = os.getenv("LLM_BASE_URL", None)

EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL", "text-embedding-3-small")
EMBEDDING_DIM = int(os.getenv("EMBEDDING_DIM", "1536"))
EMBEDDING_API_KEY = os.getenv("OPENAI_API_KEY", "")
EMBEDDING_BASE_URL = os.getenv("EMBEDDING_BASE_URL", None)

# Hugging Face Inference API Configuration
HF_TOKEN = os.getenv("HF_TOKEN", "")
HF_LLM_MODEL = os.getenv("HF_LLM_MODEL", "deepseek-ai/DeepSeek-V3-0324")
HF_EMBED_MODEL = os.getenv("HF_EMBED_MODEL", "sentence-transformers/all-MiniLM-L6-v2")
HF_EMBED_DIM = int(os.getenv("HF_EMBED_DIM", "384"))

# Reranker Configuration (mixbread)
RERANK_MODEL = os.getenv("RERANK_MODEL", "mixedbread-ai/mxbai-rerank-base-v2")
RERANK_API_KEY = os.getenv("RERANK_API_KEY", "")
RERANK_BASE_URL = os.getenv("RERANK_BASE_URL", "https://api.mixedbread.ai/v1")
RERANK_TOP_N = int(os.getenv("RERANK_TOP_N", "10"))

# RAG Configuration
RAG_TOP_K = int(os.getenv("RAG_TOP_K", "20"))
RAG_CHUNK_TOP_K = int(os.getenv("RAG_CHUNK_TOP_K", "10"))

# Report sections from sample008.docx (to be extracted)
REPORT_SECTIONS = [
    "Executive Summary",
    "Company Overview",
    "Financial Performance",
    "Business Analysis",
    "Risk Factors",
    "Corporate Governance",
    "Future Outlook"
]

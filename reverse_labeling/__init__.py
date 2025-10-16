"""
Reverse Labeling System for Document Relevance

This package provides tools for reverse labeling document sections
with their relevance to specific report sections.
"""

__version__ = "0.1.0"

from .document_parser import DoclingDocumentParser, parse_document
from .lightrag_integration import LightRAGManager
from .reranker import MixbreadReranker, LocalReranker
from .question_parser import QuestionParser
from .reverse_labeling_pipeline import ReverseLabelingPipeline
from .hybrid_rag_placeholder import HybridRAGStore, create_dummy_hybrid_rag

__all__ = [
    "DoclingDocumentParser",
    "parse_document",
    "LightRAGManager",
    "MixbreadReranker",
    "LocalReranker",
    "QuestionParser",
    "ReverseLabelingPipeline",
    "HybridRAGStore",
    "create_dummy_hybrid_rag",
]

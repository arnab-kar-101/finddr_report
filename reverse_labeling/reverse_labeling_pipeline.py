"""
Main pipeline for reverse labeling documents with report section relevance
"""
import asyncio
import csv
from typing import List, Dict, Any
from pathlib import Path
from datetime import datetime

from document_parser import DoclingDocumentParser
from lightrag_integration import LightRAGManager
from reranker import MixbreadReranker, LocalReranker
from question_parser import QuestionParser
from config import DATA_DIR, OUTPUT_DIR, REPORT_SECTIONS


class ReverseLabelingPipeline:
    """Pipeline for reverse labeling documents"""

    def __init__(
        self,
        document_json: str,
        use_mixbread: bool = True,
        use_hf_inference: bool = False,
        batch_size: int = 10,
    ):
        self.document_json = document_json
        self.use_mixbread = use_mixbread
        self.use_hf_inference = use_hf_inference
        self.batch_size = batch_size

        # Components
        self.doc_parser = None
        self.rag_manager = None
        self.reranker = None
        self.question_parser = None

        # Data
        self.enriched_chunks = []
        self.questions_by_section = {}
        self.relevance_results = []

    async def initialize(self):
        """Initialize all components"""
        print("Initializing pipeline...")

        # Parse document
        print(f"Parsing document: {self.document_json}")
        self.doc_parser = DoclingDocumentParser(self.document_json)
        self.enriched_chunks = self.doc_parser.create_enriched_chunks()
        print(f"  Extracted {len(self.enriched_chunks)} chunks")

        # Initialize RAG
        print("Initializing LightRAG...")
        self.rag_manager = LightRAGManager(use_hf_inference=self.use_hf_inference)
        await self.rag_manager.initialize()

        # Initialize reranker
        print("Initializing reranker...")
        if self.use_mixbread:
            try:
                self.reranker = MixbreadReranker()
                print("  Using Mixbread reranker")
            except Exception as e:
                print(f"  Mixbread initialization failed: {e}")
                print("  Falling back to local reranker")
                self.reranker = LocalReranker()
        else:
            self.reranker = LocalReranker()
            print("  Using local reranker")

        # Parse questions
        print("Parsing questions...")
        self.question_parser = QuestionParser()
        self.question_parser.parse()
        self.questions_by_section = self.question_parser.map_to_report_sections()

        total_questions = sum(
            len(questions) for questions in self.questions_by_section.values()
        )
        print(f"  Loaded {total_questions} questions across {len(REPORT_SECTIONS)} sections")

        print("Pipeline initialized successfully\n")

    async def ingest_documents(self):
        """Ingest documents into LightRAG"""
        print("Ingesting documents into LightRAG...")
        await self.rag_manager.ingest_documents(self.enriched_chunks)
        print("Document ingestion complete\n")

    async def score_chunk_relevance(
        self,
        chunk: Dict[str, Any],
        questions: List[Any],
    ) -> List[Dict[str, Any]]:
        """
        Score chunk relevance for a list of questions

        Args:
            chunk: Enriched chunk with text and metadata
            questions: List of Question objects

        Returns:
            List of relevance scores for each question
        """
        scores = []

        # Prepare documents for reranking (all questions)
        query_texts = [q.question_text for q in questions]
        chunk_text = chunk["original_text"]

        # Create multiple copies of chunk for reranking against each question
        documents = [chunk_text] * len(query_texts)

        # Score each question
        for i, question in enumerate(questions):
            try:
                # Use reranker
                if isinstance(self.reranker, MixbreadReranker):
                    results = await self.reranker.rerank(
                        query=question.question_text,
                        documents=[chunk_text],
                        top_n=1,
                    )
                    score = results[0].relevance_score if results else 0.0
                else:
                    results = await self.reranker.rerank(
                        query=question.question_text,
                        documents=[chunk_text],
                        top_n=1,
                    )
                    score = results[0].relevance_score if results else 0.0

                scores.append(
                    {
                        "question_id": question.question_id,
                        "question_code": question.question_code,
                        "question_text": question.question_text,
                        "relevance_score": score,
                    }
                )

            except Exception as e:
                print(f"  Error scoring question {question.question_id}: {e}")
                scores.append(
                    {
                        "question_id": question.question_id,
                        "question_code": question.question_code,
                        "question_text": question.question_text,
                        "relevance_score": 0.0,
                    }
                )

        return scores

    async def process_chunks_for_section(
        self,
        report_section: str,
        relevance_threshold: float = 0.5,
    ):
        """
        Process all chunks and score their relevance for a report section

        Args:
            report_section: Name of report section (e.g., "Financial Performance")
            relevance_threshold: Minimum score to consider relevant
        """
        print(f"\nProcessing report section: {report_section}")

        questions = self.questions_by_section.get(report_section, [])
        if not questions:
            print(f"  No questions found for {report_section}")
            return

        # Use only base questions for efficiency
        base_questions = [q for q in questions if q.is_base]
        print(f"  Using {len(base_questions)} base questions")

        # Process chunks in batches
        total_chunks = len(self.enriched_chunks)
        print(f"  Processing {total_chunks} chunks...")

        for i in range(0, total_chunks, self.batch_size):
            batch = self.enriched_chunks[i : i + self.batch_size]

            for chunk in batch:
                chunk_id = chunk["metadata"]["chunk_id"]

                # Score chunk for all questions
                question_scores = await self.score_chunk_relevance(
                    chunk, base_questions
                )

                # Filter by threshold
                relevant_questions = [
                    q for q in question_scores if q["relevance_score"] >= relevance_threshold
                ]

                if relevant_questions:
                    # Calculate aggregate score
                    max_score = max(q["relevance_score"] for q in relevant_questions)
                    avg_score = sum(
                        q["relevance_score"] for q in relevant_questions
                    ) / len(relevant_questions)

                    # Store result
                    result = {
                        "chunk_id": chunk_id,
                        "page_no": chunk["metadata"]["page_no"],
                        "section": chunk["metadata"]["section"],
                        "text": chunk["original_text"][:200],  # Truncate for CSV
                        "report_section": report_section,
                        "max_relevance_score": max_score,
                        "avg_relevance_score": avg_score,
                        "num_relevant_questions": len(relevant_questions),
                        "relevant_questions": ", ".join(
                            [q["question_code"] for q in relevant_questions]
                        ),
                    }
                    self.relevance_results.append(result)

            print(f"  Processed {min(i + self.batch_size, total_chunks)}/{total_chunks} chunks")

    async def run_full_pipeline(self, relevance_threshold: float = 0.5):
        """Run the complete reverse labeling pipeline"""
        print("\n" + "=" * 80)
        print("STARTING REVERSE LABELING PIPELINE")
        print("=" * 80)

        start_time = datetime.now()

        # Step 1: Initialize
        await self.initialize()

        # Step 2: Ingest documents
        await self.ingest_documents()

        # Step 3: Process each report section
        print("\n" + "=" * 80)
        print("PROCESSING REPORT SECTIONS")
        print("=" * 80)

        for report_section in REPORT_SECTIONS:
            await self.process_chunks_for_section(
                report_section, relevance_threshold
            )

        # Step 4: Save results
        print("\n" + "=" * 80)
        print("SAVING RESULTS")
        print("=" * 80)

        self.save_results_to_csv()

        end_time = datetime.now()
        duration = (end_time - start_time).total_seconds()

        print(f"\n{'=' * 80}")
        print("PIPELINE COMPLETE")
        print("=" * 80)
        print(f"Total time: {duration:.2f} seconds")
        print(f"Total relevance mappings: {len(self.relevance_results)}")
        print()

    def save_results_to_csv(self):
        """Save relevance results to CSV"""
        output_file = OUTPUT_DIR / f"relevance_mapping_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"

        print(f"Saving results to: {output_file}")

        with open(output_file, "w", newline="", encoding="utf-8") as f:
            if not self.relevance_results:
                print("  No results to save")
                return

            writer = csv.DictWriter(f, fieldnames=self.relevance_results[0].keys())
            writer.writeheader()
            writer.writerows(self.relevance_results)

        print(f"  Saved {len(self.relevance_results)} rows")

    async def cleanup(self):
        """Cleanup resources"""
        if self.rag_manager:
            await self.rag_manager.finalize()


async def main():
    """Main entry point"""
    import sys

    # Get document path
    if len(sys.argv) > 1:
        document_json = sys.argv[1]
    else:
        document_json = str(DATA_DIR / "10.json")

    print(f"Processing document: {document_json}")

    # Create and run pipeline
    pipeline = ReverseLabelingPipeline(
        document_json=document_json,
        use_mixbread=False,  # Set to True to use Mixbread API
        batch_size=5,  # Small batch for testing
    )

    try:
        await pipeline.run_full_pipeline(relevance_threshold=0.3)
    except KeyboardInterrupt:
        print("\n\nPipeline interrupted by user")
    except Exception as e:
        print(f"\n\nPipeline failed with error: {e}")
        import traceback
        traceback.print_exc()
    finally:
        await pipeline.cleanup()


if __name__ == "__main__":
    asyncio.run(main())

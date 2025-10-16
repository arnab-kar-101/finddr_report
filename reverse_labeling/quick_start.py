#!/usr/bin/env python3
"""
Quick start script to test individual components

Usage:
    python quick_start.py [component]

Components:
    parser      - Test document parser
    rag         - Test LightRAG integration
    reranker    - Test reranker
    questions   - Test question parser
    hybrid      - Test hybrid RAG placeholder
    all         - Test all components
"""
import sys
import asyncio


async def test_parser():
    """Test document parser"""
    print("\n" + "=" * 80)
    print("TESTING DOCUMENT PARSER")
    print("=" * 80)

    from document_parser import parse_document
    from config import DATA_DIR

    doc_path = DATA_DIR / "10.json"
    parser = parse_document(str(doc_path))

    print(f"\nDocument: {parser.doc.get('name')}")
    print(f"Total pages: {len(parser.pages)}")
    print(f"Total texts: {len(parser.texts)}")
    print(f"Total tables: {len(parser.tables)}")

    chunks = parser.extract_text_chunks()
    print(f"\nExtracted {len(chunks)} text chunks")

    print("\nSample chunks (first 3):")
    for i, chunk in enumerate(chunks[:3]):
        print(f"\n{i+1}. [Page {chunk.page_no}] [{chunk.label}]")
        print(f"   Section: {chunk.section or 'No section'}")
        print(f"   Text: {chunk.text[:100]}...")

    print("\n✓ Document parser test complete")


async def test_rag():
    """Test LightRAG integration"""
    print("\n" + "=" * 80)
    print("TESTING LIGHTRAG INTEGRATION")
    print("=" * 80)

    from lightrag_integration import test_lightrag

    await test_lightrag()
    print("\n✓ LightRAG test complete")


async def test_reranker():
    """Test reranker"""
    print("\n" + "=" * 80)
    print("TESTING RERANKER")
    print("=" * 80)

    from reranker import test_reranker

    await test_reranker()
    print("\n✓ Reranker test complete")


def test_questions():
    """Test question parser"""
    print("\n" + "=" * 80)
    print("TESTING QUESTION PARSER")
    print("=" * 80)

    from question_parser import test_parser

    test_parser()
    print("\n✓ Question parser test complete")


def test_hybrid():
    """Test hybrid RAG placeholder"""
    print("\n" + "=" * 80)
    print("TESTING HYBRID RAG PLACEHOLDER")
    print("=" * 80)

    from hybrid_rag_placeholder import demo_hybrid_rag

    demo_hybrid_rag()
    print("\n✓ Hybrid RAG test complete")


async def test_all():
    """Test all components"""
    print("\n" + "=" * 80)
    print("TESTING ALL COMPONENTS")
    print("=" * 80)

    try:
        await test_parser()
    except Exception as e:
        print(f"✗ Parser test failed: {e}")

    try:
        await test_rag()
    except Exception as e:
        print(f"✗ RAG test failed: {e}")

    try:
        await test_reranker()
    except Exception as e:
        print(f"✗ Reranker test failed: {e}")

    try:
        test_questions()
    except Exception as e:
        print(f"✗ Questions test failed: {e}")

    try:
        test_hybrid()
    except Exception as e:
        print(f"✗ Hybrid test failed: {e}")


def show_usage():
    """Show usage information"""
    print(__doc__)


async def main():
    """Main entry point"""
    if len(sys.argv) < 2:
        show_usage()
        return

    component = sys.argv[1].lower()

    if component == "parser":
        await test_parser()
    elif component == "rag":
        await test_rag()
    elif component == "reranker":
        await test_reranker()
    elif component == "questions":
        test_questions()
    elif component == "hybrid":
        test_hybrid()
    elif component == "all":
        await test_all()
    else:
        print(f"Unknown component: {component}")
        show_usage()


if __name__ == "__main__":
    asyncio.run(main())

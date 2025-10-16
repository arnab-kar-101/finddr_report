#!/usr/bin/env python3
"""
Example comparing OpenAI vs Hugging Face Inference API

This demonstrates how to switch between the two backends.
"""
import asyncio
import os


async def example_openai():
    """Example using OpenAI API"""
    print("\n" + "=" * 80)
    print("EXAMPLE 1: OpenAI API")
    print("=" * 80)

    # Check for API key
    if not os.getenv("OPENAI_API_KEY"):
        print("⚠️  OPENAI_API_KEY not set. Skipping OpenAI example.")
        return

    from lightrag_integration import LightRAGManager

    # Initialize with OpenAI (default)
    manager = LightRAGManager(use_hf_inference=False)

    try:
        await manager.initialize()
        print("\n✓ OpenAI backend initialized successfully")

        # Test query
        sample_docs = [
            {
                "text": "[Page 1] [Section: Financial Performance]\nRevenue increased by 25% year over year to $10.5 billion.",
                "metadata": {"page_no": 1, "section": "Financial Performance"},
            }
        ]

        await manager.ingest_documents(sample_docs)
        print("✓ Sample document ingested")

        result = await manager.query("What was the revenue growth?", mode="naive")
        print(f"\nQuery: What was the revenue growth?")
        print(f"Response: {result[:200]}...")

    except Exception as e:
        print(f"✗ Error: {e}")
    finally:
        await manager.finalize()


async def example_huggingface():
    """Example using Hugging Face Inference API"""
    print("\n" + "=" * 80)
    print("EXAMPLE 2: Hugging Face Inference API")
    print("=" * 80)

    # Check for HF token
    if not os.getenv("HF_TOKEN"):
        print("⚠️  HF_TOKEN not set. Skipping HF example.")
        print("   Get your token from: https://huggingface.co/settings/tokens")
        return

    from lightrag_integration import LightRAGManager

    # Initialize with HF Inference API
    manager = LightRAGManager(use_hf_inference=True)

    try:
        await manager.initialize()
        print("\n✓ HF Inference API backend initialized successfully")

        # Test query
        sample_docs = [
            {
                "text": "[Page 1] [Section: Financial Performance]\nRevenue increased by 25% year over year to $10.5 billion.",
                "metadata": {"page_no": 1, "section": "Financial Performance"},
            }
        ]

        await manager.ingest_documents(sample_docs)
        print("✓ Sample document ingested")

        result = await manager.query("What was the revenue growth?", mode="naive")
        print(f"\nQuery: What was the revenue growth?")
        print(f"Response: {result[:200]}...")

    except Exception as e:
        print(f"✗ Error: {e}")
        import traceback

        traceback.print_exc()
    finally:
        await manager.finalize()


async def example_direct_api():
    """Example using HF Inference API directly"""
    print("\n" + "=" * 80)
    print("EXAMPLE 3: Direct HF Inference API Usage")
    print("=" * 80)

    if not os.getenv("HF_TOKEN"):
        print("⚠️  HF_TOKEN not set. Skipping direct API example.")
        return

    from hf_inference_api import hf_llm_model_func, hf_embedding_func

    try:
        # Test LLM
        print("\nTesting LLM completion...")
        response = await hf_llm_model_func(
            prompt="Extract the key financial metrics from this text: Revenue grew 25% to $10.5B. Operating margin improved to 22%.",
            model="deepseek-ai/DeepSeek-V3-0324",
        )
        print(f"Prompt: Extract key financial metrics...")
        print(f"Response: {response}")

        # Test Embeddings
        print("\nTesting embeddings...")
        texts = [
            "Revenue increased by 25% year over year.",
            "Operating margin improved to 22%.",
            "The company has three business segments.",
        ]
        embeddings = await hf_embedding_func(
            texts, model="sentence-transformers/all-MiniLM-L6-v2"
        )
        print(f"Texts: {len(texts)} items")
        print(f"Embeddings shape: {embeddings.shape}")
        print(f"Sample embedding (first 5 dims): {embeddings[0][:5]}")

        print("\n✓ Direct API usage successful")

    except Exception as e:
        print(f"✗ Error: {e}")
        import traceback

        traceback.print_exc()


async def example_model_comparison():
    """Compare different HF models"""
    print("\n" + "=" * 80)
    print("EXAMPLE 4: Model Comparison")
    print("=" * 80)

    if not os.getenv("HF_TOKEN"):
        print("⚠️  HF_TOKEN not set. Skipping model comparison.")
        return

    from hf_inference_api import hf_llm_model_func

    prompt = "Count the number of 'e' letters in 'Hugging Face'"

    models = [
        "deepseek-ai/DeepSeek-V3-0324",
        "Qwen/Qwen2.5-72B-Instruct",
        "meta-llama/Llama-3.1-70B-Instruct",
    ]

    print(f"\nPrompt: {prompt}\n")

    for model in models:
        try:
            print(f"Testing {model}...")
            response = await hf_llm_model_func(prompt=prompt, model=model)
            print(f"  Response: {response[:100]}...")
            print()
        except Exception as e:
            print(f"  ✗ Failed: {e}\n")


def show_configuration():
    """Show current configuration"""
    print("\n" + "=" * 80)
    print("CURRENT CONFIGURATION")
    print("=" * 80)

    # Check OpenAI
    if os.getenv("OPENAI_API_KEY"):
        print("\n✓ OpenAI API Key: Set")
        print(f"  Model: {os.getenv('LLM_MODEL', 'gpt-4o-mini')}")
        print(f"  Embedding: {os.getenv('EMBEDDING_MODEL', 'text-embedding-3-small')}")
    else:
        print("\n✗ OpenAI API Key: Not set")

    # Check HF
    if os.getenv("HF_TOKEN"):
        print("\n✓ HF Token: Set")
        print(f"  LLM Model: {os.getenv('HF_LLM_MODEL', 'deepseek-ai/DeepSeek-V3-0324')}")
        print(f"  Embed Model: {os.getenv('HF_EMBED_MODEL', 'sentence-transformers/all-MiniLM-L6-v2')}")
        print(f"  Use HF: {os.getenv('USE_HF_INFERENCE', 'false')}")
    else:
        print("\n✗ HF Token: Not set")

    # Show recommendations
    print("\n" + "-" * 80)
    print("RECOMMENDATIONS")
    print("-" * 80)

    if not os.getenv("OPENAI_API_KEY") and not os.getenv("HF_TOKEN"):
        print("\n⚠️  No API keys configured!")
        print("\nTo use OpenAI:")
        print("  export OPENAI_API_KEY=sk-...")
        print("\nTo use Hugging Face:")
        print("  export HF_TOKEN=hf_...")
        print("  export USE_HF_INFERENCE=true")

    elif os.getenv("HF_TOKEN") and not os.getenv("USE_HF_INFERENCE"):
        print("\n💡 HF Token is set but not enabled")
        print("   To use HF Inference API:")
        print("     export USE_HF_INFERENCE=true")


async def main():
    """Run all examples"""
    print("=" * 80)
    print("OPENAI vs HUGGING FACE INFERENCE API COMPARISON")
    print("=" * 80)

    show_configuration()

    # Run examples
    await example_openai()
    await example_huggingface()
    await example_direct_api()
    await example_model_comparison()

    print("\n" + "=" * 80)
    print("EXAMPLES COMPLETE")
    print("=" * 80)
    print("\nFor more information:")
    print("  - OpenAI docs: https://platform.openai.com/docs")
    print("  - HF Inference API: https://huggingface.co/docs/api-inference")
    print("  - HF Guide: See HF_INFERENCE_GUIDE.md")


if __name__ == "__main__":
    asyncio.run(main())

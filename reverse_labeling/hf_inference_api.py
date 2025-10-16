"""
Hugging Face Inference API integration for LightRAG

Uses HF's OpenAI-compatible router API for both LLM and embeddings:
- LLM: https://router.huggingface.co/v1/chat/completions
- Embeddings: https://router.huggingface.co/v1/embeddings

This allows using any model on HF without downloading it locally.
"""
import os
import numpy as np
from typing import List, Optional
from openai import AsyncOpenAI
from tenacity import (
    retry,
    stop_after_attempt,
    wait_exponential,
    retry_if_exception_type,
)

# For compatibility with LightRAG's exception handling
try:
    from lightrag.exceptions import (
        APIConnectionError,
        RateLimitError,
        APITimeoutError,
    )
except ImportError:
    # Fallback if LightRAG exceptions not available
    class APIConnectionError(Exception):
        pass

    class RateLimitError(Exception):
        pass

    class APITimeoutError(Exception):
        pass


# HF Inference API configuration
HF_API_BASE = "https://router.huggingface.co/v1"
HF_TOKEN = os.getenv("HF_TOKEN", "")

# Default models
DEFAULT_LLM_MODEL = os.getenv("HF_LLM_MODEL", "deepseek-ai/DeepSeek-V3-0324")
DEFAULT_EMBED_MODEL = os.getenv("HF_EMBED_MODEL", "sentence-transformers/all-MiniLM-L6-v2")
DEFAULT_EMBED_DIM = int(os.getenv("HF_EMBED_DIM", "384"))


def get_hf_client(api_key: Optional[str] = None) -> AsyncOpenAI:
    """
    Get Hugging Face OpenAI-compatible client

    Args:
        api_key: HF token (defaults to HF_TOKEN env var)

    Returns:
        AsyncOpenAI client configured for HF
    """
    return AsyncOpenAI(
        base_url=HF_API_BASE,
        api_key=api_key or HF_TOKEN,
    )


@retry(
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=1, min=4, max=10),
    retry=retry_if_exception_type((RateLimitError, APIConnectionError, APITimeoutError)),
)
async def hf_inference_complete(
    model: str,
    prompt: str,
    system_prompt: Optional[str] = None,
    history_messages: List[dict] = None,
    api_key: Optional[str] = None,
    max_tokens: int = 1024,
    temperature: float = 0.7,
    **kwargs,
) -> str:
    """
    Complete text using HF Inference API via OpenAI-compatible interface

    Args:
        model: HF model name (e.g., "deepseek-ai/DeepSeek-V3-0324")
        prompt: User prompt
        system_prompt: Optional system prompt
        history_messages: Optional conversation history
        api_key: HF token
        max_tokens: Maximum tokens to generate
        temperature: Sampling temperature
        **kwargs: Additional arguments (ignored for compatibility)

    Returns:
        Generated text
    """
    history_messages = history_messages or []

    # Build messages
    messages = []
    if system_prompt:
        messages.append({"role": "system", "content": system_prompt})

    messages.extend(history_messages)
    messages.append({"role": "user", "content": prompt})

    # Get client
    client = get_hf_client(api_key)

    try:
        # Call HF API via OpenAI-compatible interface
        response = await client.chat.completions.create(
            model=model,
            messages=messages,
            max_tokens=max_tokens,
            temperature=temperature,
        )

        return response.choices[0].message.content

    except Exception as e:
        error_msg = str(e).lower()

        # Map errors to LightRAG exception types
        if "rate limit" in error_msg or "429" in error_msg:
            raise RateLimitError(f"HF API rate limit: {e}")
        elif "timeout" in error_msg or "timed out" in error_msg:
            raise APITimeoutError(f"HF API timeout: {e}")
        elif "connection" in error_msg or "network" in error_msg:
            raise APIConnectionError(f"HF API connection error: {e}")
        else:
            raise


async def hf_inference_embed(
    texts: List[str],
    model: str = DEFAULT_EMBED_MODEL,
    api_key: Optional[str] = None,
    **kwargs,
) -> np.ndarray:
    """
    Generate embeddings using HF Inference API

    Args:
        texts: List of texts to embed
        model: HF embedding model name
        api_key: HF token
        **kwargs: Additional arguments (ignored for compatibility)

    Returns:
        NumPy array of embeddings
    """
    # Get client
    client = get_hf_client(api_key)

    try:
        # Call HF embeddings API
        response = await client.embeddings.create(
            model=model,
            input=texts,
        )

        # Extract embeddings
        embeddings = [item.embedding for item in response.data]
        return np.array(embeddings)

    except Exception as e:
        error_msg = str(e).lower()

        if "rate limit" in error_msg or "429" in error_msg:
            raise RateLimitError(f"HF API rate limit: {e}")
        elif "timeout" in error_msg or "timed out" in error_msg:
            raise APITimeoutError(f"HF API timeout: {e}")
        elif "connection" in error_msg or "network" in error_msg:
            raise APIConnectionError(f"HF API connection error: {e}")
        else:
            raise


# LightRAG-compatible wrappers


async def hf_llm_model_func(
    prompt: str,
    system_prompt: Optional[str] = None,
    history_messages: List[dict] = None,
    keyword_extraction: bool = False,
    enable_cot: bool = False,
    **kwargs,
) -> str:
    """
    LightRAG-compatible LLM function using HF Inference API

    This function signature matches what LightRAG expects for llm_model_func.

    Args:
        prompt: User prompt
        system_prompt: Optional system prompt
        history_messages: Optional conversation history
        keyword_extraction: Whether this is for keyword extraction (ignored)
        enable_cot: Whether to enable chain-of-thought (not supported)
        **kwargs: Additional arguments

    Returns:
        Generated text
    """
    if enable_cot:
        from lightrag.utils import logger

        logger.debug(
            "enable_cot=True is not supported for HF Inference API and will be ignored."
        )

    # Get model from kwargs or use default
    model = kwargs.get("model") or DEFAULT_LLM_MODEL

    # Get API key from kwargs or env
    api_key = kwargs.get("api_key") or HF_TOKEN

    return await hf_inference_complete(
        model=model,
        prompt=prompt,
        system_prompt=system_prompt,
        history_messages=history_messages or [],
        api_key=api_key,
        **kwargs,
    )


async def hf_embedding_func(
    texts: List[str],
    model: Optional[str] = None,
    api_key: Optional[str] = None,
    **kwargs,
) -> np.ndarray:
    """
    LightRAG-compatible embedding function using HF Inference API

    Args:
        texts: List of texts to embed
        model: HF embedding model (optional)
        api_key: HF token (optional)
        **kwargs: Additional arguments

    Returns:
        NumPy array of embeddings
    """
    model = model or DEFAULT_EMBED_MODEL
    api_key = api_key or HF_TOKEN

    return await hf_inference_embed(
        texts=texts,
        model=model,
        api_key=api_key,
        **kwargs,
    )


# Test functions


async def test_llm():
    """Test HF Inference API LLM"""
    print("Testing HF Inference API LLM...")
    print(f"Model: {DEFAULT_LLM_MODEL}")

    try:
        response = await hf_llm_model_func(
            prompt="How many 'G's in 'huggingface'?",
            model=DEFAULT_LLM_MODEL,
        )

        print(f"\nPrompt: How many 'G's in 'huggingface'?")
        print(f"Response: {response}")
        print("\n✓ LLM test passed")

    except Exception as e:
        print(f"\n✗ LLM test failed: {e}")
        import traceback

        traceback.print_exc()


async def test_embeddings():
    """Test HF Inference API embeddings"""
    print("\nTesting HF Inference API embeddings...")
    print(f"Model: {DEFAULT_EMBED_MODEL}")

    try:
        texts = ["Hello, world!", "This is a test."]
        embeddings = await hf_embedding_func(texts, model=DEFAULT_EMBED_MODEL)

        print(f"\nTexts: {texts}")
        print(f"Embeddings shape: {embeddings.shape}")
        print(f"Sample embedding (first 5 dims): {embeddings[0][:5]}")
        print("\n✓ Embeddings test passed")

    except Exception as e:
        print(f"\n✗ Embeddings test failed: {e}")
        import traceback

        traceback.print_exc()


async def main():
    """Run all tests"""
    print("=" * 80)
    print("HF INFERENCE API INTEGRATION TEST")
    print("=" * 80)

    if not HF_TOKEN:
        print("\n⚠️  Warning: HF_TOKEN environment variable not set")
        print("   Set it with: export HF_TOKEN=your_hf_token")
        print("   Get your token from: https://huggingface.co/settings/tokens")
        return

    await test_llm()
    await test_embeddings()

    print("\n" + "=" * 80)
    print("ALL TESTS COMPLETE")
    print("=" * 80)


if __name__ == "__main__":
    import asyncio

    asyncio.run(main())

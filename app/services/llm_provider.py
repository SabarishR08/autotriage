"""
LLM provider abstraction and provider chain.

AutoTriage never bundles or charges for LLM usage — the caller supplies
their own API key (env var LLM_API_KEY) for whichever provider they set
via LLM_PROVIDER ("openai" | "anthropic").

The provider chain consists of:
- A concrete provider implementation (e.g., OpenAIProvider, AnthropicProvider) that knows how to call the external API.
- The `LLMProvider` abstract base class that defines the `call` interface.
- Helper utilities `rate_limit_aware_call` and `retry_with_backoff` that wrap provider calls to handle rate limiting and transient failures.

Both providers are called with the same prompt contract and must return the same JSON shape.
"""

"""
LLM provider abstraction.

AutoTriage never bundles or charges for LLM usage — the caller supplies
their own API key (env var LLM_API_KEY) for whichever provider they set
via LLM_PROVIDER ("openai" | "anthropic"). Both providers are called with
the same prompt contract and must return the same JSON shape.
"""

import json
import time
from abc import ABC, abstractmethod
from typing import Any, Callable, TypeVar

from app.core.config import get_settings

T = TypeVar("T")

SYSTEM_PROMPT = """You are a senior backend engineer performing root cause \
analysis on a production error. You will be given a stack trace and one or \
more relevant source files. Identify the root cause, the files that need to \
change, and propose a concrete fix.

Respond with ONLY a JSON object in this exact shape, no prose, no markdown \
fences:

{
  "root_cause": "<one or two sentence explanation>",
  "affected_files": ["<path/to/file.py>", ...],
  "confidence": "<low|medium|high>",
  "suggested_fix": "<description of the fix>",
  "patch_diff": "<a unified diff implementing the fix, or null if not enough context>"
}
"""


class LLMProviderError(RuntimeError):
    """Raised when the configured LLM provider fails or is misconfigured."""


def rate_limit_aware_call(
    func: Callable[..., T],
    *args: Any,
    max_retries: int = 3,
    backoff_factor: float = 1.0,
    **kwargs: Any,
) -> T:
    """Execute callable and sleep/retry if a rate limit error (429) occurs."""
    for attempt in range(max_retries + 1):
        try:
            return func(*args, **kwargs)
        except Exception as exc:
            status_code = getattr(exc, "status_code", getattr(exc, "code", None))
            is_429 = (
                status_code == 429
                or "429" in str(exc)
                or "rate limit" in str(exc).lower()
            )
            if is_429 and attempt < max_retries:
                time.sleep(backoff_factor * (2**attempt))
            else:
                raise


def retry_with_backoff(
    func: Callable[..., T],
    *args: Any,
    max_attempts: int = 3,
    backoff_factor: float = 1.0,
    retry_exceptions: tuple[type[Exception], ...] = (Exception,),
    **kwargs: Any,
) -> T:
    """Execute callable with exponential backoff retry logic (default max 3 attempts)."""
    attempt = 0
    while attempt < max_attempts:
        try:
            return func(*args, **kwargs)
        except retry_exceptions:
            attempt += 1
            if attempt >= max_attempts:
                raise
            time.sleep(backoff_factor * (2 ** (attempt - 1)))

# The rest of the module remains unchanged.

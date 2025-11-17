"""LLM adapter using LiteLLM for multi-provider support (ADR-003)."""

from collections.abc import AsyncIterator

import litellm

from omnidrive.core.models import LLMResponse, LLMUsage


class LLMAdapter:
    """LLM adapter using LiteLLM for unified multi-provider access.

    Supports 100+ LLM providers via LiteLLM:
    - OpenAI (gpt-4, gpt-3.5-turbo, etc.)
    - Anthropic (claude-3-opus, claude-3-sonnet, etc.)
    - Azure OpenAI (azure/gpt-4, etc.)
    - Google (gemini-pro, etc.)
    - Local models via Ollama (ollama/llama2, etc.)

    References:
    - ADR-003: LiteLLM integration decision
    - design-api-interfaces.md: LLMAdapter specification
    """

    def __init__(
        self,
        default_model: str = "ollama/llama3.2",
        temperature: float = 0.7,
        max_tokens: int = 2000,
    ) -> None:
        """Initialize LLM adapter.

        Args:
            default_model: Default model to use (can be overridden per call)
            temperature: Default temperature (0.0-2.0)
            max_tokens: Default max tokens to generate
        """
        self.default_model = default_model
        self.temperature = temperature
        self.max_tokens = max_tokens

    async def completion(
        self,
        prompt: str,
        model: str | None = None,
        temperature: float | None = None,
        max_tokens: int | None = None,
        **kwargs,
    ) -> LLMResponse:
        """Execute LLM completion.

        Args:
            prompt: Input prompt
            model: Model to use (overrides default)
            temperature: Temperature (overrides default)
            max_tokens: Max tokens (overrides default)
            **kwargs: Additional LiteLLM parameters

        Returns:
            LLMResponse with text, usage, and optional tool_calls

        Raises:
            Exception: If LiteLLM call fails
        """
        response = await litellm.acompletion(
            model=model or self.default_model,
            messages=[{"role": "user", "content": prompt}],
            temperature=temperature or self.temperature,
            max_tokens=max_tokens or self.max_tokens,
            **kwargs,
        )

        # Extract response data
        choice = response["choices"][0]
        message = choice["message"]
        usage = response["usage"]

        # Handle tool calls (may be None)
        tool_calls = message.get("tool_calls")

        return LLMResponse(
            text=message.get("content") or "",
            tool_calls=tool_calls,
            model=response["model"],
            usage=LLMUsage(
                prompt_tokens=usage["prompt_tokens"],
                completion_tokens=usage["completion_tokens"],
                total_tokens=usage["total_tokens"],
            ),
            finish_reason=choice["finish_reason"],
        )

    async def completion_stream(
        self,
        prompt: str,
        model: str | None = None,
        temperature: float | None = None,
        max_tokens: int | None = None,
        **kwargs,
    ) -> AsyncIterator[str]:
        """Execute streaming LLM completion.

        Args:
            prompt: Input prompt
            model: Model to use (overrides default)
            temperature: Temperature (overrides default)
            max_tokens: Max tokens (overrides default)
            **kwargs: Additional LiteLLM parameters

        Yields:
            Text chunks as they arrive

        Raises:
            Exception: If LiteLLM call fails
        """
        response = await litellm.acompletion(
            model=model or self.default_model,
            messages=[{"role": "user", "content": prompt}],
            temperature=temperature or self.temperature,
            max_tokens=max_tokens or self.max_tokens,
            stream=True,
            **kwargs,
        )

        async for chunk in response:
            delta = chunk["choices"][0]["delta"]
            content = delta.get("content")
            if content:
                yield content

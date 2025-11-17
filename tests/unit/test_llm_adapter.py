"""Unit tests for LLMAdapter (Test-First per Article III)."""

import os
from unittest.mock import AsyncMock, patch

import pytest

from omnidrive.core.models import LLMResponse
from omnidrive.llm.llm_adapter import LLMAdapter


@pytest.fixture
def llm_adapter() -> LLMAdapter:
    """Create LLMAdapter instance with test API key."""
    # Set test API key (mock will intercept actual calls)
    os.environ["OPENAI_API_KEY"] = "test-key-123"
    return LLMAdapter(default_model="gpt-4", temperature=0.7)


class TestLLMAdapterInitialization:
    """Test LLMAdapter initialization."""

    def test_init_default(self) -> None:
        """Test LLMAdapter initialization with defaults."""
        adapter = LLMAdapter()
        assert adapter.default_model == "ollama/llama3.2"
        assert adapter.temperature == 0.7
        assert adapter.max_tokens == 2000

    def test_adapter_with_custom_settings(self) -> None:
        """LLMAdapter should accept custom settings."""
        adapter = LLMAdapter(
            default_model="gpt-3.5-turbo", temperature=0.5, max_tokens=1000
        )
        assert adapter.default_model == "gpt-3.5-turbo"
        assert adapter.temperature == 0.5
        assert adapter.max_tokens == 1000


class TestLLMAdapterCompletion:
    """Test LLMAdapter completion method."""

    @pytest.mark.asyncio
    async def test_completion_with_mock_response(
        self, llm_adapter: LLMAdapter
    ) -> None:
        """Completion should return LLMResponse with mocked LiteLLM."""
        mock_response = {
            "choices": [
                {
                    "message": {
                        "content": "This is a test response",
                        "role": "assistant",
                    },
                    "finish_reason": "stop",
                }
            ],
            "model": "gpt-4",
            "usage": {
                "prompt_tokens": 10,
                "completion_tokens": 15,
                "total_tokens": 25,
            },
        }

        with patch(
            "omnidrive.llm.llm_adapter.litellm.acompletion",
            new=AsyncMock(return_value=mock_response),
        ) as mock_acompletion:
            response = await llm_adapter.completion("Test prompt")

            assert isinstance(response, LLMResponse)
            assert response.text == "This is a test response"
            assert response.model == "gpt-4"
            assert response.usage.prompt_tokens == 10
            assert response.usage.completion_tokens == 15
            assert response.usage.total_tokens == 25
            assert response.finish_reason == "stop"

            # Verify LiteLLM was called with correct parameters
            mock_acompletion.assert_called_once()
            call_kwargs = mock_acompletion.call_args[1]
            assert call_kwargs["model"] == "gpt-4"
            assert call_kwargs["temperature"] == 0.7
            assert call_kwargs["max_tokens"] == 2000

    @pytest.mark.asyncio
    async def test_completion_with_custom_model(
        self, llm_adapter: LLMAdapter
    ) -> None:
        """Completion should use custom model when specified."""
        mock_response = {
            "choices": [
                {"message": {"content": "Response"}, "finish_reason": "stop"}
            ],
            "model": "gpt-3.5-turbo",
            "usage": {
                "prompt_tokens": 5,
                "completion_tokens": 10,
                "total_tokens": 15,
            },
        }

        with patch(
            "omnidrive.llm.llm_adapter.litellm.acompletion",
            new=AsyncMock(return_value=mock_response),
        ) as mock_acompletion:
            await llm_adapter.completion("Test", model="gpt-3.5-turbo")

            call_kwargs = mock_acompletion.call_args[1]
            assert call_kwargs["model"] == "gpt-3.5-turbo"

    @pytest.mark.asyncio
    async def test_completion_with_custom_temperature(
        self, llm_adapter: LLMAdapter
    ) -> None:
        """Completion should use custom temperature when specified."""
        mock_response = {
            "choices": [
                {"message": {"content": "Response"}, "finish_reason": "stop"}
            ],
            "model": "gpt-4",
            "usage": {
                "prompt_tokens": 5,
                "completion_tokens": 10,
                "total_tokens": 15,
            },
        }

        with patch(
            "omnidrive.llm.llm_adapter.litellm.acompletion",
            new=AsyncMock(return_value=mock_response),
        ) as mock_acompletion:
            await llm_adapter.completion("Test", temperature=0.2)

            call_kwargs = mock_acompletion.call_args[1]
            assert call_kwargs["temperature"] == 0.2

    @pytest.mark.asyncio
    async def test_completion_with_tool_calls(
        self, llm_adapter: LLMAdapter
    ) -> None:
        """Completion should handle tool calls in response."""
        mock_response = {
            "choices": [
                {
                    "message": {
                        "content": None,
                        "tool_calls": [
                            {
                                "id": "call_123",
                                "type": "function",
                                "function": {
                                    "name": "execute_python",
                                    "arguments": '{"code": "print(42)"}',
                                },
                            }
                        ],
                    },
                    "finish_reason": "tool_calls",
                }
            ],
            "model": "gpt-4",
            "usage": {
                "prompt_tokens": 20,
                "completion_tokens": 30,
                "total_tokens": 50,
            },
        }

        with patch(
            "omnidrive.llm.llm_adapter.litellm.acompletion",
            new=AsyncMock(return_value=mock_response),
        ):
            response = await llm_adapter.completion("Test with tools")

            assert response.text == ""  # No content when tool_calls present
            assert response.tool_calls is not None
            assert len(response.tool_calls) == 1
            tool_name = response.tool_calls[0]["function"]["name"]
            assert tool_name == "execute_python"
            assert response.finish_reason == "tool_calls"


class TestLLMAdapterStreaming:
    """Test LLMAdapter streaming completion."""

    @pytest.mark.asyncio
    async def test_completion_stream_yields_chunks(
        self, llm_adapter: LLMAdapter
    ) -> None:
        """Completion stream should yield text chunks."""

        async def mock_stream():
            """Mock async generator for streaming."""
            chunks = [
                {"choices": [{"delta": {"content": "Hello"}}]},
                {"choices": [{"delta": {"content": " world"}}]},
                {"choices": [{"delta": {"content": "!"}}]},
                {"choices": [{"delta": {}}]},  # End chunk
            ]
            for chunk in chunks:
                yield chunk

        with patch(
            "omnidrive.llm.llm_adapter.litellm.acompletion",
            new=AsyncMock(return_value=mock_stream()),
        ):
            chunks = []
            async for chunk in llm_adapter.completion_stream("Test prompt"):
                chunks.append(chunk)

            assert chunks == ["Hello", " world", "!"]

    @pytest.mark.asyncio
    async def test_completion_stream_with_empty_deltas(
        self, llm_adapter: LLMAdapter
    ) -> None:
        """Completion stream should skip empty delta content."""

        async def mock_stream():
            """Mock async generator with empty deltas."""
            chunks = [
                {"choices": [{"delta": {"content": "Text"}}]},
                {"choices": [{"delta": {}}]},  # Empty delta
                {"choices": [{"delta": {"content": " more"}}]},
            ]
            for chunk in chunks:
                yield chunk

        with patch(
            "omnidrive.llm.llm_adapter.litellm.acompletion",
            new=AsyncMock(return_value=mock_stream()),
        ):
            chunks = []
            async for chunk in llm_adapter.completion_stream("Test"):
                chunks.append(chunk)

            assert chunks == ["Text", " more"]


class TestLLMAdapterErrorHandling:
    """Test LLMAdapter error handling."""

    @pytest.mark.asyncio
    async def test_completion_with_api_error(
        self, llm_adapter: LLMAdapter
    ) -> None:
        """Completion should propagate LiteLLM errors."""
        with (
            patch(
                "omnidrive.llm.llm_adapter.litellm.acompletion",
                new=AsyncMock(side_effect=Exception("API Error")),
            ),
            pytest.raises(Exception, match="API Error"),
        ):
            await llm_adapter.completion("Test prompt")

    @pytest.mark.asyncio
    async def test_completion_stream_with_error(
        self, llm_adapter: LLMAdapter
    ) -> None:
        """Completion stream should propagate errors."""

        async def mock_stream_with_error():
            """Mock stream that raises error."""
            yield {"choices": [{"delta": {"content": "Start"}}]}
            raise Exception("Stream error")

        with (
            patch(
                "omnidrive.llm.llm_adapter.litellm.acompletion",
                new=AsyncMock(return_value=mock_stream_with_error()),
            ),
            pytest.raises(Exception, match="Stream error"),
        ):
            chunks = []
            async for chunk in llm_adapter.completion_stream("Test"):
                chunks.append(chunk)

            # Should have received first chunk before error
            assert chunks == ["Start"]


class TestLLMAdapterMultiProvider:
    """Test LLMAdapter multi-provider support (ADR-003)."""

    @pytest.mark.asyncio
    async def test_completion_with_anthropic_model(
        self, llm_adapter: LLMAdapter
    ) -> None:
        """LLMAdapter should support Anthropic models via LiteLLM."""
        mock_response = {
            "choices": [
                {
                    "message": {"content": "Claude response"},
                    "finish_reason": "stop",
                }
            ],
            "model": "claude-3-opus-20240229",
            "usage": {
                "prompt_tokens": 10,
                "completion_tokens": 15,
                "total_tokens": 25,
            },
        }

        with patch(
            "omnidrive.llm.llm_adapter.litellm.acompletion",
            new=AsyncMock(return_value=mock_response),
        ) as mock_acompletion:
            response = await llm_adapter.completion(
                "Test", model="claude-3-opus-20240229"
            )

            assert response.model == "claude-3-opus-20240229"
            call_kwargs = mock_acompletion.call_args[1]
            assert call_kwargs["model"] == "claude-3-opus-20240229"

    @pytest.mark.asyncio
    async def test_completion_with_azure_openai(
        self, llm_adapter: LLMAdapter
    ) -> None:
        """LLMAdapter should support Azure OpenAI via LiteLLM."""
        mock_response = {
            "choices": [
                {
                    "message": {"content": "Azure response"},
                    "finish_reason": "stop",
                }
            ],
            "model": "azure/gpt-4",
            "usage": {
                "prompt_tokens": 10,
                "completion_tokens": 15,
                "total_tokens": 25,
            },
        }

        with patch(
            "omnidrive.llm.llm_adapter.litellm.acompletion",
            new=AsyncMock(return_value=mock_response),
        ):
            response = await llm_adapter.completion(
                "Test", model="azure/gpt-4"
            )

            assert response.model == "azure/gpt-4"

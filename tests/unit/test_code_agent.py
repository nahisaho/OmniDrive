"""Unit tests for CodeAgent (Test-First per Article III)."""

from unittest.mock import AsyncMock, MagicMock

import pytest

from omnidrive.agents.code_agent import CodeAgent
from omnidrive.core.event_bus import EventBus
from omnidrive.core.models import (
    AgentConfig,
    AgentStatus,
    EventType,
    ExecutionResult,
    LLMResponse,
    LLMUsage,
)
from omnidrive.llm.llm_adapter import LLMAdapter
from omnidrive.runtime.docker_runtime import DockerRuntime


@pytest.fixture
def event_bus() -> EventBus:
    """Create EventBus instance."""
    return EventBus()


@pytest.fixture
def mock_llm_adapter() -> LLMAdapter:
    """Create mock LLM adapter."""
    mock = MagicMock(spec=LLMAdapter)
    return mock


@pytest.fixture
def mock_docker_runtime() -> DockerRuntime:
    """Create mock Docker runtime."""
    mock = AsyncMock(spec=DockerRuntime)
    return mock


@pytest.fixture
def agent_config() -> AgentConfig:
    """Create CodeAgent config."""
    return AgentConfig(
        agent_id="code_agent_1",
        name="CodeAgent",
        llm_model="ollama/llama3.2",
        max_iterations=10,
        timeout=300,
    )


@pytest.fixture
def code_agent(
    agent_config: AgentConfig,
    event_bus: EventBus,
    mock_llm_adapter: LLMAdapter,
    mock_docker_runtime: DockerRuntime,
) -> CodeAgent:
    """Create CodeAgent instance."""
    return CodeAgent(
        config=agent_config,
        event_bus=event_bus,
        llm_adapter=mock_llm_adapter,
        runtime=mock_docker_runtime,
    )


class TestCodeAgentInitialization:
    """Test CodeAgent initialization."""

    def test_agent_initialized_with_runtime(
        self, code_agent: CodeAgent, mock_docker_runtime: DockerRuntime
    ) -> None:
        """CodeAgent should store runtime reference."""
        assert code_agent.runtime is mock_docker_runtime

    def test_agent_extends_base_agent(
        self, code_agent: CodeAgent, agent_config: AgentConfig
    ) -> None:
        """CodeAgent should inherit from BaseAgent."""
        assert code_agent.config == agent_config
        assert code_agent.state.status == AgentStatus.IDLE


class TestCodeAgentExecution:
    """Test CodeAgent task execution."""

    @pytest.mark.asyncio
    async def test_execute_generates_code_with_llm(
        self,
        code_agent: CodeAgent,
        mock_llm_adapter: LLMAdapter,
        mock_docker_runtime: DockerRuntime,
    ) -> None:
        """Execute should use LLM to generate code."""
        # Setup mocks
        mock_llm_adapter.completion = AsyncMock(
            return_value=LLMResponse(
                text='print("Hello, World!")',
                tool_calls=None,
                model="gpt-4",
                usage=LLMUsage(
                    prompt_tokens=50, completion_tokens=10, total_tokens=60
                ),
                finish_reason="stop",
            )
        )
        mock_docker_runtime.execute = AsyncMock(
            return_value=ExecutionResult(
                stdout="Hello, World!\n",
                stderr="",
                exit_code=0,
                execution_time=0.5,
            )
        )

        result = await code_agent.execute("Print hello world")

        # Verify LLM was called with low temperature
        mock_llm_adapter.completion.assert_called_once()
        call_args = mock_llm_adapter.completion.call_args[1]
        assert "Print hello world" in call_args["prompt"]
        assert call_args["temperature"] == 0.2  # Low temp for code gen
        assert result  # Should return execution result

    @pytest.mark.asyncio
    async def test_execute_runs_code_in_docker(
        self,
        code_agent: CodeAgent,
        mock_llm_adapter: LLMAdapter,
        mock_docker_runtime: DockerRuntime,
    ) -> None:
        """Execute should run generated code in Docker sandbox."""
        # Setup mocks
        generated_code = 'print("42")'
        mock_llm_adapter.completion = AsyncMock(
            return_value=LLMResponse(
                text=generated_code,
                tool_calls=None,
                model="gpt-4",
                usage=LLMUsage(
                    prompt_tokens=50, completion_tokens=10, total_tokens=60
                ),
                finish_reason="stop",
            )
        )
        mock_docker_runtime.execute = AsyncMock(
            return_value=ExecutionResult(
                stdout="42\n",
                stderr="",
                exit_code=0,
                execution_time=0.3,
            )
        )

        await code_agent.execute("Calculate 6 * 7")

        # Verify Docker execution
        mock_docker_runtime.execute.assert_called_once_with(
            command=generated_code, timeout=300
        )

    @pytest.mark.asyncio
    async def test_execute_returns_stdout(
        self,
        code_agent: CodeAgent,
        mock_llm_adapter: LLMAdapter,
        mock_docker_runtime: DockerRuntime,
    ) -> None:
        """Execute should return stdout from code execution."""
        # Setup mocks
        mock_llm_adapter.completion = AsyncMock(
            return_value=LLMResponse(
                text='print("Result: 42")',
                tool_calls=None,
                model="gpt-4",
                usage=LLMUsage(
                    prompt_tokens=50, completion_tokens=10, total_tokens=60
                ),
                finish_reason="stop",
            )
        )
        mock_docker_runtime.execute = AsyncMock(
            return_value=ExecutionResult(
                stdout="Result: 42\n",
                stderr="",
                exit_code=0,
                execution_time=0.4,
            )
        )

        result = await code_agent.execute("Show me 42")

        assert result == "Result: 42\n"


class TestCodeAgentEventPublishing:
    """Test CodeAgent event publishing."""

    @pytest.mark.asyncio
    async def test_execute_publishes_action_event(
        self,
        code_agent: CodeAgent,
        event_bus: EventBus,
        mock_llm_adapter: LLMAdapter,
        mock_docker_runtime: DockerRuntime,
    ) -> None:
        """Execute should publish action event with generated code."""
        # Setup mocks
        generated_code = 'print("Test")'
        mock_llm_adapter.completion = AsyncMock(
            return_value=LLMResponse(
                text=generated_code,
                tool_calls=None,
                model="gpt-4",
                usage=LLMUsage(
                    prompt_tokens=50, completion_tokens=10, total_tokens=60
                ),
                finish_reason="stop",
            )
        )
        mock_docker_runtime.execute = AsyncMock(
            return_value=ExecutionResult(
                stdout="Test\n",
                stderr="",
                exit_code=0,
                execution_time=0.2,
            )
        )

        await code_agent.execute("Print test")

        # Verify action event published
        events = event_bus.get_event_log(EventType.ACTION)
        assert len(events) == 1
        action_event = events[0]
        assert action_event.source == "code_agent_1"
        assert action_event.payload["action"] == "execute_code"
        assert action_event.payload["params"]["code"] == generated_code

    @pytest.mark.asyncio
    async def test_execute_publishes_observation_event(
        self,
        code_agent: CodeAgent,
        event_bus: EventBus,
        mock_llm_adapter: LLMAdapter,
        mock_docker_runtime: DockerRuntime,
    ) -> None:
        """Execute should publish observation event with stdout."""
        # Setup mocks
        mock_llm_adapter.completion = AsyncMock(
            return_value=LLMResponse(
                text='print("Output")',
                tool_calls=None,
                model="gpt-4",
                usage=LLMUsage(
                    prompt_tokens=50, completion_tokens=10, total_tokens=60
                ),
                finish_reason="stop",
            )
        )
        mock_docker_runtime.execute = AsyncMock(
            return_value=ExecutionResult(
                stdout="Output\n",
                stderr="",
                exit_code=0,
                execution_time=0.3,
            )
        )

        await code_agent.execute("Show output")

        # Verify observation event published
        events = event_bus.get_event_log(EventType.OBSERVATION)
        assert len(events) == 1
        obs_event = events[0]
        assert obs_event.source == "code_agent_1"
        assert obs_event.payload["observation"] == "Output\n"


class TestCodeAgentStateManagement:
    """Test CodeAgent state management during execution."""

    @pytest.mark.asyncio
    async def test_state_transitions_during_execution(
        self,
        code_agent: CodeAgent,
        mock_llm_adapter: LLMAdapter,
        mock_docker_runtime: DockerRuntime,
    ) -> None:
        """State should transition: IDLE -> WORKING -> IDLE."""
        # Setup mocks
        mock_llm_adapter.completion = AsyncMock(
            return_value=LLMResponse(
                text='print("State test")',
                tool_calls=None,
                model="gpt-4",
                usage=LLMUsage(
                    prompt_tokens=50, completion_tokens=10, total_tokens=60
                ),
                finish_reason="stop",
            )
        )
        mock_docker_runtime.execute = AsyncMock(
            return_value=ExecutionResult(
                stdout="State test\n",
                stderr="",
                exit_code=0,
                execution_time=0.2,
            )
        )

        # Initial state
        assert code_agent.state.status == AgentStatus.IDLE
        assert code_agent.state.is_available()

        # Execute (state should change during execution)
        await code_agent.execute("Test state")

        # Final state
        assert code_agent.state.status == AgentStatus.IDLE
        assert code_agent.state.is_available()


class TestCodeAgentErrorHandling:
    """Test CodeAgent error handling."""

    @pytest.mark.asyncio
    async def test_execute_with_llm_error(
        self,
        code_agent: CodeAgent,
        mock_llm_adapter: LLMAdapter,
        mock_docker_runtime: DockerRuntime,
    ) -> None:
        """Execute should handle LLM errors gracefully."""
        # Setup LLM to raise error
        mock_llm_adapter.completion = AsyncMock(
            side_effect=Exception("LLM API error")
        )

        with pytest.raises(Exception, match="LLM API error"):
            await code_agent.execute("This will fail")

        # State should be ERROR
        assert code_agent.state.status == AgentStatus.ERROR

    @pytest.mark.asyncio
    async def test_execute_with_docker_error(
        self,
        code_agent: CodeAgent,
        mock_llm_adapter: LLMAdapter,
        mock_docker_runtime: DockerRuntime,
    ) -> None:
        """Execute should handle Docker errors gracefully."""
        # Setup mocks
        mock_llm_adapter.completion = AsyncMock(
            return_value=LLMResponse(
                text='print("Error test")',
                tool_calls=None,
                model="gpt-4",
                usage=LLMUsage(
                    prompt_tokens=50, completion_tokens=10, total_tokens=60
                ),
                finish_reason="stop",
            )
        )
        mock_docker_runtime.execute = AsyncMock(
            side_effect=RuntimeError("Container exec failed")
        )

        with pytest.raises(RuntimeError, match="Container exec failed"):
            await code_agent.execute("This will fail in Docker")

        # State should be ERROR
        assert code_agent.state.status == AgentStatus.ERROR

    @pytest.mark.asyncio
    async def test_execute_with_code_execution_error(
        self,
        code_agent: CodeAgent,
        mock_llm_adapter: LLMAdapter,
        mock_docker_runtime: DockerRuntime,
    ) -> None:
        """Execute should return stderr when code fails."""
        # Setup mocks
        mock_llm_adapter.completion = AsyncMock(
            return_value=LLMResponse(
                text="invalid python code",
                tool_calls=None,
                model="gpt-4",
                usage=LLMUsage(
                    prompt_tokens=50, completion_tokens=10, total_tokens=60
                ),
                finish_reason="stop",
            )
        )
        mock_docker_runtime.execute = AsyncMock(
            return_value=ExecutionResult(
                stdout="",
                stderr="SyntaxError: invalid syntax\n",
                exit_code=1,
                execution_time=0.1,
            )
        )

        result = await code_agent.execute("Bad code")

        # Should return stderr on failure
        assert "SyntaxError" in result
        # State should transition back to IDLE even on code error
        assert code_agent.state.status == AgentStatus.IDLE

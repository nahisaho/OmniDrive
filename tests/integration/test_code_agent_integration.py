"""Integration tests for CodeAgent end-to-end (real LLM + Docker).

Tests complete CodeAgent workflow per Article IX:
- Real LLM code generation (mocked with Ollama patterns)
- Real Docker container execution
- Real EventBus event publishing
- Complete task → code → execution → result flow

Note: LLM is mocked (avoid API costs), but Docker is real.
"""

import pytest

from omnidrive.agents.code_agent import CodeAgent
from omnidrive.core.event_bus import EventBus
from omnidrive.core.models import (
    AgentConfig,
    AgentStatus,
    EventType,
    LLMResponse,
    LLMUsage,
    RuntimeConfig,
)
from omnidrive.llm.llm_adapter import LLMAdapter
from omnidrive.runtime.docker_runtime import DockerRuntime


@pytest.fixture
def event_bus() -> EventBus:
    """Create real EventBus."""
    return EventBus()


@pytest.fixture
def mock_llm_adapter(monkeypatch) -> LLMAdapter:
    """Create LLM adapter with mocked completion."""
    adapter = LLMAdapter(default_model="ollama/llama3.2")

    # Mock completion to return realistic code
    async def mock_completion(
        messages, model=None, temperature=None, max_tokens=None
    ):
        # Extract task from messages
        task = messages[-1]["content"]

        # Generate appropriate code based on task
        if "fibonacci" in task.lower():
            code = """def fibonacci(n):
    if n <= 1:
        return n
    return fibonacci(n-1) + fibonacci(n-2)

result = fibonacci(10)
print(result)"""
        elif "factorial" in task.lower():
            code = """def factorial(n):
    if n == 0:
        return 1
    return n * factorial(n-1)

result = factorial(5)
print(result)"""
        elif "sum" in task.lower() or "range" in task.lower():
            code = """result = sum(range(1, 101))
print(result)"""
        else:
            code = """# Generic code
result = 42
print(result)"""

        return LLMResponse(
            content=code,
            model=model or "ollama/llama3.2",
            usage=LLMUsage(
                prompt_tokens=50, completion_tokens=100, total_tokens=150
            ),
        )

    monkeypatch.setattr(adapter, "completion", mock_completion)
    return adapter


@pytest.fixture
def docker_runtime() -> DockerRuntime:
    """Create real Docker runtime."""
    config = RuntimeConfig(
        image="python:3.12-slim",
        memory_limit="128m",
        cpu_limit=0.5,
        timeout=10,
    )
    return DockerRuntime(config=config)


@pytest.fixture
def code_agent(
    event_bus: EventBus,
    mock_llm_adapter: LLMAdapter,
    docker_runtime: DockerRuntime,
) -> CodeAgent:
    """Create CodeAgent with real components."""
    config = AgentConfig(
        agent_id="integration_test_agent",
        name="IntegrationCodeAgent",
        llm_model="ollama/llama3.2",
    )
    return CodeAgent(
        config=config,
        event_bus=event_bus,
        llm_adapter=mock_llm_adapter,
        runtime=docker_runtime,
    )


class TestCodeAgentEndToEnd:
    """Test complete CodeAgent workflows."""

    @pytest.mark.asyncio
    async def test_fibonacci_task_complete_flow(
        self, code_agent: CodeAgent, event_bus: EventBus
    ) -> None:
        """Test complete flow: task → LLM → Docker → result."""
        # Track published events
        published_events = []

        async def event_collector(event):
            published_events.append(event)

        event_bus.subscribe(EventType.ACTION, event_collector)
        event_bus.subscribe(EventType.OBSERVATION, event_collector)

        # Execute fibonacci task
        result = await code_agent.execute("Calculate fibonacci(10)")

        # Verify result
        assert "55" in result
        assert code_agent.status == AgentStatus.IDLE

        # Verify events were published
        assert len(published_events) >= 2  # At least ACTION + OBSERVATION

        action_events = [
            e for e in published_events if e.event_type == EventType.ACTION
        ]
        observation_events = [
            e
            for e in published_events
            if e.event_type == EventType.OBSERVATION
        ]

        assert len(action_events) >= 1
        assert len(observation_events) >= 1

    @pytest.mark.asyncio
    async def test_factorial_task_complete_flow(
        self, code_agent: CodeAgent
    ) -> None:
        """Test factorial calculation end-to-end."""
        result = await code_agent.execute("Calculate factorial of 5")

        # Verify correct result
        assert "120" in result
        assert code_agent.status == AgentStatus.IDLE

    @pytest.mark.asyncio
    async def test_sum_range_task_complete_flow(
        self, code_agent: CodeAgent
    ) -> None:
        """Test sum of range calculation end-to-end."""
        result = await code_agent.execute("Sum numbers from 1 to 100")

        # Verify correct result
        assert "5050" in result
        assert code_agent.status == AgentStatus.IDLE

    @pytest.mark.asyncio
    async def test_multiple_sequential_tasks(
        self, code_agent: CodeAgent
    ) -> None:
        """Test multiple tasks executed sequentially."""
        # Task 1
        result1 = await code_agent.execute("Calculate fibonacci(10)")
        assert "55" in result1

        # Task 2
        result2 = await code_agent.execute("Calculate factorial of 5")
        assert "120" in result2

        # Task 3
        result3 = await code_agent.execute("Sum numbers from 1 to 100")
        assert "5050" in result3

        # Agent should be idle after each
        assert code_agent.status == AgentStatus.IDLE


class TestCodeAgentStateManagement:
    """Test agent state management in real scenarios."""

    @pytest.mark.asyncio
    async def test_state_transitions(
        self, code_agent: CodeAgent, event_bus: EventBus
    ) -> None:
        """Test agent state transitions during execution."""
        state_changes = []

        async def state_tracker(event):
            if event.event_type == EventType.ACTION:
                state_changes.append(
                    ("action", code_agent.status.value)
                )
            elif event.event_type == EventType.OBSERVATION:
                state_changes.append(
                    ("observation", code_agent.status.value)
                )

        event_bus.subscribe(EventType.ACTION, state_tracker)
        event_bus.subscribe(EventType.OBSERVATION, state_tracker)

        # Execute task
        await code_agent.execute("Calculate fibonacci(10)")

        # Should have state transitions
        assert len(state_changes) >= 2

    @pytest.mark.asyncio
    async def test_agent_available_after_task(
        self, code_agent: CodeAgent
    ) -> None:
        """Test agent is available after task completion."""
        # Initially available
        assert code_agent.is_available()

        # Execute task
        await code_agent.execute("Calculate fibonacci(10)")

        # Should be available again
        assert code_agent.is_available()
        assert code_agent.status == AgentStatus.IDLE


class TestCodeAgentErrorHandling:
    """Test error handling in real scenarios."""

    @pytest.mark.asyncio
    async def test_invalid_python_code(
        self, event_bus: EventBus, docker_runtime: DockerRuntime
    ) -> None:
        """Test handling of invalid Python code from LLM."""
        # Create adapter that returns invalid code
        adapter = LLMAdapter(default_model="ollama/llama3.2")

        async def bad_completion(
            messages, model=None, temperature=None, max_tokens=None
        ):
            return LLMResponse(
                content="print('unclosed string",  # Invalid syntax
                model=model or "ollama/llama3.2",
                usage=LLMUsage(
                    prompt_tokens=10,
                    completion_tokens=10,
                    total_tokens=20,
                ),
            )

        import types

        adapter.completion = types.MethodType(bad_completion, adapter)

        # Create agent with bad adapter
        config = AgentConfig(
            agent_id="bad_agent",
            name="BadAgent",
            llm_model="ollama/llama3.2",
        )
        agent = CodeAgent(
            config=config,
            event_bus=event_bus,
            llm_adapter=adapter,
            runtime=docker_runtime,
        )

        # Execute should handle error
        result = await agent.execute("Test task")

        # Should contain error info
        assert result is not None
        assert agent.status == AgentStatus.ERROR


class TestCodeAgentRealDocker:
    """Test CodeAgent with real Docker edge cases."""

    @pytest.mark.asyncio
    async def test_long_running_task(
        self, event_bus: EventBus, mock_llm_adapter: LLMAdapter
    ) -> None:
        """Test task that takes longer to execute."""
        # Create runtime with longer timeout
        config = RuntimeConfig(
            image="python:3.12-slim",
            memory_limit="128m",
            timeout=5,  # 5 second timeout
        )
        runtime = DockerRuntime(config=config)

        agent_config = AgentConfig(
            agent_id="long_agent",
            name="LongRunningAgent",
            llm_model="ollama/llama3.2",
        )
        agent = CodeAgent(
            config=agent_config,
            event_bus=event_bus,
            llm_adapter=mock_llm_adapter,
            runtime=runtime,
        )

        # Task should complete within timeout
        result = await agent.execute("Calculate fibonacci(10)")
        assert "55" in result

    @pytest.mark.asyncio
    async def test_memory_constrained_execution(
        self, event_bus: EventBus, mock_llm_adapter: LLMAdapter
    ) -> None:
        """Test execution with memory constraints."""
        # Create runtime with minimal memory
        config = RuntimeConfig(
            image="python:3.12-slim",
            memory_limit="64m",  # Very limited
            timeout=10,
        )
        runtime = DockerRuntime(config=config)

        agent_config = AgentConfig(
            agent_id="mem_agent",
            name="MemoryConstrainedAgent",
            llm_model="ollama/llama3.2",
        )
        agent = CodeAgent(
            config=agent_config,
            event_bus=event_bus,
            llm_adapter=mock_llm_adapter,
            runtime=runtime,
        )

        # Simple task should still work
        result = await agent.execute("Calculate fibonacci(10)")
        assert "55" in result


class TestCodeAgentEventLogging:
    """Test event logging in real scenarios."""

    @pytest.mark.asyncio
    async def test_event_log_completeness(
        self, code_agent: CodeAgent, event_bus: EventBus
    ) -> None:
        """Test event log captures all events."""
        # Execute task
        await code_agent.execute("Calculate fibonacci(10)")

        # Get event log
        log = event_bus.get_event_log()

        # Should have events logged
        assert len(log) >= 2

        # Should have both ACTION and OBSERVATION
        event_types = {e.event_type for e in log}
        assert EventType.ACTION in event_types
        assert EventType.OBSERVATION in event_types

    @pytest.mark.asyncio
    async def test_event_log_filtered_by_type(
        self, code_agent: CodeAgent, event_bus: EventBus
    ) -> None:
        """Test filtering event log by type."""
        # Execute task
        await code_agent.execute("Calculate fibonacci(10)")

        # Get filtered logs
        action_log = event_bus.get_event_log(
            event_type=EventType.ACTION
        )
        observation_log = event_bus.get_event_log(
            event_type=EventType.OBSERVATION
        )

        # Both should have entries
        assert len(action_log) >= 1
        assert len(observation_log) >= 1

        # All should be correct type
        assert all(
            e.event_type == EventType.ACTION for e in action_log
        )
        assert all(
            e.event_type == EventType.OBSERVATION
            for e in observation_log
        )

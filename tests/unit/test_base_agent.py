"""Unit tests for BaseAgent (Test-First per Article III)."""

import pytest

from omnidrive.agents.base_agent import BaseAgent
from omnidrive.core.event_bus import EventBus
from omnidrive.core.models import (
    AgentConfig,
    AgentStatus,
    Event,
    EventType,
)


class MockLLMAdapter:
    """Mock LLM adapter for testing."""

    def __init__(self) -> None:
        self.call_history: list[dict] = []

    async def completion(
        self, prompt: str, model: str = "gpt-4", temperature: float = 0.7
    ) -> "MockLLMResponse":
        """Mock completion method."""
        self.call_history.append(
            {"prompt": prompt, "model": model, "temperature": temperature}
        )
        return MockLLMResponse(text="Mock LLM response")


class MockLLMResponse:
    """Mock LLM response."""

    def __init__(self, text: str) -> None:
        self.text = text


class MockTool:
    """Mock tool for testing."""

    def __init__(self, name: str) -> None:
        self.name = name
        self.call_history: list[dict] = []

    async def execute(self, **kwargs) -> str:
        """Mock execute method."""
        self.call_history.append(kwargs)
        return f"Mock result for {self.name}"


class ConcreteAgent(BaseAgent):
    """Concrete agent implementation for testing."""

    async def execute(self, task: str) -> str:
        """Execute task with simple logic."""
        self.state.status = AgentStatus.WORKING
        self.state.current_task = task

        await self._publish_action("execute_task", {"task": task})

        # Simulate some work
        result = f"Completed: {task}"

        await self._publish_observation(result)

        self.state.status = AgentStatus.IDLE
        self.state.current_task = None

        return result


@pytest.fixture
def event_bus() -> EventBus:
    """Create a fresh EventBus instance."""
    return EventBus()


@pytest.fixture
def llm_adapter() -> MockLLMAdapter:
    """Create a mock LLM adapter."""
    return MockLLMAdapter()


@pytest.fixture
def agent_config() -> AgentConfig:
    """Create a sample agent config."""
    return AgentConfig(
        agent_id="test-agent-1",
        name="Test Agent",
        llm_model="gpt-4",
        max_iterations=5,
        timeout=60,
    )


@pytest.fixture
def concrete_agent(
    agent_config: AgentConfig,
    event_bus: EventBus,
    llm_adapter: MockLLMAdapter,
) -> ConcreteAgent:
    """Create a concrete agent instance."""
    return ConcreteAgent(
        config=agent_config,
        event_bus=event_bus,
        llm_adapter=llm_adapter,
        tools=[],
    )


class TestBaseAgentInitialization:
    """Test BaseAgent initialization."""

    def test_agent_initialized_with_config(
        self, concrete_agent: ConcreteAgent, agent_config: AgentConfig
    ) -> None:
        """Agent should be initialized with provided config."""
        assert concrete_agent.config.agent_id == agent_config.agent_id
        assert concrete_agent.config.name == agent_config.name
        assert concrete_agent.config.llm_model == agent_config.llm_model
        assert concrete_agent.config.max_iterations == 5
        assert concrete_agent.config.timeout == 60

    def test_agent_initialized_with_idle_state(
        self, concrete_agent: ConcreteAgent
    ) -> None:
        """Agent should start in idle state."""
        assert concrete_agent.state.status == AgentStatus.IDLE
        assert concrete_agent.state.current_task is None
        assert concrete_agent.state.iteration == 0

    def test_agent_has_event_bus_reference(
        self, concrete_agent: ConcreteAgent, event_bus: EventBus
    ) -> None:
        """Agent should have reference to event bus."""
        assert concrete_agent.event_bus is event_bus

    def test_agent_has_llm_adapter_reference(
        self, concrete_agent: ConcreteAgent, llm_adapter: MockLLMAdapter
    ) -> None:
        """Agent should have reference to LLM adapter."""
        assert concrete_agent.llm is llm_adapter


class TestBaseAgentStateManagement:
    """Test BaseAgent state management."""

    def test_agent_state_is_available_when_idle(
        self, concrete_agent: ConcreteAgent
    ) -> None:
        """Agent should be available when idle."""
        assert concrete_agent.state.is_available()

    def test_agent_state_not_available_when_working(
        self, concrete_agent: ConcreteAgent
    ) -> None:
        """Agent should not be available when working."""
        concrete_agent.state.status = AgentStatus.WORKING
        assert not concrete_agent.state.is_available()

    def test_agent_state_not_available_when_error(
        self, concrete_agent: ConcreteAgent
    ) -> None:
        """Agent should not be available when in error state."""
        concrete_agent.state.status = AgentStatus.ERROR
        assert not concrete_agent.state.is_available()


class TestBaseAgentEventPublishing:
    """Test BaseAgent event publishing."""

    @pytest.mark.asyncio
    async def test_publish_action_event(
        self, concrete_agent: ConcreteAgent, event_bus: EventBus
    ) -> None:
        """_publish_action should publish action event to event bus."""
        await concrete_agent._publish_action(
            "test_action", {"param1": "value1"}
        )

        event_log = event_bus.get_event_log(EventType.ACTION)
        assert len(event_log) == 1
        assert event_log[0].event_type == EventType.ACTION
        assert event_log[0].source == "test-agent-1"
        assert event_log[0].payload["action"] == "test_action"
        assert event_log[0].payload["params"]["param1"] == "value1"

    @pytest.mark.asyncio
    async def test_publish_observation_event(
        self, concrete_agent: ConcreteAgent, event_bus: EventBus
    ) -> None:
        """_publish_observation should publish observation event."""
        await concrete_agent._publish_observation("Test observation")

        event_log = event_bus.get_event_log(EventType.OBSERVATION)
        assert len(event_log) == 1
        assert event_log[0].event_type == EventType.OBSERVATION
        assert event_log[0].source == "test-agent-1"
        assert event_log[0].payload["observation"] == "Test observation"


class TestConcreteAgentExecution:
    """Test concrete agent execution logic."""

    @pytest.mark.asyncio
    async def test_execute_task(self, concrete_agent: ConcreteAgent) -> None:
        """Execute should complete task and return result."""
        result = await concrete_agent.execute("Test task")

        assert result == "Completed: Test task"
        assert concrete_agent.state.status == AgentStatus.IDLE
        assert concrete_agent.state.current_task is None

    @pytest.mark.asyncio
    async def test_execute_publishes_action_event(
        self, concrete_agent: ConcreteAgent, event_bus: EventBus
    ) -> None:
        """Execute should publish action event."""
        await concrete_agent.execute("Test task")

        action_events = event_bus.get_event_log(EventType.ACTION)
        assert len(action_events) == 1
        assert action_events[0].payload["action"] == "execute_task"
        assert action_events[0].payload["params"]["task"] == "Test task"

    @pytest.mark.asyncio
    async def test_execute_publishes_observation_event(
        self, concrete_agent: ConcreteAgent, event_bus: EventBus
    ) -> None:
        """Execute should publish observation event."""
        await concrete_agent.execute("Test task")

        obs_events = event_bus.get_event_log(EventType.OBSERVATION)
        assert len(obs_events) == 1
        assert obs_events[0].payload["observation"] == "Completed: Test task"

    @pytest.mark.asyncio
    async def test_execute_updates_state_during_execution(
        self, concrete_agent: ConcreteAgent
    ) -> None:
        """Execute should update agent state during execution."""
        # State before execution
        assert concrete_agent.state.status == AgentStatus.IDLE

        # Create a flag to check state during execution
        state_during_execution = None

        async def capture_state(event: Event) -> None:
            nonlocal state_during_execution
            if event.payload.get("action") == "execute_task":
                state_during_execution = concrete_agent.state.status

        event_bus = concrete_agent.event_bus
        event_bus.subscribe(EventType.ACTION, capture_state)

        await concrete_agent.execute("Test task")

        # State should have been WORKING during execution
        assert state_during_execution == AgentStatus.WORKING


class TestBaseAgentAbstractMethod:
    """Test BaseAgent abstract method requirement."""

    def test_cannot_instantiate_base_agent_directly(
        self, agent_config: AgentConfig, event_bus: EventBus
    ) -> None:
        """BaseAgent cannot be instantiated directly (abstract class)."""
        with pytest.raises(TypeError):
            BaseAgent(  # type: ignore
                config=agent_config,
                event_bus=event_bus,
                llm_adapter=MockLLMAdapter(),
                tools=[],
            )

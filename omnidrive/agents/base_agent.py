"""Base agent implementation (ADR-002 EventBus integration)."""

from abc import ABC, abstractmethod
from typing import Any

from omnidrive.core.event_bus import EventBus
from omnidrive.core.models import AgentConfig, AgentState, Event, EventType


class BaseAgent(ABC):
    """Base agent class for all OmniDrive agents.

    Implements event-driven architecture with:
    - Event publishing for actions and observations
    - State management
    - LLM adapter integration
    - Tool registry access

    References:
    - ADR-002: EventBus Pub/Sub architecture
    - design-api-interfaces.md: BaseAgent specification
    """

    def __init__(
        self,
        config: AgentConfig,
        event_bus: EventBus,
        llm_adapter: Any,  # LLMAdapter when implemented
        tools: list[Any],  # Tool when implemented
    ) -> None:
        """Initialize base agent.

        Args:
            config: Agent configuration
            event_bus: EventBus instance for pub/sub
            llm_adapter: LLM adapter for model interactions
            tools: List of available tools
        """
        self.config = config
        self.event_bus = event_bus
        self.llm = llm_adapter
        self.tools = tools
        self.state = AgentState(agent_id=config.agent_id)

    @abstractmethod
    async def execute(self, task: str) -> str:
        """Execute task and return result.

        Must be implemented by concrete agent classes.

        Args:
            task: Task description to execute

        Returns:
            Task execution result

        Note:
            Implementations should:
            1. Update self.state during execution
            2. Publish action events via _publish_action
            3. Publish observation events via _publish_observation
            4. Return to idle state after completion
        """
        pass

    async def _publish_action(
        self, action: str, params: dict[str, Any]
    ) -> None:
        """Publish action event to event bus.

        Args:
            action: Action name
            params: Action parameters
        """
        event = Event(
            event_type=EventType.ACTION,
            source=self.config.agent_id,
            payload={"action": action, "params": params},
        )
        await self.event_bus.publish(event)

    async def _publish_observation(self, observation: str) -> None:
        """Publish observation event to event bus.

        Args:
            observation: Observation text
        """
        event = Event(
            event_type=EventType.OBSERVATION,
            source=self.config.agent_id,
            payload={"observation": observation},
        )
        await self.event_bus.publish(event)

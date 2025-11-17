"""Data models for events, tasks, and agents."""

from datetime import datetime
from enum import Enum
from typing import Any
from uuid import uuid4

from pydantic import BaseModel, Field


class EventType(str, Enum):
    """Event type enumeration."""

    ACTION = "action"
    OBSERVATION = "observation"
    SYSTEM = "system"


class Event(BaseModel):
    """Immutable event model."""

    event_id: str = Field(default_factory=lambda: str(uuid4()))
    event_type: EventType
    timestamp: datetime = Field(default_factory=datetime.now)
    payload: dict[str, Any]
    source: str
    sequence_number: int = 0

    model_config = {"frozen": True}


class ActionEvent(Event):
    """Action event."""

    event_type: EventType = EventType.ACTION

    @property
    def action_name(self) -> str:
        """Get action name from payload."""
        return self.payload.get("action", "unknown")


class ObservationEvent(Event):
    """Observation event."""

    event_type: EventType = EventType.OBSERVATION

    @property
    def observation_text(self) -> str:
        """Get observation text from payload."""
        return self.payload.get("observation", "")


class SystemEvent(Event):
    """System event."""

    event_type: EventType = EventType.SYSTEM


class TaskStatus(str, Enum):
    """Task status enumeration."""

    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"


class TaskPriority(str, Enum):
    """Task priority enumeration."""

    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


class Task(BaseModel):
    """Task model with state machine."""

    task_id: str = Field(default_factory=lambda: str(uuid4()))
    description: str
    status: TaskStatus = TaskStatus.PENDING
    priority: TaskPriority = TaskPriority.MEDIUM
    created_at: datetime = Field(default_factory=datetime.now)
    updated_at: datetime = Field(default_factory=datetime.now)
    assigned_agent_id: str | None = None
    result: dict[str, Any] | None = None
    error: str | None = None

    def mark_running(self, agent_id: str) -> None:
        """Mark task as running."""
        self.status = TaskStatus.RUNNING
        self.assigned_agent_id = agent_id
        self.updated_at = datetime.now()

    def mark_completed(self, result: dict[str, Any]) -> None:
        """Mark task as completed."""
        self.status = TaskStatus.COMPLETED
        self.result = result
        self.updated_at = datetime.now()

    def mark_failed(self, error: str) -> None:
        """Mark task as failed."""
        self.status = TaskStatus.FAILED
        self.error = error
        self.updated_at = datetime.now()


class AgentStatus(str, Enum):
    """Agent status enumeration."""

    IDLE = "idle"
    WORKING = "working"
    WAITING = "waiting"
    ERROR = "error"


class AgentConfig(BaseModel):
    """Agent configuration."""

    agent_id: str
    name: str
    llm_model: str = "ollama/llama3.2"
    max_iterations: int = 10
    timeout: int = 300


class AgentState(BaseModel):
    """Agent state."""

    agent_id: str
    status: AgentStatus = AgentStatus.IDLE
    current_task: str | None = None
    iteration: int = 0

    def is_available(self) -> bool:
        """Check if agent is available for new tasks."""
        return self.status == AgentStatus.IDLE


class LLMUsage(BaseModel):
    """LLM usage statistics."""

    prompt_tokens: int
    completion_tokens: int
    total_tokens: int


class LLMResponse(BaseModel):
    """LLM response."""

    text: str
    tool_calls: list[dict[str, Any]] | None = None
    model: str
    usage: LLMUsage
    finish_reason: str  # "stop" | "length" | "tool_calls"


class RuntimeConfig(BaseModel):
    """Runtime configuration for Docker sandbox."""

    image: str = "python:3.12-slim"
    mem_limit: str = "512m"
    cpu_quota: int = 50000  # 50% of 1 CPU
    pids_limit: int = 100
    timeout: int = 30
    network_mode: str = "none"
    working_dir: str = "/workspace"


class ExecutionResult(BaseModel):
    """Execution result from runtime."""

    stdout: str
    stderr: str
    exit_code: int
    execution_time: float

    def is_success(self) -> bool:
        """Check if execution was successful."""
        return self.exit_code == 0

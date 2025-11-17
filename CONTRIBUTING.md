# Contributing to OmniDrive

Thank you for your interest in contributing to OmniDrive! This document provides guidelines and workflows for contributors.

## 🎯 Philosophy: MUSUBI SDD

OmniDrive follows **MUSUBI** (Ultimate Specification Driven Development), a methodology that emphasizes:

1. **Specification First**: Requirements → Design → Implementation
2. **Test-First Development**: Tests before code (TDD)
3. **Constitutional Governance**: 9 Articles guide all decisions
4. **Simplicity Gate**: Components must be <200 LOC
5. **Integration-First Testing**: Real workflows over mocks

## 📜 Constitutional Articles

All contributions must comply with the [9 Constitutional Articles](steering/rules/constitution.md):

| Article | Mandate | Impact on Contributors |
|---------|---------|------------------------|
| I | Simplicity Gate | Components <200 LOC, split if needed |
| II | CLI Mandate | All features accessible via CLI |
| III | Test-First | Write tests before implementation |
| IV | Event-Driven | Use EventBus for agent communication |
| V | Agent Protocol | Extend BaseAgent for new agents |
| VI | LLM Abstraction | Use LLMAdapter, never call LLM APIs directly |
| VII | Simplicity First | Start simple, add complexity only when proven necessary |
| VIII | Sandbox Execution | All code execution must be isolated (Docker) |
| IX | Integration-First | Test real workflows, minimize mocking |

## 🚀 Getting Started

### 1. Fork and Clone

```bash
# Fork the repository on GitHub
# Then clone your fork
git clone https://github.com/YOUR_USERNAME/OmniDrive.git
cd OmniDrive

# Add upstream remote
git remote add upstream https://github.com/nahisaho/OmniDrive.git
```

### 2. Set Up Development Environment

```bash
# Create virtual environment
python -m venv .venv
source .venv/bin/activate  # Linux/Mac
# .venv\Scripts\activate   # Windows

# Install in development mode with all dependencies
pip install -e ".[dev]"

# Install Ollama
# Windows: https://ollama.ai/download/windows
# Linux: curl -fsSL https://ollama.ai/install.sh | sh

# Pull LLM model
ollama pull llama3.2

# Install Docker (for integration tests)
# https://docs.docker.com/get-docker/
```

### 3. Verify Installation

```bash
# Run unit tests
pytest tests/unit/ -v

# Check coverage
pytest tests/unit/ --cov=omnidrive --cov-report=term-missing

# Run CLI
omnidrive version
```

## 📋 Development Workflow

### Step 1: Requirements (EARS Format)

Create EARS-formatted requirements in `steering/requirements/<feature>.md`:

```markdown
# Feature: New Agent Type

## Ubiquitous Requirements
- **U1**: The system shall provide an abstract BaseAgent class for all agents

## Event-Driven Requirements
- **E1**: WHEN an agent receives a task, the system shall publish a TaskStarted event

## State-Driven Requirements
- **S1**: WHILE an agent is in BUSY state, the system shall reject new tasks

## Unwanted Behaviors
- **UB1**: The system shall NOT allow agents to call LLM APIs directly

## Optional Features
- **O1**: The system MAY support custom agent configurations
```

### Step 2: Design (C4 + ADR)

Create design documents:

**C4 Diagram** (`steering/design/<feature>.md`):
```markdown
# C4: New Agent Architecture

## Context Diagram
[User] --> [OmniDrive System]

## Container Diagram
[CLI] --> [EventBus] --> [NewAgent]
                      --> [LLMAdapter]
                      --> [DockerRuntime]

## Component Diagram
NewAgent:
  - execute() -> Task result
  - _generate_prompt() -> LLM prompt
  - _validate_result() -> bool
```

**ADR** (`steering/design/adr-<number>-<feature>.md`):
```markdown
# ADR-005: New Agent Design

## Status
Proposed

## Context
We need a new agent type for X functionality.

## Decision
Implement NewAgent extending BaseAgent with Y approach.

## Consequences
- Positive: Reuses BaseAgent infrastructure
- Negative: Requires additional Docker image
```

### Step 3: Test-First Implementation

#### 3.1 Write Failing Tests

```bash
# Create test file
touch tests/unit/test_new_agent.py
```

```python
# tests/unit/test_new_agent.py
import pytest
from omnidrive.agents.new_agent import NewAgent
from omnidrive.core.models import AgentConfig

@pytest.fixture
def agent(mock_event_bus, mock_llm_adapter):
    config = AgentConfig(agent_id="test", name="TestAgent")
    return NewAgent(config, mock_event_bus, mock_llm_adapter)

@pytest.mark.asyncio
async def test_new_agent_executes_task(agent):
    """NewAgent should execute task and return result"""
    result = await agent.execute("test task")
    assert result is not None
    assert agent.state == "IDLE"

@pytest.mark.asyncio
async def test_new_agent_publishes_events(agent, mock_event_bus):
    """NewAgent should publish TaskStarted and TaskCompleted events"""
    await agent.execute("test task")
    assert mock_event_bus.publish.call_count == 2
```

#### 3.2 Run Tests (Should Fail)

```bash
pytest tests/unit/test_new_agent.py -v
# Expected: FAILED (module not found)
```

#### 3.3 Implement Minimum Code

```python
# omnidrive/agents/new_agent.py
from omnidrive.agents.base_agent import BaseAgent
from omnidrive.core.models import AgentConfig

class NewAgent(BaseAgent):
    """New agent implementation (<200 LOC per Article I)"""
    
    async def execute(self, task: str) -> str:
        """Execute task and return result"""
        await self._set_state("BUSY")
        try:
            # 1. Generate prompt
            prompt = self._generate_prompt(task)
            
            # 2. Call LLM via adapter (Article VI)
            response = await self.llm_adapter.completion(prompt)
            
            # 3. Validate result
            if not self._validate_result(response):
                raise ValueError("Invalid result")
            
            # 4. Store in memory
            await self.memory.store(f"Task: {task}", response)
            
            # 5. Return result
            return response
        finally:
            await self._set_state("IDLE")
    
    def _generate_prompt(self, task: str) -> str:
        """Generate LLM prompt from task"""
        return f"Execute: {task}"
    
    def _validate_result(self, result: str) -> bool:
        """Validate execution result"""
        return len(result) > 0
```

#### 3.4 Run Tests (Should Pass)

```bash
pytest tests/unit/test_new_agent.py -v
# Expected: PASSED (all tests green)
```

#### 3.5 Check Coverage

```bash
pytest tests/unit/test_new_agent.py --cov=omnidrive.agents.new_agent --cov-report=term-missing
# Target: 95%+ coverage
```

### Step 4: Integration Tests (Article IX)

Create integration tests in `tests/integration/test_new_agent_integration.py`:

```python
import pytest
from omnidrive.agents.new_agent import NewAgent
from omnidrive.core.event_bus import EventBus
from omnidrive.llm.llm_adapter import LLMAdapter
from omnidrive.core.models import AgentConfig

@pytest.mark.asyncio
async def test_new_agent_end_to_end():
    """Integration test: Real EventBus, LLM (mocked), Memory"""
    # Real components (only LLM mocked per Article IX)
    event_bus = EventBus()
    llm = LLMAdapter()  # Mock if Ollama unavailable
    
    agent = NewAgent(
        config=AgentConfig(agent_id="test", name="TestAgent"),
        event_bus=event_bus,
        llm_adapter=llm
    )
    
    # Execute real workflow
    result = await agent.execute("test task")
    
    # Verify real event was published
    events = event_bus.get_events()
    assert len(events) == 2
    assert events[0].type == "TaskStarted"
    assert events[1].type == "TaskCompleted"
```

### Step 5: Documentation

Update relevant docs:

```bash
# Update README.md (add new agent to features)
# Update CHANGELOG.md (add to Unreleased section)
# Create docs/agents/new_agent.md (detailed guide)
```

### Step 6: Submit Pull Request

```bash
# Create feature branch
git checkout -b feature/new-agent

# Commit changes
git add .
git commit -m "feat: Add NewAgent implementation

- Implements EARS requirements in steering/requirements/new-agent.md
- Follows BaseAgent protocol (Article V)
- 100% test coverage (15 unit + 3 integration tests)
- <200 LOC (Article I compliance)
- ADR-005 documents design decisions"

# Push to your fork
git push origin feature/new-agent

# Create PR on GitHub
```

## 🧪 Testing Guidelines

### Test Categories

1. **Unit Tests** (`tests/unit/`)
   - Fast, isolated component tests
   - Mock external dependencies (EventBus, LLM, Docker)
   - Target: 95%+ coverage per component

2. **Integration Tests** (`tests/integration/`)
   - Real components (only LLM mocked)
   - Real async flows with asyncio
   - Real Docker containers (when available)
   - Target: All critical workflows covered

3. **E2E Tests** (`tests/e2e/`) - Coming in Phase 2
   - Full CLI workflows
   - Real user scenarios
   - No mocking

### Running Tests

```bash
# All tests
pytest tests/ -v

# Unit tests only (fast)
pytest tests/unit/ -v

# Integration tests only (slower)
pytest tests/integration/ -v

# Specific test file
pytest tests/unit/test_new_agent.py -v

# With coverage
pytest tests/unit/ --cov=omnidrive --cov-report=html
# Open htmlcov/index.html in browser

# Watch mode (requires pytest-watch)
ptw tests/unit/ -- -v
```

### Test Fixtures

Common fixtures in `tests/conftest.py`:

```python
@pytest.fixture
def mock_event_bus():
    """Mocked EventBus for unit tests"""
    return AsyncMock(spec=EventBus)

@pytest.fixture
def mock_llm_adapter():
    """Mocked LLMAdapter for unit tests"""
    llm = AsyncMock(spec=LLMAdapter)
    llm.completion.return_value = "test response"
    return llm

@pytest.fixture
def mock_docker_runtime():
    """Mocked DockerRuntime for unit tests"""
    runtime = AsyncMock(spec=DockerRuntime)
    runtime.execute.return_value = "execution result"
    return runtime
```

## 📏 Code Style

### Python Style Guide

- **Formatter**: Black (line length 100)
- **Linter**: Ruff
- **Type Hints**: Required for all public APIs
- **Docstrings**: Google style

```bash
# Format code
black omnidrive/

# Lint code
ruff check omnidrive/

# Type check
mypy omnidrive/
```

### Example Code

```python
from typing import Optional
import asyncio

class NewAgent(BaseAgent):
    """New agent for X functionality.
    
    This agent extends BaseAgent to provide Y capability.
    Per Article I, this component is <200 LOC.
    
    Attributes:
        config: Agent configuration
        event_bus: Event publication system
        llm_adapter: LLM abstraction layer
    
    Example:
        >>> agent = NewAgent(config, event_bus, llm_adapter)
        >>> result = await agent.execute("task")
        >>> print(result)
    """
    
    def __init__(
        self,
        config: AgentConfig,
        event_bus: EventBus,
        llm_adapter: LLMAdapter,
    ) -> None:
        """Initialize NewAgent.
        
        Args:
            config: Agent configuration with id, name, etc.
            event_bus: EventBus instance for event publishing
            llm_adapter: LLMAdapter for LLM interactions
        """
        super().__init__(config, event_bus)
        self.llm_adapter = llm_adapter
    
    async def execute(self, task: str) -> str:
        """Execute task and return result.
        
        Args:
            task: Task description in natural language
        
        Returns:
            Execution result as string
        
        Raises:
            ValueError: If task is empty or result is invalid
        
        Example:
            >>> result = await agent.execute("Calculate 2+2")
            >>> assert result == "4"
        """
        if not task:
            raise ValueError("Task cannot be empty")
        
        await self._set_state("BUSY")
        try:
            result = await self._execute_internal(task)
            return result
        finally:
            await self._set_state("IDLE")
```

## 🐛 Bug Reports

When reporting bugs, include:

1. **Environment**:
   - Python version (`python --version`)
   - OmniDrive version (`omnidrive version`)
   - OS (Windows/Linux/macOS)
   - Docker version (`docker --version`)
   - Ollama version (`ollama --version`)

2. **Reproduction Steps**:
   ```bash
   # Clear, minimal steps to reproduce
   omnidrive run "test task"
   # Expected: Success
   # Actual: Error message
   ```

3. **Logs**:
   ```bash
   # Enable debug logging
   export OMNIDRIVE_LOG_LEVEL=DEBUG
   omnidrive run "test task" 2>&1 | tee error.log
   ```

4. **Test Case** (if possible):
   ```python
   @pytest.mark.asyncio
   async def test_bug_reproduction():
       """Reproduces bug #123"""
       agent = CodeAgent(...)
       with pytest.raises(ExpectedError):
           await agent.execute("problematic task")
   ```

## 🎯 Contribution Types

### 1. New Agents

- Follow BaseAgent protocol (Article V)
- Keep <200 LOC (Article I)
- Use LLMAdapter (Article VI)
- Sandbox execution if running code (Article VIII)
- Create EARS requirements + ADR

### 2. Bug Fixes

- Add regression test first
- Fix minimum code to pass test
- Update CHANGELOG.md

### 3. Documentation

- Fix typos, improve clarity
- Add examples, tutorials
- Update README.md for major changes

### 4. Tests

- Increase coverage (target: 95%+)
- Add integration tests for real workflows
- E2E tests for CLI commands

## ✅ Pull Request Checklist

Before submitting PR:

- [ ] Tests pass: `pytest tests/unit/ -v`
- [ ] Coverage ≥95%: `pytest tests/unit/ --cov`
- [ ] Code formatted: `black omnidrive/`
- [ ] Linting clean: `ruff check omnidrive/`
- [ ] Type checking: `mypy omnidrive/`
- [ ] Constitutional compliance (9 Articles)
- [ ] CHANGELOG.md updated
- [ ] Documentation updated (if needed)
- [ ] ADR created (for design decisions)
- [ ] Integration tests added (for workflows)

## 📞 Communication

- **GitHub Issues**: Bug reports, feature requests
- **GitHub Discussions**: Questions, ideas, community
- **Pull Requests**: Code contributions

## 📜 License

By contributing, you agree that your contributions will be licensed under the MIT License.

---

**Thank you for contributing to OmniDrive!**

*Built with ❤️ using MUSUBI SDD*

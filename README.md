# OmniDrive

**Multi-agent AI system with code execution capabilities**

OmniDrive is a modular, event-driven multi-agent system designed for autonomous task execution with sandboxed code generation and execution. Built following MUSUBI (Ultimate Specification Driven Development) methodology.

## 🎯 Features

- **Multi-Agent Architecture**: Event-driven agent communication via EventBus
- **Code Generation & Execution**: LLM-powered Python code generation with Docker sandbox
- **Memory System**: SimpleRAG with keyword-based recall (no external APIs)
- **CLI Interface**: Typer-based command-line tool
- **Security-First**: Docker containerization with resource limits (ADR-004)
- **Ollama Integration**: Local LLM execution (no API keys required)

## 📊 Project Status

**Phase 1 Complete** ✅

- **Test Coverage**: 81.71% (118 tests passing)
- **Unit Tests**: 90 tests (100% coverage on core components)
- **Integration Tests**: 28 tests (real async, memory, EventBus)
- **Code Quality**: All components <200 LOC (Article VII compliance)

### Component Coverage

| Component | Coverage | Tests | Status |
|-----------|----------|-------|--------|
| BaseAgent | 100% | 14 | ✅ |
| CodeAgent | 100% | 11 | ✅ |
| EventBus | 100% | 10 + 8 | ✅ |
| LLMAdapter | 100% | 12 | ✅ |
| MemorySystem | 100% | 15 + 20 | ✅ |
| DockerRuntime | 100% | 15 | ✅ |
| CLI | 51.77% | 13 | ✅ |

## 🚀 Quick Start

### Prerequisites

```bash
# Install Ollama
# Windows: https://ollama.ai/download/windows
# Linux:
curl -fsSL https://ollama.ai/install.sh | sh

# Pull LLM model
ollama pull llama3.2

# Install Docker (for code execution)
# https://docs.docker.com/get-docker/
```

### Installation

```bash
# Clone repository
git clone https://github.com/nahisaho/OmniDrive.git
cd OmniDrive

# Create virtual environment
python -m venv .venv
source .venv/bin/activate  # Linux/Mac
# .venv\Scripts\activate   # Windows

# Install in development mode
pip install -e .
```

### Usage

#### CLI Commands

```bash
# Execute a task (uses Ollama by default)
omnidrive run "Calculate the factorial of 5"

# Interactive chat mode
omnidrive chat

# Memory management
omnidrive memory show
omnidrive memory recall --query "Python code"
omnidrive memory clear

# Version info
omnidrive version
```

#### Python API

```python
import asyncio
from omnidrive.agents.code_agent import CodeAgent
from omnidrive.core.event_bus import EventBus
from omnidrive.core.models import AgentConfig
from omnidrive.llm.llm_adapter import LLMAdapter
from omnidrive.runtime.docker_runtime import DockerRuntime

async def main():
    # Initialize components
    event_bus = EventBus()
    llm = LLMAdapter(default_model="ollama/llama3.2")
    runtime = DockerRuntime()
    
    # Create CodeAgent
    agent = CodeAgent(
        config=AgentConfig(
            agent_id="agent_1",
            name="MyAgent",
            llm_model="ollama/llama3.2"
        ),
        event_bus=event_bus,
        llm_adapter=llm,
        runtime=runtime
    )
    
    # Execute task
    result = await agent.execute("Calculate fibonacci(10)")
    print(result)  # Output: 55

asyncio.run(main())
```

## 🏗️ Architecture

### Core Components

```
omnidrive/
├── agents/           # Agent implementations
│   ├── base_agent.py     # Abstract base agent (100% coverage)
│   └── code_agent.py     # Code generation agent (100% coverage)
├── core/             # Core infrastructure
│   ├── event_bus.py      # Pub/Sub event system (100% coverage)
│   └── models.py         # Pydantic data models (89% coverage)
├── llm/              # LLM integration
│   └── llm_adapter.py    # LiteLLM wrapper (100% coverage)
├── memory/           # Memory system
│   └── memory_system.py  # SimpleRAG (100% coverage)
├── runtime/          # Code execution
│   └── docker_runtime.py # Docker sandbox (100% coverage)
└── cli.py            # CLI interface (52% coverage)
```

### Event Flow

```
User Request
    ↓
CodeAgent.execute()
    ├→ LLMAdapter.completion() → Generate Python code
    ├→ DockerRuntime.execute()  → Run in sandbox
    ├→ EventBus.publish()       → Publish events
    └→ MemorySystem.store()     → Store results
    ↓
Return Result
```

## 🧪 Testing

### Run Tests

```bash
# All tests (unit + integration)
pytest tests/ -v

# Unit tests only
pytest tests/unit/ -v

# Integration tests only
pytest tests/integration/ -v

# With coverage
pytest tests/unit/ --cov=omnidrive --cov-report=html
```

### Test Categories

- **Unit Tests** (90): Fast, isolated component tests
- **Integration Tests** (28): Real async flows, memory, EventBus
- **Docker Tests** (27): Require Docker daemon (real containers)

### Test-First Development

Per Article III: Test-First Mandate, all components follow TDD:
1. Write failing test
2. Implement minimum code to pass
3. Refactor while keeping tests green
4. Achieve 95%+ coverage

## 🔧 Configuration

### Ollama Models

```bash
# Default model
omnidrive run "task" --model ollama/llama3.2

# Code-specific models
omnidrive run "task" --model ollama/codellama

# Larger models
omnidrive run "task" --model ollama/llama3.1:70b
```

### Docker Resources

```python
from omnidrive.core.models import RuntimeConfig

config = RuntimeConfig(
    image="python:3.12-slim",
    memory_limit="128m",    # Memory limit
    cpu_limit=0.5,          # 50% of 1 CPU
    pids_limit=50,          # Max processes
    timeout=10,             # Execution timeout (seconds)
)
```

## 📚 Documentation

- **[OLLAMA_SETUP.md](OLLAMA_SETUP.md)**: Ollama configuration guide
- **[AGENTS.md](AGENTS.md)**: MUSUBI SDD initialization
- **steering/rules/constitution.md**: 9 Constitutional Articles
- **steering/**: Project memory and design docs

## 🛡️ Security

### ADR-004: Docker Sandbox Security

- **Network Isolation**: `network_mode="none"` (no internet access)
- **Resource Limits**: Memory, CPU, PID constraints
- **Read-only filesystem**: Code executes in ephemeral containers
- **No privilege escalation**: Non-root user execution
- **Timeout enforcement**: Hard limits on execution time

## 🎯 Roadmap

### Phase 1 (Complete) ✅
- Core agent framework
- Docker runtime
- LLM integration (Ollama)
- Memory system (SimpleRAG)
- CLI interface
- Unit tests (95%+ coverage)
- Integration tests (28 tests)

### Phase 2 (Planned)
- E2E tests (full workflow validation)
- GraphRAG upgrade (LanceDB)
- Multi-agent orchestration
- Task planning & decomposition
- Web interface (Gradio/Streamlit)
- Additional agent types

### Phase 3 (Future)
- Persistent storage (PostgreSQL)
- Distributed execution
- Advanced memory systems
- Tool integration framework
- Production deployment

## 🤝 Contributing

OmniDrive follows **MUSUBI SDD** (Specification Driven Development):

1. **Requirements First**: EARS format (steering/requirements/)
2. **Design First**: C4 + ADR (steering/design/)
3. **Test First**: TDD with 95%+ coverage
4. **Constitutional Compliance**: Follow 9 Articles

### Development Workflow

```bash
# Create feature branch
git checkout -b feature/new-agent

# Run tests
pytest tests/unit/ -v

# Check coverage
pytest tests/unit/ --cov=omnidrive --cov-report=term-missing

# Ensure 95%+ coverage before committing
```

## 📜 License

MIT License - See [LICENSE](LICENSE) file

## 🙏 Acknowledgments

- **OpenHands**: Multi-agent architecture inspiration
- **OpenManus**: MCP server patterns
- **LiteLLM**: Unified LLM interface
- **Ollama**: Local LLM execution
- **Docker**: Sandbox execution environment

## 📧 Contact

- **Author**: nahisaho
- **Repository**: https://github.com/nahisaho/OmniDrive
- **Issues**: https://github.com/nahisaho/OmniDrive/issues

---

**Built with ❤️ using MUSUBI SDD**

*"Ultimate Specification Driven Development for AI Systems"*

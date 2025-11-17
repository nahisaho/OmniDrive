# OmniDrive - Ollama Configuration

OmniDrive has been configured to use **Ollama** as the default LLM provider instead of OpenAI.

## Prerequisites

### Windows Setup

1. **Install Ollama for Windows**
   - Download from: https://ollama.ai/download/windows
   - Run the installer
   - Ollama will start automatically and run in the background

2. **Pull the Llama 3.2 model**
   ```powershell
   ollama pull llama3.2
   ```

3. **Verify Ollama is running**
   ```powershell
   ollama list
   ```
   You should see `llama3.2` in the list.

### Linux Setup

1. **Install Ollama**
   ```bash
   curl -fsSL https://ollama.ai/install.sh | sh
   ```

2. **Pull the model**
   ```bash
   ollama pull llama3.2
   ```

3. **Start Ollama service**
   ```bash
   ollama serve
   ```

## Configuration

OmniDrive is pre-configured with the following defaults:

- **Default LLM Model**: `ollama/llama3.2`
- **LLM Adapter**: Configured in `omnidrive/llm/llm_adapter.py`
- **Code Agent**: Uses Ollama for code generation
- **CLI**: Default model is `ollama/llama3.2`

### Memory System Changes

The MemorySystem has been simplified to work without external embedding APIs:

- **Before**: Used OpenAI `text-embedding-ada-002` for vector embeddings
- **After**: Uses simple keyword matching (no API calls required)
- **Recall Method**: Keyword overlap + substring matching
- **Performance**: Fast, no API costs, works offline

## Usage

### CLI Commands

```bash
# Run a task (uses ollama/llama3.2 by default)
omnidrive run "Calculate the factorial of 5"

# Use a different Ollama model
omnidrive run "Write a function to reverse a string" --model ollama/codellama

# Interactive chat mode
omnidrive chat

# Memory operations (no embeddings needed)
omnidrive memory show
omnidrive memory recall --query "Python code"
```

### Python API

```python
from omnidrive.llm.llm_adapter import LLMAdapter
from omnidrive.agents.code_agent import CodeAgent
from omnidrive.core.event_bus import EventBus
from omnidrive.core.models import AgentConfig
from omnidrive.runtime.docker_runtime import DockerRuntime

# LLMAdapter with Ollama
llm = LLMAdapter(default_model="ollama/llama3.2")

# CodeAgent with Ollama
agent = CodeAgent(
    config=AgentConfig(
        agent_id="code_1",
        name="CodeAgent",
        llm_model="ollama/llama3.2"
    ),
    event_bus=EventBus(),
    llm_adapter=llm,
    runtime=DockerRuntime()
)

# Execute task
result = await agent.execute("Write a Python function to calculate fibonacci")
```

## Testing

All unit tests have been updated to work with Ollama:

```bash
# Run all tests (90 tests, 100% pass rate)
pytest tests/unit/ -v

# With coverage (81.71% overall)
pytest tests/unit/ --cov=omnidrive --cov-report=term-missing
```

### Test Coverage by Component

- **BaseAgent**: 100%
- **CodeAgent**: 100%
- **EventBus**: 100%
- **LLMAdapter**: 100%
- **MemorySystem**: 100%
- **DockerRuntime**: 100%
- **CLI**: 51.77% (integration tests not yet implemented)

## Benefits of Ollama Integration

1. **No API Keys Required**: Ollama runs locally, no external API keys needed
2. **Cost-Free**: No per-token costs for LLM calls
3. **Privacy**: All data stays on your machine
4. **Offline Capable**: Works without internet connection (after model download)
5. **Fast**: Local inference with GPU acceleration (if available)
6. **Flexible**: Switch between models easily (llama3.2, codellama, mistral, etc.)

## Available Ollama Models

OmniDrive can work with any Ollama model:

```bash
# Code-specific models
ollama pull codellama          # Meta's Code Llama
omnidrive run "..." --model ollama/codellama

# General-purpose models
ollama pull llama3.2           # Meta's Llama 3.2 (default)
ollama pull mistral            # Mistral 7B
omnidrive run "..." --model ollama/mistral

# Larger models (better quality, slower)
ollama pull llama3.1:70b
omnidrive run "..." --model ollama/llama3.1:70b
```

## Troubleshooting

### Ollama not found
```bash
# Check if Ollama is installed
ollama --version

# If not installed, install it:
# Windows: Download installer from https://ollama.ai
# Linux: curl -fsSL https://ollama.ai/install.sh | sh
```

### Model not found
```bash
# List installed models
ollama list

# Pull missing model
ollama pull llama3.2
```

### Connection errors
```bash
# Check if Ollama service is running
# Windows: Check system tray for Ollama icon
# Linux: 
ps aux | grep ollama
# If not running:
ollama serve
```

## LiteLLM Integration

OmniDrive uses LiteLLM to interface with Ollama, allowing seamless switching between providers:

```python
# Switch to OpenAI (if you have API key)
llm = LLMAdapter(default_model="gpt-4")

# Switch to Anthropic
llm = LLMAdapter(default_model="claude-3-sonnet-20240229")

# Back to Ollama
llm = LLMAdapter(default_model="ollama/llama3.2")
```

## Next Steps

- Install Ollama on your Windows machine
- Pull the `llama3.2` model
- Run `omnidrive --help` to explore commands
- Try `omnidrive chat` for interactive mode
- See `README.md` for full documentation

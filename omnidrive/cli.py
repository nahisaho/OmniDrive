"""OmniDrive CLI - Command-line interface per Article II.

Typer-based CLI providing:
- Code execution via CodeAgent
- Memory management
- Interactive chat mode
- Version information

Example usage:
    omnidrive run "calculate fibonacci(10)"
    omnidrive chat
    omnidrive memory clear
    omnidrive --version
"""

import asyncio
import sys

import typer
from rich.console import Console
from rich.panel import Panel

from omnidrive.agents.code_agent import CodeAgent
from omnidrive.core.event_bus import EventBus
from omnidrive.core.models import AgentConfig, RuntimeConfig
from omnidrive.llm.llm_adapter import LLMAdapter
from omnidrive.memory.memory_system import MemorySystem
from omnidrive.runtime.docker_runtime import DockerRuntime

app = typer.Typer(
    name="omnidrive",
    help="OmniDrive - Multi-agent AI system with code execution",
    add_completion=False,
)
console = Console()

# Global instances (initialized on demand)
_event_bus: EventBus | None = None
_memory: MemorySystem | None = None
_code_agent: CodeAgent | None = None


def get_event_bus() -> EventBus:
    """Get or create EventBus singleton."""
    global _event_bus
    if _event_bus is None:
        _event_bus = EventBus()
    return _event_bus


def get_memory() -> MemorySystem:
    """Get or create MemorySystem singleton."""
    global _memory
    if _memory is None:
        _memory = MemorySystem()
    return _memory


def get_code_agent() -> CodeAgent:
    """Get or create CodeAgent singleton."""
    global _code_agent
    if _code_agent is None:
        event_bus = get_event_bus()
        llm_adapter = LLMAdapter()
        runtime = DockerRuntime(RuntimeConfig())

        _code_agent = CodeAgent(
            config=AgentConfig(
                agent_id="cli_code_agent",
                name="CLI CodeAgent",
                llm_model="ollama/llama3.2",
            ),
            event_bus=event_bus,
            llm_adapter=llm_adapter,
            runtime=runtime,
        )
    return _code_agent


@app.command()
def run(
    task: str = typer.Argument(
        ..., help="Task description for code generation"
    ),
    model: str = typer.Option(
        "ollama/llama3.2", "--model", "-m", help="LLM model to use"
    ),
    verbose: bool = typer.Option(
        False, "--verbose", "-v", help="Show detailed output"
    ),
) -> None:
    """Execute code generation and execution task.

    Example:
        omnidrive run "calculate the factorial of 5"
        omnidrive run "sort this list: [3,1,4,1,5,9]" --verbose
    """
    console.print(f"[bold blue]Task:[/bold blue] {task}")

    if verbose:
        console.print("[dim]Initializing CodeAgent...[/dim]")

    agent = get_code_agent()
    agent.config.llm_model = model

    # Run async task
    result = asyncio.run(agent.execute(task))

    if verbose:
        console.print(
            Panel(result, title="Execution Result", border_style="green")
        )
    else:
        console.print(result)


@app.command()
def chat() -> None:
    """Start interactive chat mode with memory.

    Example:
        omnidrive chat
    """
    console.print("[bold green]OmniDrive Chat Mode[/bold green]")
    console.print("[dim]Type 'exit' or 'quit' to end session[/dim]\n")

    memory = get_memory()
    agent = get_code_agent()

    while True:
        try:
            user_input = console.input("[bold cyan]You:[/bold cyan] ")

            if user_input.lower() in ["exit", "quit", "q"]:
                console.print("[dim]Goodbye![/dim]")
                break

            if not user_input.strip():
                continue

            # Store user input in memory
            asyncio.run(memory.store(user_input, metadata={"role": "user"}))

            # Execute task
            result = asyncio.run(agent.execute(user_input))

            # Store result in memory
            asyncio.run(memory.store(result, metadata={"role": "assistant"}))

            # Display result
            console.print(f"[bold green]Agent:[/bold green] {result}\n")

        except KeyboardInterrupt:
            console.print("\n[dim]Interrupted. Goodbye![/dim]")
            break
        except Exception as e:
            console.print(f"[bold red]Error:[/bold red] {e}\n")


@app.command()
def memory(
    action: str = typer.Argument(
        ..., help="Action: 'clear', 'show', or 'recall'"
    ),
    query: str = typer.Option(None, "--query", "-q", help="Query for recall"),
    limit: int = typer.Option(5, "--limit", "-n", help="Number of results"),
) -> None:
    """Manage memory system.

    Examples:
        omnidrive memory show
        omnidrive memory recall --query "Python code"
        omnidrive memory clear
    """
    mem = get_memory()

    if action == "clear":
        mem.clear_all()
        console.print("[green]Memory cleared[/green]")

    elif action == "show":
        recent = mem.get_recent(n=limit)
        if not recent:
            console.print("[dim]No recent memories[/dim]")
        else:
            console.print(f"[bold]Recent {len(recent)} memories:[/bold]\n")
            for entry in recent:
                console.print(
                    f"  - {entry['content'][:60]}... "
                    f"[dim]({entry['timestamp']})[/dim]"
                )

    elif action == "recall":
        if not query:
            console.print("[red]Error: --query required for recall[/red]")
            raise typer.Exit(1)

        results = asyncio.run(mem.recall(query, top_k=limit))
        if not results:
            console.print("[dim]No matching memories[/dim]")
        else:
            console.print(f"[bold]Top {len(results)} matches:[/bold]\n")
            for i, entry in enumerate(results, 1):
                console.print(f"  {i}. {entry['content'][:60]}...")

    else:
        console.print(f"[red]Error: Unknown action '{action}'[/red]")
        console.print("Valid actions: clear, show, recall")
        raise typer.Exit(1)


@app.command()
def version() -> None:
    """Show version information."""
    console.print("[bold]OmniDrive[/bold] version [green]0.1.0[/green]")
    console.print("Multi-agent AI system with code execution")


@app.callback()
def main(
    ctx: typer.Context,
    version_flag: bool = typer.Option(
        None, "--version", "-V", help="Show version and exit", is_eager=True
    ),
) -> None:
    """OmniDrive CLI - Multi-agent AI system.

    Use 'omnidrive COMMAND --help' for command-specific help.
    """
    if version_flag:
        version()
        raise typer.Exit()


def cli_main() -> None:
    """Entry point for CLI."""
    try:
        app()
    except KeyboardInterrupt:
        console.print("\n[dim]Interrupted[/dim]")
        sys.exit(130)
    except Exception as e:
        console.print(f"[bold red]Fatal error:[/bold red] {e}")
        sys.exit(1)


if __name__ == "__main__":
    cli_main()

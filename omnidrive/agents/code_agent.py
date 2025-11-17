"""CodeAgent for Python code generation and execution.

CodeAgent integrates LLMAdapter and DockerRuntime to:
1. Generate Python code using LLM (low temperature for deterministic output)
2. Execute code in sandboxed Docker container
3. Return execution results (stdout or stderr)

Security: All code execution runs in isolated Docker container per ADR-004.
"""

from omnidrive.agents.base_agent import BaseAgent
from omnidrive.core.event_bus import EventBus
from omnidrive.core.models import AgentConfig, AgentStatus
from omnidrive.llm.llm_adapter import LLMAdapter
from omnidrive.runtime.docker_runtime import DockerRuntime


class CodeAgent(BaseAgent):
    """Agent for Python code generation and sandbox execution.

    Workflow:
    1. Receive task description
    2. Use LLM to generate Python code (temperature=0.2 for consistency)
    3. Execute code in Docker sandbox
    4. Return stdout (or stderr if execution fails)

    Example:
        ```python
        agent = CodeAgent(
            config=AgentConfig(
                agent_id="code_1",
                name="CodeAgent",
                llm_model="ollama/llama3.2"
            ),
            event_bus=event_bus,
            llm_adapter=llm_adapter,
            runtime=docker_runtime,
        )
        result = await agent.execute("Calculate fibonacci(10)")
        print(result)  # "55"
        ```
    """

    def __init__(
        self,
        config: AgentConfig,
        event_bus: EventBus,
        llm_adapter: LLMAdapter,
        runtime: DockerRuntime,
    ) -> None:
        """Initialize CodeAgent with runtime.

        Args:
            config: Agent configuration.
            event_bus: EventBus for publishing events.
            llm_adapter: LLM adapter for code generation.
            runtime: Docker runtime for code execution.
        """
        super().__init__(
            config=config,
            event_bus=event_bus,
            llm_adapter=llm_adapter,
            tools={},
        )
        self.runtime = runtime

    async def execute(self, task: str) -> str:
        """Execute code generation and execution task.

        Args:
            task: Natural language task description.

        Returns:
            Execution stdout (or stderr if code fails).

        Raises:
            Exception: If LLM or Docker execution fails.
        """
        try:
            # Update state to WORKING
            self.state.status = AgentStatus.WORKING

            # Step 1: Generate code with LLM (low temperature for consistency)
            prompt = self._build_code_generation_prompt(task)
            llm_response = await self.llm.completion(
                prompt=prompt,
                model=self.config.llm_model,
                temperature=0.2,  # Low temp for deterministic code generation
                max_tokens=2000,
            )

            generated_code = llm_response.text

            # Publish action event
            await self._publish_action(
                action="execute_code", params={"code": generated_code}
            )

            # Step 2: Execute code in Docker sandbox
            execution_result = await self.runtime.execute(
                command=generated_code, timeout=self.config.timeout
            )

            # Step 3: Return stdout or stderr
            if execution_result.is_success():
                output = execution_result.stdout
            else:
                # Return stderr for debugging failed code
                output = execution_result.stderr

            # Publish observation event
            await self._publish_observation(observation=output)

            # Update state back to IDLE
            self.state.status = AgentStatus.IDLE

            return output

        except Exception as e:
            # Update state to ERROR
            self.state.status = AgentStatus.ERROR
            raise e

    def _build_code_generation_prompt(self, task: str) -> str:
        """Build prompt for LLM code generation.

        Args:
            task: User task description.

        Returns:
            Formatted prompt for code generation.
        """
        return f"""You are a Python code generator. \
Generate clean, executable Python code for the following task.

Task: {task}

Requirements:
- Generate only executable Python code (no markdown, no explanations)
- Use print() to output results
- Keep code simple and focused on the task
- Do not use external packages unless absolutely necessary

Python code:"""

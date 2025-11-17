"""Docker runtime for sandboxed code execution (ADR-004).

Security configuration per ADR-004:
- No network access (network_mode="none")
- Read-only filesystem with tmpfs for /tmp
- No new privileges via seccomp
- All Linux capabilities dropped
- Resource limits: memory, CPU, process count
"""

import time
from typing import Any

import docker
from docker.errors import APIError

from omnidrive.core.models import ExecutionResult, RuntimeConfig


class DockerRuntime:
    """Docker-based runtime for sandboxed code execution.

    Implements security profile from ADR-004:
    - Container isolation with resource limits
    - No network access
    - Read-only filesystem
    - Capability restrictions

    Example:
        ```python
        async with DockerRuntime(RuntimeConfig()) as runtime:
            result = await runtime.execute('print("Hello World")')
            print(result.stdout)  # "Hello World\\n"
        ```
    """

    def __init__(self, config: RuntimeConfig) -> None:
        """Initialize Docker runtime with security configuration.

        Args:
            config: Runtime configuration with security settings.
        """
        self.config = config
        self.client = docker.from_env()
        self.container: docker.models.containers.Container | None = None

    async def start(self) -> None:
        """Start Docker container with security profile from ADR-004.

        Security settings applied:
        - security_opt: ["no-new-privileges:true"] - Prevent escalation
        - cap_drop: ["ALL"] - Drop all Linux capabilities
        - read_only: True - Read-only root filesystem
        - tmpfs: {"/tmp": "size=100m"} - Writable /tmp for temporary files
        - network_mode: "none" - No network access
        - mem_limit: Memory limit (e.g., "512m")
        - cpu_quota: CPU limit (e.g., 50000 = 50% of 1 CPU)
        - pids_limit: Maximum number of processes
        """
        self.container = self.client.containers.run(
            image=self.config.image,
            command="/bin/sleep infinity",  # Keep container alive
            detach=True,
            mem_limit=self.config.mem_limit,
            cpu_quota=self.config.cpu_quota,
            pids_limit=self.config.pids_limit,
            security_opt=["no-new-privileges:true"],
            cap_drop=["ALL"],
            read_only=True,
            tmpfs={"/tmp": "size=100m"},
            network_mode=self.config.network_mode,
            working_dir=self.config.working_dir,
        )

    async def execute(
        self, command: str, timeout: int | None = None
    ) -> ExecutionResult:
        """Execute command in sandboxed container.

        Args:
            command: Shell command to execute.
            timeout: Execution timeout in seconds (config.timeout if None).

        Returns:
            ExecutionResult with stdout, stderr, exit_code, execution_time.

        Raises:
            RuntimeError: If container not started or execution fails.
        """
        if self.container is None:
            raise RuntimeError("Container not started. Call start() first.")

        if timeout is None:
            timeout = self.config.timeout

        start_time = time.time()

        try:
            # Execute command with separate stdout/stderr
            exec_result = self.container.exec_run(
                cmd=["bash", "-c", command],
                demux=True,
                timeout=timeout,
            )

            execution_time = time.time() - start_time

            # Decode stdout and stderr
            stdout_bytes, stderr_bytes = exec_result.output
            stdout = stdout_bytes.decode("utf-8") if stdout_bytes else ""
            stderr = stderr_bytes.decode("utf-8") if stderr_bytes else ""

            return ExecutionResult(
                stdout=stdout,
                stderr=stderr,
                exit_code=exec_result.exit_code,
                execution_time=execution_time,
            )
        except APIError as e:
            raise RuntimeError(f"Execution failed: {e}") from e

    async def stop(self) -> None:
        """Stop and remove container.

        Safe to call multiple times or without starting container first.
        """
        if self.container is not None:
            try:
                self.container.stop(timeout=5)
                self.container.remove()
            finally:
                self.container = None

    async def __aenter__(self) -> "DockerRuntime":
        """Enter context manager: start container.

        Returns:
            Self for use in `async with` statement.
        """
        await self.start()
        return self

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc_val: BaseException | None,
        exc_tb: Any,
    ) -> None:
        """Exit context manager: stop container.

        Ensures container is always cleaned up, even on exceptions.
        """
        await self.stop()

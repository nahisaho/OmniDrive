"""Integration tests for DockerRuntime (real containers).

Tests real Docker container execution per Article IX:
- Real Docker daemon interaction
- Actual container lifecycle (create, start, exec, stop, remove)
- Real resource limits and security constraints
- Actual code execution in isolated environment

Note: Requires Docker daemon running on host.
"""

import pytest

from omnidrive.core.models import ExecutionResult, RuntimeConfig
from omnidrive.runtime.docker_runtime import DockerRuntime


@pytest.fixture
def runtime() -> DockerRuntime:
    """Create real DockerRuntime instance."""
    config = RuntimeConfig(
        image="python:3.12-slim",
        memory_limit="128m",
        cpu_limit=0.5,
        pids_limit=50,
        timeout=10,
    )
    return DockerRuntime(config=config)


class TestDockerRuntimeRealContainers:
    """Test real Docker container execution."""

    @pytest.mark.asyncio
    async def test_real_container_lifecycle(
        self, runtime: DockerRuntime
    ) -> None:
        """Test complete container lifecycle with real Docker."""
        # Start container
        await runtime.start()
        assert runtime.container is not None
        container_id = runtime.container.id

        # Execute simple command
        result = await runtime.execute("echo 'Hello from Docker'")
        assert result.exit_code == 0
        assert "Hello from Docker" in result.stdout
        assert result.stderr == ""

        # Stop container
        await runtime.stop()
        assert runtime.container is None

        # Verify container was removed
        import docker

        client = docker.from_env()
        try:
            client.containers.get(container_id)
            pytest.fail("Container should have been removed")
        except docker.errors.NotFound:
            pass  # Expected

    @pytest.mark.asyncio
    async def test_real_python_execution(
        self, runtime: DockerRuntime
    ) -> None:
        """Test real Python code execution in container."""
        async with runtime:
            # Execute Python calculation
            code = "print(sum(range(1, 101)))"
            result = await runtime.execute(f"python -c '{code}'")

            assert result.exit_code == 0
            assert "5050" in result.stdout
            assert result.stderr == ""

    @pytest.mark.asyncio
    async def test_real_multiline_python(
        self, runtime: DockerRuntime
    ) -> None:
        """Test real multiline Python code execution."""
        async with runtime:
            # Execute multiline Python
            code = """
def fibonacci(n):
    if n <= 1:
        return n
    return fibonacci(n-1) + fibonacci(n-2)

print(fibonacci(10))
"""
            # Save to file in container first
            save_cmd = f"cat > /tmp/fib.py << 'EOF'\n{code}\nEOF"
            await runtime.execute(save_cmd)

            # Execute the file
            result = await runtime.execute("python /tmp/fib.py")

            assert result.exit_code == 0
            assert "55" in result.stdout

    @pytest.mark.asyncio
    async def test_real_resource_limits(
        self, runtime: DockerRuntime
    ) -> None:
        """Test real resource limits are enforced."""
        async with runtime:
            # Memory limit test (should fail if exceeds 128MB)
            memory_hog = """
import sys
try:
    # Try to allocate 256MB (should fail with 128MB limit)
    data = bytearray(256 * 1024 * 1024)
    print('SHOULD_NOT_REACH')
except MemoryError:
    print('MEMORY_LIMITED')
"""
            save_cmd = f"cat > /tmp/mem.py << 'EOF'\n{memory_hog}\nEOF"
            await runtime.execute(save_cmd)
            result = await runtime.execute("python /tmp/mem.py")

            # Should either be killed or raise MemoryError
            assert "SHOULD_NOT_REACH" not in result.stdout

    @pytest.mark.asyncio
    async def test_real_error_handling(
        self, runtime: DockerRuntime
    ) -> None:
        """Test real error output from container."""
        async with runtime:
            # Execute code with syntax error
            bad_code = "print('unclosed string"
            result = await runtime.execute(f"python -c \"{bad_code}\"")

            assert result.exit_code != 0
            has_syntax_error = "SyntaxError" in result.stderr
            has_error_text = "error" in result.stderr.lower()
            assert has_syntax_error or has_error_text

    @pytest.mark.asyncio
    async def test_real_timeout_handling(self) -> None:
        """Test real timeout enforcement."""
        config = RuntimeConfig(
            image="python:3.12-slim",
            memory_limit="64m",
            timeout=2,  # 2 second timeout
        )
        runtime = DockerRuntime(config=config)

        async with runtime:
            # Execute long-running command
            long_running = "import time; time.sleep(10); print('DONE')"

            # Should timeout before completing
            result = await runtime.execute(f"python -c '{long_running}'")

            # Should have timed out (exit_code may vary)
            assert "DONE" not in result.stdout

    @pytest.mark.asyncio
    async def test_real_network_isolation(
        self, runtime: DockerRuntime
    ) -> None:
        """Test container network isolation (no internet access)."""
        async with runtime:
            # Try to ping external host (should fail - no network)
            cmd = "ping -c 1 8.8.8.8 || echo 'NO_NETWORK'"
            result = await runtime.execute(cmd)

            # Should not have network access
            assert "NO_NETWORK" in result.stdout or result.exit_code != 0

    @pytest.mark.asyncio
    async def test_real_filesystem_isolation(
        self, runtime: DockerRuntime
    ) -> None:
        """Test container filesystem isolation."""
        async with runtime:
            # Create file in container
            await runtime.execute("echo 'test data' > /tmp/test.txt")

            # Read it back
            result = await runtime.execute("cat /tmp/test.txt")
            assert "test data" in result.stdout

            # File should not exist on host
            import os

            assert not os.path.exists("/tmp/test.txt")


class TestDockerRuntimeMultipleContainers:
    """Test multiple concurrent containers."""

    @pytest.mark.asyncio
    async def test_multiple_containers_isolated(self) -> None:
        """Test multiple containers are isolated from each other."""
        config1 = RuntimeConfig(image="python:3.12-slim", memory_limit="64m")
        config2 = RuntimeConfig(image="python:3.12-slim", memory_limit="64m")

        runtime1 = DockerRuntime(config=config1)
        runtime2 = DockerRuntime(config=config2)

        async with runtime1, runtime2:
            # Execute different code in each container
            result1 = await runtime1.execute("echo 'Container 1'")
            result2 = await runtime2.execute("echo 'Container 2'")

            assert "Container 1" in result1.stdout
            assert "Container 2" in result2.stdout

            # Verify different containers
            assert runtime1.container.id != runtime2.container.id


class TestDockerRuntimeEdgeCases:
    """Test edge cases with real containers."""

    @pytest.mark.asyncio
    async def test_empty_command(self, runtime: DockerRuntime) -> None:
        """Test execution with empty command."""
        async with runtime:
            result = await runtime.execute("")

            # Should handle gracefully (exit_code may be 0 or non-zero)
            assert result is not None
            assert isinstance(result, ExecutionResult)

    @pytest.mark.asyncio
    async def test_command_with_special_chars(
        self, runtime: DockerRuntime
    ) -> None:
        """Test command with special characters."""
        async with runtime:
            # Command with quotes and escapes
            result = await runtime.execute("echo 'Hello \"World\"'")

            assert result.exit_code == 0
            assert "Hello" in result.stdout

    @pytest.mark.asyncio
    async def test_large_output(self, runtime: DockerRuntime) -> None:
        """Test handling large stdout output."""
        async with runtime:
            # Generate large output
            large_output = "print('x' * 10000)"
            result = await runtime.execute(f"python -c \"{large_output}\"")

            assert result.exit_code == 0
            assert len(result.stdout) >= 10000
            assert "x" * 100 in result.stdout

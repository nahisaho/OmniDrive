"""Unit tests for DockerRuntime (Test-First per Article III)."""

from unittest.mock import MagicMock, patch

import pytest

from omnidrive.core.models import ExecutionResult, RuntimeConfig
from omnidrive.runtime.docker_runtime import DockerRuntime


@pytest.fixture
def runtime_config() -> RuntimeConfig:
    """Create default runtime config."""
    return RuntimeConfig(
        image="python:3.12-slim",
        mem_limit="512m",
        cpu_quota=50000,
        timeout=30,
    )


@pytest.fixture
def mock_docker_client():
    """Create mock Docker client."""
    with patch("omnidrive.runtime.docker_runtime.docker") as mock_docker:
        mock_client = MagicMock()
        mock_docker.from_env.return_value = mock_client
        yield mock_client


class TestDockerRuntimeInitialization:
    """Test DockerRuntime initialization."""

    def test_runtime_initialized_with_config(
        self, runtime_config: RuntimeConfig, mock_docker_client
    ) -> None:
        """DockerRuntime should initialize with provided config."""
        runtime = DockerRuntime(runtime_config)

        assert runtime.config.image == "python:3.12-slim"
        assert runtime.config.mem_limit == "512m"
        assert runtime.config.cpu_quota == 50000
        assert runtime.container is None

    def test_runtime_creates_docker_client(
        self, runtime_config: RuntimeConfig, mock_docker_client
    ) -> None:
        """DockerRuntime should create Docker client from environment."""
        runtime = DockerRuntime(runtime_config)

        assert runtime.client is mock_docker_client


class TestDockerRuntimeContainerManagement:
    """Test DockerRuntime container lifecycle."""

    @pytest.mark.asyncio
    async def test_start_creates_container(
        self, runtime_config: RuntimeConfig, mock_docker_client
    ) -> None:
        """Start should create Docker container with security settings."""
        mock_container = MagicMock()
        mock_docker_client.containers.run.return_value = mock_container

        runtime = DockerRuntime(runtime_config)
        await runtime.start()

        assert runtime.container is mock_container
        mock_docker_client.containers.run.assert_called_once()

        # Verify security settings
        call_kwargs = mock_docker_client.containers.run.call_args[1]
        assert call_kwargs["image"] == "python:3.12-slim"
        assert call_kwargs["mem_limit"] == "512m"
        assert call_kwargs["cpu_quota"] == 50000
        assert call_kwargs["security_opt"] == ["no-new-privileges:true"]
        assert call_kwargs["cap_drop"] == ["ALL"]
        assert call_kwargs["read_only"] is True
        assert call_kwargs["network_mode"] == "none"
        assert "/tmp" in call_kwargs["tmpfs"]

    @pytest.mark.asyncio
    async def test_stop_removes_container(
        self, runtime_config: RuntimeConfig, mock_docker_client
    ) -> None:
        """Stop should stop and remove container."""
        mock_container = MagicMock()
        mock_docker_client.containers.run.return_value = mock_container

        runtime = DockerRuntime(runtime_config)
        await runtime.start()
        await runtime.stop()

        mock_container.stop.assert_called_once_with(timeout=5)
        mock_container.remove.assert_called_once()
        assert runtime.container is None

    @pytest.mark.asyncio
    async def test_stop_without_container(
        self, runtime_config: RuntimeConfig, mock_docker_client
    ) -> None:
        """Stop should handle case when no container exists."""
        runtime = DockerRuntime(runtime_config)
        await runtime.stop()  # Should not raise error


class TestDockerRuntimeExecution:
    """Test DockerRuntime command execution."""

    @pytest.mark.asyncio
    async def test_execute_runs_command(
        self, runtime_config: RuntimeConfig, mock_docker_client
    ) -> None:
        """Execute should run command in container and return result."""
        mock_container = MagicMock()
        mock_exec_result = MagicMock()
        mock_exec_result.output = (b"Hello World\n", b"")
        mock_exec_result.exit_code = 0
        mock_container.exec_run.return_value = mock_exec_result
        mock_docker_client.containers.run.return_value = mock_container

        runtime = DockerRuntime(runtime_config)
        await runtime.start()

        result = await runtime.execute('print("Hello World")', timeout=30)

        assert isinstance(result, ExecutionResult)
        assert result.stdout == "Hello World\n"
        assert result.stderr == ""
        assert result.exit_code == 0
        assert result.execution_time > 0
        assert result.is_success()

        # Verify exec_run was called correctly
        mock_container.exec_run.assert_called_once()
        call_kwargs = mock_container.exec_run.call_args[1]
        assert call_kwargs["cmd"] == ["bash", "-c", 'print("Hello World")']
        assert call_kwargs["timeout"] == 30

    @pytest.mark.asyncio
    async def test_execute_with_stderr(
        self, runtime_config: RuntimeConfig, mock_docker_client
    ) -> None:
        """Execute should capture stderr when command fails."""
        mock_container = MagicMock()
        mock_exec_result = MagicMock()
        mock_exec_result.output = (b"", b"Error: command failed\n")
        mock_exec_result.exit_code = 1
        mock_container.exec_run.return_value = mock_exec_result
        mock_docker_client.containers.run.return_value = mock_container

        runtime = DockerRuntime(runtime_config)
        await runtime.start()

        result = await runtime.execute("invalid_command", timeout=30)

        assert result.stdout == ""
        assert result.stderr == "Error: command failed\n"
        assert result.exit_code == 1
        assert not result.is_success()

    @pytest.mark.asyncio
    async def test_execute_without_starting_container(
        self, runtime_config: RuntimeConfig, mock_docker_client
    ) -> None:
        """Execute should raise error if container not started."""
        runtime = DockerRuntime(runtime_config)

        with pytest.raises(RuntimeError, match="Container not started"):
            await runtime.execute("echo test")

    @pytest.mark.asyncio
    async def test_execute_with_custom_timeout(
        self, runtime_config: RuntimeConfig, mock_docker_client
    ) -> None:
        """Execute should use custom timeout when provided."""
        mock_container = MagicMock()
        mock_exec_result = MagicMock()
        mock_exec_result.output = (b"", b"")
        mock_exec_result.exit_code = 0
        mock_container.exec_run.return_value = mock_exec_result
        mock_docker_client.containers.run.return_value = mock_container

        runtime = DockerRuntime(runtime_config)
        await runtime.start()

        await runtime.execute("sleep 1", timeout=60)

        call_kwargs = mock_container.exec_run.call_args[1]
        assert call_kwargs["timeout"] == 60


class TestDockerRuntimeContextManager:
    """Test DockerRuntime context manager protocol."""

    @pytest.mark.asyncio
    async def test_context_manager_starts_and_stops(
        self, runtime_config: RuntimeConfig, mock_docker_client
    ) -> None:
        """Context manager should start container on enter and stop on exit."""
        mock_container = MagicMock()
        mock_docker_client.containers.run.return_value = mock_container

        runtime = DockerRuntime(runtime_config)

        async with runtime:
            assert runtime.container is mock_container

        mock_container.stop.assert_called_once()
        mock_container.remove.assert_called_once()
        assert runtime.container is None

    @pytest.mark.asyncio
    async def test_context_manager_executes_command(
        self, runtime_config: RuntimeConfig, mock_docker_client
    ) -> None:
        """Context manager should allow command execution within context."""
        mock_container = MagicMock()
        mock_exec_result = MagicMock()
        mock_exec_result.output = (b"42\n", b"")
        mock_exec_result.exit_code = 0
        mock_container.exec_run.return_value = mock_exec_result
        mock_docker_client.containers.run.return_value = mock_container

        runtime = DockerRuntime(runtime_config)

        async with runtime:
            result = await runtime.execute('python -c "print(42)"')

        assert result.stdout == "42\n"
        assert result.is_success()


class TestDockerRuntimeErrorHandling:
    """Test DockerRuntime error handling."""

    @pytest.mark.asyncio
    async def test_execute_with_docker_api_error(
        self, runtime_config: RuntimeConfig, mock_docker_client
    ) -> None:
        """Execute should handle Docker API errors gracefully."""
        import docker.errors

        mock_container = MagicMock()
        mock_container.exec_run.side_effect = docker.errors.APIError(
            "Container exec failed"
        )
        mock_docker_client.containers.run.return_value = mock_container

        runtime = DockerRuntime(runtime_config)
        await runtime.start()

        with pytest.raises(RuntimeError, match="Execution failed"):
            await runtime.execute("echo test")


class TestDockerRuntimeResourceLimits:
    """Test DockerRuntime resource limits per ADR-004."""

    @pytest.mark.asyncio
    async def test_container_created_with_memory_limit(
        self, mock_docker_client
    ) -> None:
        """Container should enforce memory limit."""
        config = RuntimeConfig(mem_limit="256m")
        runtime = DockerRuntime(config)

        await runtime.start()

        call_kwargs = mock_docker_client.containers.run.call_args[1]
        assert call_kwargs["mem_limit"] == "256m"

    @pytest.mark.asyncio
    async def test_container_created_with_cpu_limit(
        self, mock_docker_client
    ) -> None:
        """Container should enforce CPU limit."""
        config = RuntimeConfig(cpu_quota=25000)  # 25% of 1 CPU
        runtime = DockerRuntime(config)

        await runtime.start()

        call_kwargs = mock_docker_client.containers.run.call_args[1]
        assert call_kwargs["cpu_quota"] == 25000

    @pytest.mark.asyncio
    async def test_container_created_with_pids_limit(
        self, mock_docker_client
    ) -> None:
        """Container should enforce process limit."""
        config = RuntimeConfig(pids_limit=50)
        runtime = DockerRuntime(config)

        await runtime.start()

        call_kwargs = mock_docker_client.containers.run.call_args[1]
        assert call_kwargs["pids_limit"] == 50

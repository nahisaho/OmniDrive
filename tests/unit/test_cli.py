"""Unit tests for CLI (Test-First per Article III).

Tests CLI commands and validation per Article II CLI Mandate.
"""

from unittest.mock import AsyncMock, MagicMock, patch

from typer.testing import CliRunner

from omnidrive.cli import app

runner = CliRunner()


class TestCLIVersion:
    """Test version command."""

    def test_version_command(self) -> None:
        """Version command should display version info."""
        result = runner.invoke(app, ["version"])

        assert result.exit_code == 0
        assert "OmniDrive" in result.stdout
        assert "0.1.0" in result.stdout


class TestCLIMemory:
    """Test memory management commands."""

    @patch("omnidrive.cli.get_memory")
    def test_memory_clear(self, mock_get_memory: MagicMock) -> None:
        """Memory clear should clear all memory."""
        mock_mem = MagicMock()
        mock_get_memory.return_value = mock_mem

        result = runner.invoke(app, ["memory", "clear"])

        assert result.exit_code == 0
        mock_mem.clear_all.assert_called_once()
        assert "cleared" in result.stdout.lower()

    @patch("omnidrive.cli.get_memory")
    def test_memory_show_empty(self, mock_get_memory: MagicMock) -> None:
        """Memory show should handle empty memory."""
        mock_mem = MagicMock()
        mock_mem.get_recent.return_value = []
        mock_get_memory.return_value = mock_mem

        result = runner.invoke(app, ["memory", "show"])

        assert result.exit_code == 0
        mock_mem.get_recent.assert_called_once()

    @patch("omnidrive.cli.get_memory")
    def test_memory_show_with_entries(
        self, mock_get_memory: MagicMock
    ) -> None:
        """Memory show should display recent entries."""
        from datetime import datetime

        mock_mem = MagicMock()
        mock_mem.get_recent.return_value = [
            {
                "content": "Test memory entry",
                "timestamp": datetime.now(),
                "metadata": {},
            }
        ]
        mock_get_memory.return_value = mock_mem

        result = runner.invoke(app, ["memory", "show"])

        assert result.exit_code == 0
        assert "Test memory" in result.stdout

    @patch("omnidrive.cli.get_memory")
    def test_memory_recall_without_query(
        self, mock_get_memory: MagicMock
    ) -> None:
        """Memory recall should require query."""
        mock_mem = MagicMock()
        mock_get_memory.return_value = mock_mem

        result = runner.invoke(app, ["memory", "recall"])

        assert result.exit_code == 1
        assert "query required" in result.stdout.lower()

    @patch("omnidrive.cli.get_memory")
    def test_memory_recall_with_query(
        self, mock_get_memory: MagicMock
    ) -> None:
        """Memory recall should search with query."""
        mock_mem = MagicMock()
        mock_mem.recall = AsyncMock(return_value=[])
        mock_get_memory.return_value = mock_mem

        result = runner.invoke(
            app, ["memory", "recall", "--query", "test query"]
        )

        assert result.exit_code == 0
        # Verify recall was called (asyncio.run wraps it)
        mock_mem.recall.assert_called_once()

    @patch("omnidrive.cli.get_memory")
    def test_memory_unknown_action(self, mock_get_memory: MagicMock) -> None:
        """Memory command should reject unknown actions."""
        mock_mem = MagicMock()
        mock_get_memory.return_value = mock_mem

        result = runner.invoke(app, ["memory", "invalid"])

        assert result.exit_code == 1
        assert "Unknown action" in result.stdout


class TestCLIHelp:
    """Test help output per Article II requirements."""

    def test_main_help(self) -> None:
        """Main help should show all commands."""
        result = runner.invoke(app, ["--help"])

        assert result.exit_code == 0
        assert "run" in result.stdout
        assert "chat" in result.stdout
        assert "memory" in result.stdout
        assert "version" in result.stdout

    def test_run_help(self) -> None:
        """Run command help should show usage."""
        result = runner.invoke(app, ["run", "--help"])

        assert result.exit_code == 0
        assert "TASK" in result.stdout
        assert "--model" in result.stdout
        assert "--verbose" in result.stdout

    def test_memory_help(self) -> None:
        """Memory command help should show actions."""
        result = runner.invoke(app, ["memory", "--help"])

        assert result.exit_code == 0
        assert "ACTION" in result.stdout
        assert "--query" in result.stdout
        assert "--limit" in result.stdout


class TestCLIExitCodes:
    """Test exit codes per Article II requirements."""

    def test_success_exit_code(self) -> None:
        """Successful commands should exit with 0."""
        result = runner.invoke(app, ["version"])
        assert result.exit_code == 0

    def test_error_exit_code(self) -> None:
        """Error commands should exit with non-zero."""
        result = runner.invoke(app, ["memory", "invalid"])
        assert result.exit_code != 0

    def test_missing_required_arg_exit_code(self) -> None:
        """Missing required args should exit with non-zero."""
        result = runner.invoke(app, ["memory", "recall"])
        assert result.exit_code != 0

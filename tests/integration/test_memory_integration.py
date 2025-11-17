"""Integration tests for MemorySystem (keyword-based recall).

Tests real memory operations per Article IX:
- Real async storage and retrieval
- Actual keyword matching algorithm
- Real deque FIFO behavior
- Complete memory lifecycle

Note: No mocking, tests real memory operations.
"""

import asyncio

import pytest

from omnidrive.memory.memory_system import MemorySystem


class TestMemorySystemRealOperations:
    """Test real memory storage and retrieval."""

    @pytest.mark.asyncio
    async def test_real_storage_lifecycle(self) -> None:
        """Test complete storage lifecycle."""
        memory = MemorySystem(short_term_size=5)

        # Store entries
        await memory.store(
            "Python is great for data science",
            metadata={"source": "user", "task_id": "1"},
        )
        await memory.store(
            "Machine learning uses Python",
            metadata={"source": "agent", "task_id": "1"},
        )
        await memory.store(
            "The sky is blue today",
            metadata={"source": "user", "task_id": "2"},
        )

        # Verify storage
        assert len(memory.short_term) == 3
        assert len(memory.long_term) == 3

        # Verify entries have correct structure
        for entry in memory.short_term:
            assert "entry_id" in entry
            assert "content" in entry
            assert "timestamp" in entry
            assert "metadata" in entry

    @pytest.mark.asyncio
    async def test_real_keyword_recall(self) -> None:
        """Test real keyword-based recall."""
        memory = MemorySystem()

        # Store diverse content
        await memory.store("Python programming is fun")
        await memory.store("JavaScript for web development")
        await memory.store("Python for data analysis")
        await memory.store("Java enterprise applications")
        await memory.store("Python machine learning libraries")

        # Recall with "Python" keyword
        results = await memory.recall("Python", top_k=3)

        # Should find Python-related entries
        assert len(results) == 3
        for result in results:
            assert "Python" in result["content"]

    @pytest.mark.asyncio
    async def test_real_multi_keyword_recall(self) -> None:
        """Test recall with multiple keywords."""
        memory = MemorySystem()

        # Store technical content
        await memory.store("Python data science with pandas")
        await memory.store("Java backend development")
        await memory.store("Python machine learning with scikit")
        await memory.store("Data visualization with matplotlib")
        await memory.store("Python web scraping tutorial")

        # Search for "Python data"
        results = await memory.recall("Python data", top_k=2)

        # Should prioritize entries with both keywords
        assert len(results) == 2
        # First result should have both keywords
        first = results[0]["content"]
        assert "Python" in first and "data" in first

    @pytest.mark.asyncio
    async def test_real_substring_matching(self) -> None:
        """Test substring matching in recall."""
        memory = MemorySystem()

        await memory.store("Complete guide to machine learning")
        await memory.store("Introduction to deep learning")
        await memory.store("Learning Python basics")

        # Search for exact substring
        results = await memory.recall(
            "machine learning", top_k=1
        )

        # Should find exact match first
        assert len(results) == 1
        assert "machine learning" in results[0]["content"]

    @pytest.mark.asyncio
    async def test_real_fifo_behavior(self) -> None:
        """Test real FIFO behavior of short-term memory."""
        memory = MemorySystem(short_term_size=3)

        # Store 5 entries (exceeds short-term capacity)
        for i in range(5):
            await memory.store(f"Entry {i}")
            await asyncio.sleep(0.001)  # Small delay

        # Short-term should only have last 3
        assert len(memory.short_term) == 3
        recent_contents = [e["content"] for e in memory.short_term]
        assert "Entry 2" in recent_contents
        assert "Entry 3" in recent_contents
        assert "Entry 4" in recent_contents
        assert "Entry 0" not in recent_contents
        assert "Entry 1" not in recent_contents

        # Long-term should have all 5
        assert len(memory.long_term) == 5

    @pytest.mark.asyncio
    async def test_real_get_recent(self) -> None:
        """Test real get_recent functionality."""
        memory = MemorySystem(short_term_size=10)

        # Store entries with delays
        for i in range(5):
            await memory.store(f"Entry {i}")
            await asyncio.sleep(0.001)

        # Get recent entries
        recent = memory.get_recent(limit=3)

        # Should return most recent 3 in reverse order
        assert len(recent) == 3
        assert recent[0]["content"] == "Entry 4"
        assert recent[1]["content"] == "Entry 3"
        assert recent[2]["content"] == "Entry 2"

    @pytest.mark.asyncio
    async def test_real_clear_all(self) -> None:
        """Test real clear_all operation."""
        memory = MemorySystem()

        # Populate memory
        for i in range(10):
            await memory.store(f"Entry {i}")

        assert len(memory.short_term) > 0
        assert len(memory.long_term) > 0

        # Clear all
        memory.clear_all()

        assert len(memory.short_term) == 0
        assert len(memory.long_term) == 0

        # Should be able to store new entries
        await memory.store("New entry after clear")
        assert len(memory.short_term) == 1


class TestMemorySystemConcurrency:
    """Test concurrent memory operations."""

    @pytest.mark.asyncio
    async def test_concurrent_storage(self) -> None:
        """Test concurrent storage operations."""
        memory = MemorySystem()

        # Store entries concurrently
        tasks = [
            memory.store(f"Entry {i}", metadata={"id": i})
            for i in range(20)
        ]
        await asyncio.gather(*tasks)

        # All should be stored
        assert len(memory.long_term) == 20
        assert len(memory.short_term) == 10  # Default size

    @pytest.mark.asyncio
    async def test_concurrent_recall(self) -> None:
        """Test concurrent recall operations."""
        memory = MemorySystem()

        # Populate memory
        for i in range(10):
            await memory.store(f"Python task number {i}")

        # Multiple concurrent recalls
        tasks = [
            memory.recall("Python", top_k=5) for _ in range(10)
        ]
        results = await asyncio.gather(*tasks)

        # All should succeed
        assert len(results) == 10
        for result in results:
            assert len(result) == 5


class TestMemorySystemMetadata:
    """Test metadata handling."""

    @pytest.mark.asyncio
    async def test_metadata_preservation(self) -> None:
        """Test metadata is preserved in storage."""
        memory = MemorySystem()

        metadata = {
            "task_id": "task_123",
            "agent_id": "agent_456",
            "priority": "high",
            "tags": ["python", "ml"],
        }

        await memory.store("Test content", metadata=metadata)

        # Retrieve and verify metadata
        recent = memory.get_recent(limit=1)
        assert len(recent) == 1
        assert recent[0]["metadata"] == metadata

    @pytest.mark.asyncio
    async def test_metadata_in_recall(self) -> None:
        """Test metadata is included in recall results."""
        memory = MemorySystem()

        await memory.store(
            "Python programming",
            metadata={"language": "Python", "level": "beginner"},
        )

        results = await memory.recall("Python", top_k=1)

        assert len(results) == 1
        assert results[0]["metadata"]["language"] == "Python"
        assert results[0]["metadata"]["level"] == "beginner"


class TestMemorySystemEdgeCases:
    """Test edge cases in memory operations."""

    @pytest.mark.asyncio
    async def test_empty_recall(self) -> None:
        """Test recall on empty memory."""
        memory = MemorySystem()

        results = await memory.recall("anything", top_k=10)
        assert results == []

    @pytest.mark.asyncio
    async def test_no_match_recall(self) -> None:
        """Test recall with no matching entries."""
        memory = MemorySystem()

        await memory.store("Python programming")
        await memory.store("JavaScript development")

        results = await memory.recall("Rust xyz123", top_k=10)
        assert len(results) == 0

    @pytest.mark.asyncio
    async def test_large_top_k(self) -> None:
        """Test recall with top_k larger than storage."""
        memory = MemorySystem()

        # Store 5 entries
        for i in range(5):
            await memory.store(f"Python entry {i}")

        # Request 20 (more than available)
        results = await memory.recall("Python", top_k=20)

        # Should return all 5
        assert len(results) == 5

    @pytest.mark.asyncio
    async def test_empty_content_storage(self) -> None:
        """Test storing empty content."""
        memory = MemorySystem()

        await memory.store("")

        assert len(memory.short_term) == 1
        assert len(memory.long_term) == 1
        assert memory.short_term[0]["content"] == ""

    @pytest.mark.asyncio
    async def test_very_long_content(self) -> None:
        """Test storing very long content."""
        memory = MemorySystem()

        long_content = "Python " * 1000  # 7000 chars
        await memory.store(long_content)

        results = await memory.recall("Python", top_k=1)
        assert len(results) == 1
        assert len(results[0]["content"]) > 5000


class TestMemorySystemScoring:
    """Test scoring algorithm for recall."""

    @pytest.mark.asyncio
    async def test_exact_match_priority(self) -> None:
        """Test exact substring match ranks higher."""
        memory = MemorySystem()

        await memory.store("machine learning basics")
        await memory.store("machine basics learning")
        await memory.store("learning machine algorithms")

        # Exact substring "machine learning" should rank first
        results = await memory.recall("machine learning", top_k=3)

        # First result should have exact substring
        assert "machine learning" in results[0]["content"]

    @pytest.mark.asyncio
    async def test_keyword_overlap_scoring(self) -> None:
        """Test keyword overlap affects ranking."""
        memory = MemorySystem()

        # Entry with 3 keyword matches
        await memory.store("Python data science machine learning")
        # Entry with 2 keyword matches
        await memory.store("Python machine learning")
        # Entry with 1 keyword match
        await memory.store("Python programming")
        # Entry with 0 keyword matches
        await memory.store("JavaScript development")

        # Search with 3 keywords
        results = await memory.recall(
            "Python data science", top_k=3
        )

        # Should rank by keyword overlap
        assert len(results) == 3
        # First should have most matches
        first = results[0]["content"]
        assert "Python" in first and "data" in first


class TestMemorySystemTimestamps:
    """Test timestamp handling."""

    @pytest.mark.asyncio
    async def test_timestamp_ordering(self) -> None:
        """Test entries maintain chronological order."""
        memory = MemorySystem()

        # Store with delays
        for i in range(5):
            await memory.store(f"Entry {i}")
            await asyncio.sleep(0.01)

        # Get recent (most recent first)
        recent = memory.get_recent(limit=5)

        # Verify reverse chronological order
        for i in range(len(recent) - 1):
            assert (
                recent[i]["timestamp"] >= recent[i + 1]["timestamp"]
            )

    @pytest.mark.asyncio
    async def test_recall_includes_timestamps(self) -> None:
        """Test recall results include timestamps."""
        memory = MemorySystem()

        await memory.store("Test entry")

        results = await memory.recall("Test", top_k=1)

        assert len(results) == 1
        assert "timestamp" in results[0]
        assert results[0]["timestamp"] is not None

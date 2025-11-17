"""Unit tests for MemorySystem (Test-First per Article III).

SimpleRAG implementation per Article VII Simplicity Gate:
- Short-term memory: deque for recent interactions
- Long-term memory: In-memory store with keyword matching
- No embeddings API required (Ollama local model)
"""

import pytest

from omnidrive.memory.memory_system import MemorySystem


class TestMemorySystemInit:
    """Test MemorySystem initialization."""

    def test_init_default(self) -> None:
        """Test MemorySystem initialization with defaults."""
        memory = MemorySystem()
        assert len(memory.short_term) == 0
        assert len(memory.long_term) == 0

    def test_init_custom_size(self) -> None:
        """Test MemorySystem initialization with custom short_term_size."""
        memory = MemorySystem(short_term_size=5)
        assert memory.short_term.maxlen == 5


class TestMemorySystemStore:
    """Test memory storage functionality."""

    @pytest.mark.asyncio
    async def test_store_basic(self) -> None:
        """Test storing content in both short-term and long-term."""
        memory = MemorySystem()
        await memory.store("Test content", metadata={"source": "test"})

        assert len(memory.short_term) == 1
        assert len(memory.long_term) == 1

        # Verify entry structure
        entry = memory.short_term[0]
        assert entry["content"] == "Test content"
        assert entry["metadata"]["source"] == "test"
        assert "entry_id" in entry
        assert "timestamp" in entry

    @pytest.mark.asyncio
    async def test_store_multiple(self) -> None:
        """Test storing multiple entries."""
        memory = MemorySystem()
        await memory.store("First entry")
        await memory.store("Second entry")
        await memory.store("Third entry")

        assert len(memory.short_term) == 3
        assert len(memory.long_term) == 3

    @pytest.mark.asyncio
    async def test_short_term_fifo(self) -> None:
        """Test short-term memory FIFO behavior."""
        memory = MemorySystem(short_term_size=2)

        await memory.store("Entry 1")
        await memory.store("Entry 2")
        await memory.store("Entry 3")

        # Short-term should only have last 2 entries
        assert len(memory.short_term) == 2
        assert memory.short_term[0]["content"] == "Entry 2"
        assert memory.short_term[1]["content"] == "Entry 3"

        # Long-term should have all entries
        assert len(memory.long_term) == 3


class TestMemorySystemRecall:
    """Test memory recall functionality."""

    @pytest.mark.asyncio
    async def test_recall_empty(self) -> None:
        """Test recall returns empty list when no memories exist."""
        memory = MemorySystem()
        results = await memory.recall("test query")
        assert results == []

    @pytest.mark.asyncio
    async def test_recall_keyword_match(self) -> None:
        """Test recall finds entries with matching keywords."""
        memory = MemorySystem()
        await memory.store("Python is a programming language")
        await memory.store("Java is also a programming language")
        await memory.store("The weather is nice today")

        results = await memory.recall("Python programming")
        assert len(results) >= 1
        # Should find Python entry first
        assert "Python" in results[0]["content"]

    @pytest.mark.asyncio
    async def test_recall_similarity_ranking(self) -> None:
        """Test recall ranks by keyword similarity."""
        memory = MemorySystem()

        # Store entries with different keyword overlap
        await memory.store("Python is great for data science")
        await memory.store("Java is used for enterprise apps")
        await memory.store("Python has excellent data libraries")

        # Query should rank Python-related entries higher
        results = await memory.recall("Python data", top_k=2)
        assert len(results) == 2
        # Both results should contain "Python" or "data"
        for result in results:
            content = result["content"]
            assert "Python" in content or "data" in content

    @pytest.mark.asyncio
    async def test_recall_top_k(self) -> None:
        """Test recall respects top_k limit."""
        memory = MemorySystem()

        # Store 5 entries
        for i in range(5):
            await memory.store(f"Entry {i} about Python")

        results = await memory.recall("Python", top_k=3)
        assert len(results) == 3

    @pytest.mark.asyncio
    async def test_recall_no_match(self) -> None:
        """Test recall returns empty when no keywords match."""
        memory = MemorySystem()
        await memory.store("Python programming")
        await memory.store("Java development")

        results = await memory.recall("completely unrelated query xyz123")
        assert len(results) == 0


class TestMemorySystemGetRecent:
    """Test getting recent memories."""

    @pytest.mark.asyncio
    async def test_get_recent_empty(self) -> None:
        """Test get_recent returns empty list when no memories exist."""
        memory = MemorySystem()
        recent = memory.get_recent(limit=5)
        assert recent == []

    @pytest.mark.asyncio
    async def test_get_recent_limit(self) -> None:
        """Test get_recent respects limit parameter."""
        memory = MemorySystem()

        # Store 5 entries
        for i in range(5):
            await memory.store(f"Entry {i}")

        recent = memory.get_recent(limit=3)
        assert len(recent) == 3

        # Should return most recent (last 3 added, reversed)
        assert recent[0]["content"] == "Entry 4"
        assert recent[1]["content"] == "Entry 3"
        assert recent[2]["content"] == "Entry 2"

    @pytest.mark.asyncio
    async def test_get_recent_all(self) -> None:
        """Test get_recent returns all when limit > stored."""
        memory = MemorySystem()

        await memory.store("Entry 1")
        await memory.store("Entry 2")

        recent = memory.get_recent(limit=10)
        assert len(recent) == 2


class TestMemorySystemClear:
    """Test memory clearing functionality."""

    @pytest.mark.asyncio
    async def test_clear_all(self) -> None:
        """Test clear_all removes all memories."""
        memory = MemorySystem()

        # Store some entries
        await memory.store("Entry 1")
        await memory.store("Entry 2")
        await memory.store("Entry 3")

        # Clear all
        memory.clear_all()

        assert len(memory.short_term) == 0
        assert len(memory.long_term) == 0

    @pytest.mark.asyncio
    async def test_clear_all_empty(self) -> None:
        """Test clear_all on empty memory (should not raise error)."""
        memory = MemorySystem()
        memory.clear_all()  # Should complete without error
        assert len(memory.short_term) == 0
        assert len(memory.long_term) == 0

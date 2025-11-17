"""Simple RAG memory system for OmniDrive.

SimpleRAG implementation per Article VII Simplicity Gate:
- Short-term: deque for recent interactions (FIFO)
- Long-term: In-memory store with keyword matching
- No external embeddings API required (Ollama local model)

Note: LanceDB integration deferred to Phase 2 (GraphRAG upgrade).
Current implementation keeps text in memory for MVP simplicity.
"""

from collections import deque
from datetime import datetime
from typing import Any
from uuid import uuid4


class MemorySystem:
    """Simple RAG memory system with short-term and long-term storage.

    Short-term memory: Recent interactions (FIFO deque)
    Long-term memory: Vector embeddings for semantic search

    Example:
        ```python
        memory = MemorySystem(
            embedding_model="text-embedding-ada-002",
            short_term_size=10
        )
        await memory.store("User asked about Python")
        results = await memory.recall("Python programming", top_k=5)
        ```
    """

    def __init__(
        self,
        short_term_size: int = 10,
    ) -> None:
        """Initialize MemorySystem.

        Args:
            short_term_size: Maximum short-term memory entries (FIFO).
        """
        self.short_term: deque[dict[str, Any]] = deque(
            maxlen=short_term_size
        )
        self.long_term: list[dict[str, Any]] = []

    async def store(
        self, content: str, metadata: dict[str, Any] | None = None
    ) -> None:
        """Store content in both short-term and long-term memory.

        Args:
            content: Text content to store.
            metadata: Optional metadata (task_id, agent_id, etc.).
        """
        entry_id = str(uuid4())
        timestamp = datetime.now()

        # Create entry
        entry = {
            "entry_id": entry_id,
            "content": content,
            "timestamp": timestamp,
            "metadata": metadata or {},
        }

        # Add to short-term (FIFO)
        self.short_term.append(entry)

        # Add to long-term
        self.long_term.append(entry)

    async def recall(
        self, query: str, top_k: int = 5
    ) -> list[dict[str, Any]]:
        """Recall entries matching query keywords.

        Args:
            query: Query text for keyword search.
            top_k: Maximum number of results to return.

        Returns:
            List of matching entries.
        """
        if not self.long_term:
            return []

        # Simple keyword matching (case-insensitive)
        query_lower = query.lower()
        query_words = set(query_lower.split())

        # Score entries by keyword overlap
        scored_entries = []
        for entry in self.long_term:
            content_lower = entry["content"].lower()
            content_words = set(content_lower.split())

            # Calculate overlap score
            overlap = len(query_words & content_words)
            if overlap > 0 or query_lower in content_lower:
                score = overlap + (10 if query_lower in content_lower else 0)
                scored_entries.append((score, entry))

        # Sort by score (highest first) and take top_k
        scored_entries.sort(key=lambda x: x[0], reverse=True)
        return [entry for _, entry in scored_entries[:top_k]]

    def get_recent(self, limit: int = 5) -> list[dict[str, Any]]:
        """Get most recent short-term memory entries.

        Args:
            limit: Number of recent entries to retrieve.

        Returns:
            List of recent entries (most recent first).
        """
        # Convert deque to list and reverse (most recent first)
        recent = list(self.short_term)
        recent.reverse()
        return recent[:limit]

    def clear_short_term(self) -> None:
        """Clear all short-term memory."""
        self.short_term.clear()

    def clear_long_term(self) -> None:
        """Clear all long-term memory."""
        self.long_term.clear()

    def clear_all(self) -> None:
        """Clear both short-term and long-term memory."""
        self.clear_short_term()
        self.clear_long_term()



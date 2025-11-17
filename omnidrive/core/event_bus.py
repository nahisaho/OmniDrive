"""EventBus implementation for Pub/Sub architecture (ADR-002)."""

import asyncio
from collections import defaultdict
from collections.abc import Awaitable, Callable

from omnidrive.core.models import Event, EventType

type EventHandler = Callable[[Event], Awaitable[None]]


class EventBus:
    """Event bus for publish-subscribe pattern.

    Implements async Pub/Sub with:
    - Parallel handler execution via asyncio.gather
    - Thread-safe event log with asyncio.Lock
    - Exception isolation (one handler failure doesn't block others)
    - Type-specific subscriptions

    References:
    - ADR-002: EventBus Pub/Sub architecture
    - design-api-interfaces.md: EventBus specification
    """

    def __init__(self) -> None:
        """Initialize EventBus with empty subscribers and event log."""
        self._subscribers: dict[EventType, list[EventHandler]] = defaultdict(
            list
        )
        self._event_log: list[Event] = []
        self._lock = asyncio.Lock()

    async def publish(self, event: Event) -> None:
        """Publish event to all subscribed handlers.

        Args:
            event: Event to publish

        Note:
            - Records event in log (thread-safe with lock)
            - Executes handlers in parallel via asyncio.gather
            - Exceptions in handlers are caught and don't block others
        """
        async with self._lock:
            self._event_log.append(event)

        handlers = self._subscribers[event.event_type]

        # Execute all handlers in parallel, catch exceptions
        await asyncio.gather(
            *[handler(event) for handler in handlers], return_exceptions=True
        )

    def subscribe(self, event_type: EventType, handler: EventHandler) -> None:
        """Subscribe handler to event type.

        Args:
            event_type: Type of event to subscribe to
            handler: Async handler function to call on event
        """
        self._subscribers[event_type].append(handler)

    def unsubscribe(
        self, event_type: EventType, handler: EventHandler
    ) -> None:
        """Unsubscribe handler from event type.

        Args:
            event_type: Type of event to unsubscribe from
            handler: Handler function to remove

        Raises:
            ValueError: If handler not found in subscribers
        """
        self._subscribers[event_type].remove(handler)

    def get_event_log(
        self, event_type: EventType | None = None
    ) -> list[Event]:
        """Get event log, optionally filtered by type.

        Args:
            event_type: Optional event type filter

        Returns:
            List of events (filtered if event_type provided)
        """
        if event_type:
            return [e for e in self._event_log if e.event_type == event_type]
        return self._event_log.copy()

"""Unit tests for EventBus (Test-First per Article III)."""

import asyncio

import pytest

from omnidrive.core.event_bus import EventBus
from omnidrive.core.models import Event, EventType


@pytest.fixture
def event_bus() -> EventBus:
    """Create a fresh EventBus instance."""
    return EventBus()


@pytest.fixture
def sample_event() -> Event:
    """Create a sample event for testing."""
    return Event(
        event_type=EventType.ACTION,
        payload={"action": "test_action", "data": "test_data"},
        source="test-agent",
    )


class TestEventBusBasics:
    """Test basic EventBus functionality."""

    @pytest.mark.asyncio
    async def test_publish_without_subscribers(
        self, event_bus: EventBus, sample_event: Event
    ) -> None:
        """Publish event with no subscribers should not raise error."""
        await event_bus.publish(sample_event)
        assert len(event_bus.get_event_log()) == 1

    @pytest.mark.asyncio
    async def test_publish_records_in_event_log(
        self, event_bus: EventBus, sample_event: Event
    ) -> None:
        """Published events should be recorded in event log."""
        await event_bus.publish(sample_event)
        
        event_log = event_bus.get_event_log()
        assert len(event_log) == 1
        assert event_log[0].event_id == sample_event.event_id
        assert event_log[0].event_type == EventType.ACTION

    @pytest.mark.asyncio
    async def test_get_event_log_filtered_by_type(
        self, event_bus: EventBus
    ) -> None:
        """get_event_log should filter by event type."""
        action_event = Event(
            event_type=EventType.ACTION,
            payload={"action": "test"},
            source="test",
        )
        system_event = Event(
            event_type=EventType.SYSTEM,
            payload={"message": "test"},
            source="system",
        )
        
        await event_bus.publish(action_event)
        await event_bus.publish(system_event)
        
        action_log = event_bus.get_event_log(EventType.ACTION)
        assert len(action_log) == 1
        assert action_log[0].event_type == EventType.ACTION
        
        system_log = event_bus.get_event_log(EventType.SYSTEM)
        assert len(system_log) == 1
        assert system_log[0].event_type == EventType.SYSTEM


class TestEventBusSubscription:
    """Test EventBus subscription mechanism."""

    @pytest.mark.asyncio
    async def test_subscribe_and_receive_event(
        self, event_bus: EventBus, sample_event: Event
    ) -> None:
        """Subscriber should receive published events."""
        received_events: list[Event] = []
        
        async def handler(event: Event) -> None:
            received_events.append(event)
        
        event_bus.subscribe(EventType.ACTION, handler)
        await event_bus.publish(sample_event)
        
        # Wait for async handler execution
        await asyncio.sleep(0.1)
        
        assert len(received_events) == 1
        assert received_events[0].event_id == sample_event.event_id

    @pytest.mark.asyncio
    async def test_multiple_subscribers(self, event_bus: EventBus) -> None:
        """Multiple subscribers should all receive events."""
        handler1_events: list[Event] = []
        handler2_events: list[Event] = []
        
        async def handler1(event: Event) -> None:
            handler1_events.append(event)
        
        async def handler2(event: Event) -> None:
            handler2_events.append(event)
        
        event_bus.subscribe(EventType.ACTION, handler1)
        event_bus.subscribe(EventType.ACTION, handler2)
        
        test_event = Event(
            event_type=EventType.ACTION,
            payload={"action": "test"},
            source="test",
        )
        
        await event_bus.publish(test_event)
        await asyncio.sleep(0.1)
        
        assert len(handler1_events) == 1
        assert len(handler2_events) == 1

    @pytest.mark.asyncio
    async def test_unsubscribe(self, event_bus: EventBus) -> None:
        """Unsubscribed handlers should not receive events."""
        received_events: list[Event] = []
        
        async def handler(event: Event) -> None:
            received_events.append(event)
        
        event_bus.subscribe(EventType.ACTION, handler)
        event_bus.unsubscribe(EventType.ACTION, handler)
        
        test_event = Event(
            event_type=EventType.ACTION,
            payload={"action": "test"},
            source="test",
        )
        
        await event_bus.publish(test_event)
        await asyncio.sleep(0.1)
        
        assert len(received_events) == 0

    @pytest.mark.asyncio
    async def test_type_specific_subscription(self, event_bus: EventBus) -> None:
        """Subscribers should only receive events of subscribed type."""
        action_events: list[Event] = []
        system_events: list[Event] = []
        
        async def action_handler(event: Event) -> None:
            action_events.append(event)
        
        async def system_handler(event: Event) -> None:
            system_events.append(event)
        
        event_bus.subscribe(EventType.ACTION, action_handler)
        event_bus.subscribe(EventType.SYSTEM, system_handler)
        
        action_event = Event(
            event_type=EventType.ACTION,
            payload={"action": "test"},
            source="test",
        )
        system_event = Event(
            event_type=EventType.SYSTEM,
            payload={"message": "test"},
            source="system",
        )
        
        await event_bus.publish(action_event)
        await event_bus.publish(system_event)
        await asyncio.sleep(0.1)
        
        assert len(action_events) == 1
        assert len(system_events) == 1
        assert action_events[0].event_type == EventType.ACTION
        assert system_events[0].event_type == EventType.SYSTEM


class TestEventBusParallelExecution:
    """Test parallel handler execution per design spec."""

    @pytest.mark.asyncio
    async def test_handlers_execute_in_parallel(self, event_bus: EventBus) -> None:
        """Multiple handlers should execute in parallel using asyncio.gather."""
        execution_order: list[int] = []
        
        async def slow_handler(event: Event) -> None:
            execution_order.append(1)
            await asyncio.sleep(0.1)
            execution_order.append(2)
        
        async def fast_handler(event: Event) -> None:
            execution_order.append(3)
        
        event_bus.subscribe(EventType.ACTION, slow_handler)
        event_bus.subscribe(EventType.ACTION, fast_handler)
        
        test_event = Event(
            event_type=EventType.ACTION,
            payload={"action": "test"},
            source="test",
        )
        
        await event_bus.publish(test_event)
        await asyncio.sleep(0.2)
        
        # Fast handler should execute before slow handler completes
        assert 3 in execution_order
        assert execution_order.index(3) < execution_order.index(2)

    @pytest.mark.asyncio
    async def test_handler_exception_does_not_block_others(
        self, event_bus: EventBus
    ) -> None:
        """Exception in one handler should not prevent others from executing."""
        successful_handler_called = False
        
        async def failing_handler(event: Event) -> None:
            raise ValueError("Handler error")
        
        async def successful_handler(event: Event) -> None:
            nonlocal successful_handler_called
            successful_handler_called = True
        
        event_bus.subscribe(EventType.ACTION, failing_handler)
        event_bus.subscribe(EventType.ACTION, successful_handler)
        
        test_event = Event(
            event_type=EventType.ACTION,
            payload={"action": "test"},
            source="test",
        )
        
        await event_bus.publish(test_event)
        await asyncio.sleep(0.1)
        
        # Successful handler should still execute despite failing handler
        assert successful_handler_called


class TestEventBusThreadSafety:
    """Test EventBus thread-safety with asyncio.Lock."""

    @pytest.mark.asyncio
    async def test_concurrent_publish(self, event_bus: EventBus) -> None:
        """Multiple concurrent publish calls should be thread-safe."""
        events = [
            Event(
                event_type=EventType.ACTION,
                payload={"action": f"test_{i}"},
                source=f"test-{i}",
            )
            for i in range(10)
        ]
        
        await asyncio.gather(*[event_bus.publish(e) for e in events])
        
        event_log = event_bus.get_event_log()
        assert len(event_log) == 10
        
        # All events should be recorded
        event_ids = {e.event_id for e in event_log}
        expected_ids = {e.event_id for e in events}
        assert event_ids == expected_ids

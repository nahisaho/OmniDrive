"""Integration tests for EventBus (real async flows).

Tests real async event handling per Article IX:
- Real asyncio event loops
- Actual concurrent subscriber execution
- Real async handler timing and ordering
- Thread-safe concurrent publishing

Note: Tests use real asyncio.gather, not mocked.
"""

import asyncio
from datetime import datetime

import pytest

from omnidrive.core.event_bus import EventBus
from omnidrive.core.models import Event, EventType


class TestEventBusAsyncIntegration:
    """Test real async event handling."""

    @pytest.mark.asyncio
    async def test_real_parallel_execution(self) -> None:
        """Test handlers really execute in parallel."""
        event_bus = EventBus()
        execution_times = []

        async def slow_handler1(event: Event) -> None:
            start = datetime.now()
            await asyncio.sleep(0.1)  # Real sleep, not mocked
            end = datetime.now()
            execution_times.append(
                ("handler1", start, end, (end - start).total_seconds())
            )

        async def slow_handler2(event: Event) -> None:
            start = datetime.now()
            await asyncio.sleep(0.1)  # Real sleep, not mocked
            end = datetime.now()
            execution_times.append(
                ("handler2", start, end, (end - start).total_seconds())
            )

        async def slow_handler3(event: Event) -> None:
            start = datetime.now()
            await asyncio.sleep(0.1)  # Real sleep, not mocked
            end = datetime.now()
            execution_times.append(
                ("handler3", start, end, (end - start).total_seconds())
            )

        # Subscribe all handlers
        event_bus.subscribe(EventType.ACTION, slow_handler1)
        event_bus.subscribe(EventType.ACTION, slow_handler2)
        event_bus.subscribe(EventType.ACTION, slow_handler3)

        # Publish event and measure total time
        start_time = datetime.now()
        event = Event(
            event_type=EventType.ACTION,
            source="test",
            payload={"action": "test"},
        )
        await event_bus.publish(event)
        end_time = datetime.now()
        total_time = (end_time - start_time).total_seconds()

        # Verify all handlers executed
        assert len(execution_times) == 3

        # Verify parallel execution (total < sum of individual times)
        # If sequential: 0.3s+, if parallel: ~0.1s
        assert total_time < 0.2  # Should be ~0.1s (parallel)

        # Verify handlers overlapped in time
        starts = [t[1] for t in execution_times]

        # All should start within 0.01s of each other (parallel)
        start_spread = max(starts) - min(starts)
        assert start_spread.total_seconds() < 0.05

    @pytest.mark.asyncio
    async def test_real_concurrent_publishing(self) -> None:
        """Test concurrent event publishing."""
        event_bus = EventBus()
        received_events = []

        async def collector(event: Event) -> None:
            received_events.append(event.payload["id"])
            await asyncio.sleep(0.01)  # Small delay

        event_bus.subscribe(EventType.ACTION, collector)

        # Publish multiple events concurrently
        tasks = []
        for i in range(10):
            event = Event(
                event_type=EventType.ACTION,
                source=f"agent_{i}",
                payload={"id": i},
            )
            tasks.append(event_bus.publish(event))

        await asyncio.gather(*tasks)

        # All events should be received
        assert len(received_events) == 10
        assert set(received_events) == set(range(10))

    @pytest.mark.asyncio
    async def test_real_exception_isolation(self) -> None:
        """Test exceptions in handlers don't block others."""
        event_bus = EventBus()
        results = []

        async def failing_handler(event: Event) -> None:
            results.append("failing_started")
            await asyncio.sleep(0.01)
            raise ValueError("Intentional failure")

        async def success_handler1(event: Event) -> None:
            results.append("success1_started")
            await asyncio.sleep(0.02)
            results.append("success1_completed")

        async def success_handler2(event: Event) -> None:
            results.append("success2_started")
            await asyncio.sleep(0.01)
            results.append("success2_completed")

        event_bus.subscribe(EventType.ACTION, failing_handler)
        event_bus.subscribe(EventType.ACTION, success_handler1)
        event_bus.subscribe(EventType.ACTION, success_handler2)

        # Publish event
        event = Event(
            event_type=EventType.ACTION,
            source="test",
            payload={},
        )
        await event_bus.publish(event)

        # Both success handlers should complete despite failure
        assert "success1_completed" in results
        assert "success2_completed" in results
        assert "failing_started" in results

    @pytest.mark.asyncio
    async def test_real_event_log_ordering(self) -> None:
        """Test event log maintains real chronological order."""
        event_bus = EventBus()

        # Publish events with delays
        for i in range(5):
            event = Event(
                event_type=EventType.ACTION,
                source=f"agent_{i}",
                payload={"seq": i},
            )
            await event_bus.publish(event)
            await asyncio.sleep(0.01)  # Real delay

        # Get event log
        log = event_bus.get_event_log()

        # Should have all events in order
        assert len(log) == 5
        for i, event in enumerate(log):
            assert event.payload["seq"] == i

        # Verify timestamps are increasing
        timestamps = [e.timestamp for e in log]
        for i in range(len(timestamps) - 1):
            assert timestamps[i] <= timestamps[i + 1]


class TestEventBusSubscriberManagement:
    """Test real subscriber management."""

    @pytest.mark.asyncio
    async def test_dynamic_subscription(self) -> None:
        """Test subscribing/unsubscribing during execution."""
        event_bus = EventBus()
        results = []

        async def handler1(event: Event) -> None:
            results.append("h1")

        async def handler2(event: Event) -> None:
            results.append("h2")

        # Subscribe handler1
        event_bus.subscribe(EventType.ACTION, handler1)

        # Publish event 1
        await event_bus.publish(
            Event(
                event_type=EventType.ACTION,
                source="test",
                payload={},
            )
        )
        assert results == ["h1"]

        # Add handler2
        event_bus.subscribe(EventType.ACTION, handler2)

        # Publish event 2
        await event_bus.publish(
            Event(
                event_type=EventType.ACTION,
                source="test",
                payload={},
            )
        )
        assert results == ["h1", "h1", "h2"]

        # Remove handler1
        event_bus.unsubscribe(EventType.ACTION, handler1)

        # Publish event 3
        await event_bus.publish(
            Event(
                event_type=EventType.ACTION,
                source="test",
                payload={},
            )
        )
        assert results == ["h1", "h1", "h2", "h2"]

    @pytest.mark.asyncio
    async def test_type_filtering(self) -> None:
        """Test event type filtering with real events."""
        event_bus = EventBus()
        action_count = 0
        observation_count = 0

        async def action_handler(event: Event) -> None:
            nonlocal action_count
            action_count += 1

        async def observation_handler(event: Event) -> None:
            nonlocal observation_count
            observation_count += 1

        event_bus.subscribe(EventType.ACTION, action_handler)
        event_bus.subscribe(EventType.OBSERVATION, observation_handler)

        # Publish mixed events
        await event_bus.publish(
            Event(
                event_type=EventType.ACTION,
                source="test",
                payload={},
            )
        )
        await event_bus.publish(
            Event(
                event_type=EventType.OBSERVATION,
                source="test",
                payload={},
            )
        )
        await event_bus.publish(
            Event(
                event_type=EventType.ACTION,
                source="test",
                payload={},
            )
        )

        # Verify correct routing
        assert action_count == 2
        assert observation_count == 1


class TestEventBusStressTest:
    """Stress test with high load."""

    @pytest.mark.asyncio
    async def test_high_volume_events(self) -> None:
        """Test handling high volume of events."""
        event_bus = EventBus()
        received_count = 0

        async def counter(event: Event) -> None:
            nonlocal received_count
            received_count += 1

        event_bus.subscribe(EventType.ACTION, counter)

        # Publish 100 events rapidly
        tasks = []
        for i in range(100):
            event = Event(
                event_type=EventType.ACTION,
                source=f"agent_{i}",
                payload={"id": i},
            )
            tasks.append(event_bus.publish(event))

        await asyncio.gather(*tasks)

        # All should be received
        assert received_count == 100

        # Event log should have all
        assert len(event_bus.get_event_log()) == 100

    @pytest.mark.asyncio
    async def test_multiple_subscribers_high_volume(self) -> None:
        """Test multiple subscribers with high event volume."""
        event_bus = EventBus()
        counters = {"h1": 0, "h2": 0, "h3": 0}

        async def handler1(event: Event) -> None:
            counters["h1"] += 1

        async def handler2(event: Event) -> None:
            counters["h2"] += 1

        async def handler3(event: Event) -> None:
            counters["h3"] += 1

        event_bus.subscribe(EventType.ACTION, handler1)
        event_bus.subscribe(EventType.ACTION, handler2)
        event_bus.subscribe(EventType.ACTION, handler3)

        # Publish 50 events
        tasks = []
        for i in range(50):
            event = Event(
                event_type=EventType.ACTION,
                source=f"agent_{i}",
                payload={},
            )
            tasks.append(event_bus.publish(event))

        await asyncio.gather(*tasks)

        # Each handler should receive all events
        assert counters["h1"] == 50
        assert counters["h2"] == 50
        assert counters["h3"] == 50

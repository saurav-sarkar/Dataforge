"""
DFSecure — Circuit Breaker Tests (7.14)
Tests for the CircuitBreaker class in fusion_http_client.py.
"""
import time
from unittest.mock import patch

from src.services.fusion_http_client import CircuitBreaker


class TestCircuitBreakerInit:
    def test_default_state_is_closed(self):
        cb = CircuitBreaker()
        assert cb.state == "CLOSED"
        assert not cb.is_open

    def test_custom_thresholds(self):
        cb = CircuitBreaker(failure_threshold=10, cooldown_seconds=120)
        assert cb.failure_threshold == 10
        assert cb.cooldown_seconds == 120


class TestCircuitBreakerTransitions:
    def test_stays_closed_under_threshold(self):
        cb = CircuitBreaker(failure_threshold=3)
        cb.record_failure()
        cb.record_failure()
        assert cb.state == "CLOSED"
        assert not cb.is_open

    def test_opens_at_threshold(self):
        cb = CircuitBreaker(failure_threshold=3)
        for _ in range(3):
            cb.record_failure()
        assert cb.state == "OPEN"
        assert cb.is_open

    def test_success_resets_failures(self):
        cb = CircuitBreaker(failure_threshold=3)
        cb.record_failure()
        cb.record_failure()
        cb.record_success()
        assert cb.state == "CLOSED"
        # Can still absorb failures
        cb.record_failure()
        cb.record_failure()
        assert cb.state == "CLOSED"

    def test_half_open_after_cooldown(self):
        cb = CircuitBreaker(failure_threshold=2, cooldown_seconds=1)
        cb.record_failure()
        cb.record_failure()
        assert cb.state == "OPEN"

        # Simulate cooldown elapsed
        cb._last_failure_time = time.time() - 2
        assert cb.state == "HALF_OPEN"
        assert not cb.is_open  # allows retry

    def test_success_after_half_open_closes(self):
        cb = CircuitBreaker(failure_threshold=2, cooldown_seconds=1)
        cb.record_failure()
        cb.record_failure()

        cb._last_failure_time = time.time() - 2
        assert cb.state == "HALF_OPEN"

        cb.record_success()
        assert cb.state == "CLOSED"
        assert not cb.is_open

    def test_failure_after_half_open_reopens(self):
        cb = CircuitBreaker(failure_threshold=2, cooldown_seconds=1)
        cb.record_failure()
        cb.record_failure()

        cb._last_failure_time = time.time() - 2
        # Record failures again
        cb.record_failure()
        cb.record_failure()
        assert cb.state == "OPEN"


class TestCircuitBreakerEdgeCases:
    def test_exact_threshold_opens(self):
        cb = CircuitBreaker(failure_threshold=5)
        for _ in range(5):
            cb.record_failure()
        assert cb.is_open

    def test_many_successes_no_effect(self):
        cb = CircuitBreaker()
        for _ in range(100):
            cb.record_success()
        assert cb.state == "CLOSED"
        assert cb._consecutive_failures == 0

"""
DFSecure — Token Bucket Rate Limiter Tests (7.14)
"""
import asyncio
import time

import pytest

from src.services.fusion_http_client import TokenBucketRateLimiter, FusionHTTPError


class TestTokenBucketInit:
    def test_default_params(self):
        rl = TokenBucketRateLimiter()
        assert rl.rate == 10.0
        assert rl.burst == 20

    def test_custom_params(self):
        rl = TokenBucketRateLimiter(rate=5.0, burst=10)
        assert rl.rate == 5.0
        assert rl.burst == 10


class TestTokenBucketAcquire:
    @pytest.mark.asyncio
    async def test_acquire_within_burst(self):
        rl = TokenBucketRateLimiter(rate=10.0, burst=5)
        # Should succeed 5 times (burst)
        for _ in range(5):
            await rl.acquire(timeout=1.0)

    @pytest.mark.asyncio
    async def test_acquire_exceeds_burst_waits(self):
        rl = TokenBucketRateLimiter(rate=100.0, burst=2)
        # Consume burst
        await rl.acquire(timeout=1.0)
        await rl.acquire(timeout=1.0)
        # Third should still succeed with high rate (refills quickly)
        await rl.acquire(timeout=1.0)

    @pytest.mark.asyncio
    async def test_acquire_timeout_raises(self):
        rl = TokenBucketRateLimiter(rate=0.1, burst=1)
        # Consume the single token
        await rl.acquire(timeout=1.0)
        # Should timeout quickly
        with pytest.raises(FusionHTTPError) as exc_info:
            await rl.acquire(timeout=0.2)
        assert exc_info.value.status_code == 429


class TestTokenBucketRefill:
    def test_refill_adds_tokens(self):
        rl = TokenBucketRateLimiter(rate=10.0, burst=20)
        rl._tokens = 0.0
        rl._last_refill = time.time() - 1.0  # 1 second ago
        rl._refill()
        # Should have ~10 tokens (10 tokens/sec × 1 sec)
        assert rl._tokens >= 9.0

    def test_refill_capped_at_burst(self):
        rl = TokenBucketRateLimiter(rate=100.0, burst=5)
        rl._tokens = 0.0
        rl._last_refill = time.time() - 10.0  # 10 seconds ago
        rl._refill()
        assert rl._tokens == 5.0  # capped at burst

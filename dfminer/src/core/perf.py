"""
DFMiner — Performance Utilities
Lightweight timing decorator and context manager for performance auditing.
"""
import logging
import time
from contextlib import contextmanager
from functools import wraps
from typing import Callable

logger = logging.getLogger("dfminer.perf")


@contextmanager
def perf_timer(label: str):
    """
    Context manager that logs execution time.

    Usage:
        with perf_timer("schema_refresh"):
            do_expensive_work()
    """
    start = time.perf_counter()
    yield
    elapsed_ms = (time.perf_counter() - start) * 1000
    logger.info("PERF %s: %.1fms", label, elapsed_ms)


def timed(label: str | None = None) -> Callable:
    """
    Decorator that logs function execution time.

    Usage:
        @timed("query_execute")
        def execute(self, ...):
            ...
    """
    def decorator(func):
        name = label or f"{func.__module__}.{func.__qualname__}"

        @wraps(func)
        def wrapper(*args, **kwargs):
            start = time.perf_counter()
            try:
                result = func(*args, **kwargs)
                elapsed_ms = (time.perf_counter() - start) * 1000
                logger.info("PERF %s: %.1fms (ok)", name, elapsed_ms)
                return result
            except Exception:
                elapsed_ms = (time.perf_counter() - start) * 1000
                logger.info("PERF %s: %.1fms (error)", name, elapsed_ms)
                raise

        @wraps(func)
        async def async_wrapper(*args, **kwargs):
            start = time.perf_counter()
            try:
                result = await func(*args, **kwargs)
                elapsed_ms = (time.perf_counter() - start) * 1000
                logger.info("PERF %s: %.1fms (ok)", name, elapsed_ms)
                return result
            except Exception:
                elapsed_ms = (time.perf_counter() - start) * 1000
                logger.info("PERF %s: %.1fms (error)", name, elapsed_ms)
                raise

        import asyncio
        if asyncio.iscoroutinefunction(func):
            return async_wrapper
        return wrapper
    return decorator

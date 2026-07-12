"""Latency measurement helper used to log how long external calls take."""
import time
from contextlib import contextmanager
from typing import Iterator


@contextmanager
def measure_latency_ms() -> Iterator[dict[str, float]]:
    """Yields a dict that is populated with `elapsed_ms` once the block exits."""
    result: dict[str, float] = {}
    start = time.perf_counter()
    try:
        yield result
    finally:
        result["elapsed_ms"] = round((time.perf_counter() - start) * 1000, 2)

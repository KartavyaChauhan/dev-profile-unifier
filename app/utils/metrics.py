"""Application metrics helpers."""

from __future__ import annotations

import threading
from dataclasses import dataclass


@dataclass
class RequestStats:
    count: int = 0
    error_count: int = 0
    total_duration_ms: float = 0.0


class MetricsRegistry:
    """In-memory metrics registry for API-level counters and timings."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._requests = RequestStats()
        self._by_route: dict[str, RequestStats] = {}

    def record_request(self, route: str, *, duration_ms: float, success: bool) -> None:
        with self._lock:
            self._requests.count += 1
            self._requests.total_duration_ms += duration_ms
            if not success:
                self._requests.error_count += 1

            stats = self._by_route.setdefault(route, RequestStats())
            stats.count += 1
            stats.total_duration_ms += duration_ms
            if not success:
                stats.error_count += 1

    def snapshot(self) -> dict:
        with self._lock:
            total = self._requests.count
            avg = (self._requests.total_duration_ms / total) if total else 0.0
            return {
                "requests_total": total,
                "requests_error_total": self._requests.error_count,
                "requests_avg_duration_ms": round(avg, 2),
                "routes": {
                    route: {
                        "count": stats.count,
                        "error_count": stats.error_count,
                        "avg_duration_ms": round(
                            (stats.total_duration_ms / stats.count), 2
                        )
                        if stats.count
                        else 0.0,
                    }
                    for route, stats in sorted(self._by_route.items())
                },
            }


metrics_registry = MetricsRegistry()

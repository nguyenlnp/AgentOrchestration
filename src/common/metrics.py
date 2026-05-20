"""Metrics collection and reporting."""

import time
from collections import defaultdict
from typing import Dict, List, Union
from threading import Lock


class MetricsCollector:
    def __init__(self):
        self._lock = Lock()
        self._counters: Dict[str, int] = defaultdict(int)
        self._gauges: Dict[str, float] = {}
        self._histograms: Dict[str, List[float]] = defaultdict(list)
        self._timers: Dict[str, float] = {}

    def increment(self, metric: str, value: int = 1) -> None:
        with self._lock:
            self._counters[metric] += value

    def gauge(self, metric: str, value: float) -> None:
        """Record a gauge metric value.

        Only numeric values (int, float) are accepted. Non-numeric values
        are rejected with a TypeError to prevent downstream exporter failures.

        Args:
            metric: The metric name.
            value: A numeric value (int or float). Strings and other
                   non-numeric types are rejected.

        Raises:
            TypeError: If value is not an int or float.
        """
        if not isinstance(value, (int, float)):
            raise TypeError(
                f"Gauge metric '{metric}' expects a numeric value, "
                f"got {type(value).__name__}: {value!r}"
            )
        # Reject bool values — in Python bool is a subclass of int,
        # but True/False are not meaningful gauge readings.
        if isinstance(value, bool):
            raise TypeError(
                f"Gauge metric '{metric}' expects a numeric value, "
                f"got bool: {value!r}. Use an int or float instead."
            )
        with self._lock:
            self._gauges[metric] = float(value)

    def observe(self, metric: str, value: float) -> None:
        with self._lock:
            self._histograms[metric].append(value)

    def start_timer(self, metric: str) -> None:
        with self._lock:
            self._timers[metric] = time.time()

    def stop_timer(self, metric: str) -> float:
        with self._lock:
            if metric in self._timers:
                duration = time.time() - self._timers.pop(metric)
                self.observe(metric, duration)
                return duration
        return 0.0

    def snapshot(self) -> Dict:
        with self._lock:
            return {
                "counters": dict(self._counters),
                "gauges": dict(self._gauges),
                "histograms": {k: {"count": len(v), "sum": sum(v), "avg": sum(v) / len(v) if v else 0}
                               for k, v in self._histograms.items()},
            }


metrics = MetricsCollector()
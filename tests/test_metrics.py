import pytest
from src.common.metrics import MetricsCollector


class TestMetricsCollector:
    def setup_method(self):
        self.metrics = MetricsCollector()

    def test_increment(self):
        self.metrics.increment("requests.total")
        self.metrics.increment("requests.total")
        snapshot = self.metrics.snapshot()
        assert snapshot["counters"]["requests.total"] == 2

    def test_gauge(self):
        self.metrics.gauge("memory.usage", 85.5)
        snapshot = self.metrics.snapshot()
        assert snapshot["gauges"]["memory.usage"] == 85.5

    def test_observe(self):
        self.metrics.observe("response.time", 0.5)
        self.metrics.observe("response.time", 1.5)
        snapshot = self.metrics.snapshot()
        assert snapshot["histograms"]["response.time"]["count"] == 2
        assert snapshot["histograms"]["response.time"]["avg"] == 1.0

    def test_timer(self):
        self.metrics.start_timer("operation")
        import time
        time.sleep(0.01)
        duration = self.metrics.stop_timer("operation")
        assert duration > 0.005

    # --- Regression tests for gauge type validation (Issue #811) ---

    def test_gauge_rejects_string_value(self):
        """Gauges should reject string values to prevent exporter failures."""
        with pytest.raises(TypeError, match="expects a numeric value"):
            self.metrics.gauge("cpu.usage", "85%")

    def test_gauge_rejects_none_value(self):
        """Gauges should reject None values."""
        with pytest.raises(TypeError, match="expects a numeric value"):
            self.metrics.gauge("cpu.usage", None)

    def test_gauge_rejects_list_value(self):
        """Gauges should reject list values."""
        with pytest.raises(TypeError, match="expects a numeric value"):
            self.metrics.gauge("cpu.usage", [1, 2, 3])

    def test_gauge_rejects_dict_value(self):
        """Gauges should reject dict values."""
        with pytest.raises(TypeError, match="expects a numeric value"):
            self.metrics.gauge("cpu.usage", {"value": 85})

    def test_gauge_rejects_bool_value(self):
        """Gauges should reject bool values — bool is a subclass of int
        in Python, but True/False are not meaningful gauge readings."""
        with pytest.raises(TypeError, match="expects a numeric value"):
            self.metrics.gauge("feature.enabled", True)
        with pytest.raises(TypeError, match="expects a numeric value"):
            self.metrics.gauge("feature.enabled", False)

    def test_gauge_accepts_int_value(self):
        """Gauges should accept plain int values."""
        self.metrics.gauge("memory.usage", 85)
        snapshot = self.metrics.snapshot()
        assert snapshot["gauges"]["memory.usage"] == 85.0

    def test_gauge_accepts_float_value(self):
        """Gauges should accept float values."""
        self.metrics.gauge("memory.usage", 85.5)
        snapshot = self.metrics.snapshot()
        assert snapshot["gauges"]["memory.usage"] == 85.5

    def test_gauge_accepts_negative_value(self):
        """Gauges should accept negative numeric values."""
        self.metrics.gauge("temperature.delta", -5.3)
        snapshot = self.metrics.snapshot()
        assert snapshot["gauges"]["temperature.delta"] == -5.3

    def test_gauge_accepts_zero_value(self):
        """Gauges should accept zero as a valid numeric value."""
        self.metrics.gauge("errors.count", 0)
        snapshot = self.metrics.snapshot()
        assert snapshot["gauges"]["errors.count"] == 0.0

    def test_gauge_coerces_int_to_float(self):
        """Gauges should store int values as float internally."""
        self.metrics.gauge("memory.usage", 85)
        snapshot = self.metrics.snapshot()
        assert isinstance(snapshot["gauges"]["memory.usage"], float)

    def test_gauge_type_error_message_includes_metric_name(self):
        """TypeError message should include the metric name for debuggability."""
        with pytest.raises(TypeError, match="cpu.usage"):
            self.metrics.gauge("cpu.usage", "invalid")

    def test_gauge_type_error_message_includes_actual_type(self):
        """TypeError message should include the actual type for debuggability."""
        with pytest.raises(TypeError, match="str"):
            self.metrics.gauge("cpu.usage", "invalid")
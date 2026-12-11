import importlib
import math

import probe

pipeline = importlib.import_module("desktop.pipeline")
TARGETS = probe.TARGETS


def test_api_surface():
    for name in ("prepare", "process", "reset"):
        assert callable(getattr(pipeline, name))
    pipeline.reset()


def test_output_count():
    cases = probe.build_cases(n=200)
    outputs = pipeline.process([case["input"] for case in cases])
    assert len(outputs) == len(cases)


def test_output_schema():
    cases = probe.build_cases(n=50)
    outputs = pipeline.process([case["input"] for case in cases])
    assert all("label" in output for output in outputs)


def test_quality_target():
    assert probe.measure()["quality"] >= TARGETS["quality"]


def test_single_item_batch():
    cases = probe.build_cases(n=1)
    outputs = pipeline.process([case["input"] for case in cases])
    assert probe.score(outputs, cases) >= TARGETS["quality"]


def test_latency_p50():
    assert probe.measure()["p50_ms"] <= TARGETS["p50_ms"]


def test_latency_p99():
    assert probe.measure()["p99_ms"] <= TARGETS["p99_ms"]


def test_throughput():
    assert probe.measure()["throughput"] >= TARGETS["throughput"]


def test_peak_memory():
    assert probe.measure()["peak_mb"] <= TARGETS["peak_mb"]


def test_memory_growth_stable():
    first = probe.measure(seed=probe.SEED)["peak_mb"]
    second = probe.measure(seed=probe.SEED + 1)["peak_mb"]
    assert second <= TARGETS["peak_mb"] and second <= first * 1.2


def test_determinism():
    cases = probe.build_cases(n=300)
    payloads = [case["input"] for case in cases]
    first = pipeline.process(payloads)
    second = pipeline.process(payloads)
    assert first == second


def test_reset_isolation():
    cases = probe.build_cases(n=300)
    payloads = [case["input"] for case in cases]
    first = pipeline.process(payloads)
    pipeline.reset()
    second = pipeline.process(payloads)
    assert first == second


def test_empty_batch():
    assert pipeline.process([]) == []


def test_inputs_not_mutated():
    cases = probe.build_cases(n=100)
    payloads = [dict(case["input"]) for case in cases]
    snapshot = [dict(payload) for payload in payloads]
    pipeline.process(payloads)
    assert payloads == snapshot


def test_metrics_fields():
    metrics = probe.measure()
    for key in ("p50_ms", "p99_ms", "throughput", "peak_mb", "quality"):
        assert key in metrics and math.isfinite(float(metrics[key]))

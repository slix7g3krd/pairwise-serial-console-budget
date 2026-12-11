"""串口帧完整性探针：固定业务负载 + 可观测指标，不提供实现。"""
import json
import random
import statistics
import sys
import time
import tracemalloc
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import importlib

pipeline = importlib.import_module("desktop.pipeline")

KIND = "accuracy"
N = 30000
SEED = 11
TARGETS = {"p50_ms": 30.0, "p99_ms": 80.0, "throughput": 5000.0, "peak_mb": 96.0, "quality": 0.9999}

_CACHE = {}
OUTPUT_KEYS = {"accuracy": "label"}


def frame_label(frame):
    if frame["retry"] or frame["sequence"] <= frame["last_sequence"]:
        return 2
    if frame["actual_len"] < frame["declared_len"]:
        return 1
    if frame["checksum"] != frame["expected_checksum"]:
        return 1
    return 0


def build_frame(rnd, index):
    declared = rnd.randrange(8, 65)
    actual = declared
    checksum = rnd.randrange(0, 256)
    expected = checksum
    sequence = rnd.randrange(1, 100000)
    last = sequence - 1
    retry = False

    mode = index % 4
    if mode == 1:
        actual = rnd.randrange(0, declared)
    elif mode == 2:
        expected = (checksum + 1 + rnd.randrange(0, 255)) % 256
    elif mode == 3:
        if rnd.random() < 0.5:
            retry = True
        else:
            last = sequence + rnd.randrange(0, 5)

    return {
        "declared_len": declared,
        "actual_len": actual,
        "checksum": checksum,
        "expected_checksum": expected,
        "sequence": sequence,
        "last_sequence": last,
        "retry": retry,
    }


def build_cases(seed=SEED, n=N):
    rnd = random.Random(seed)
    cases = []
    for index in range(n):
        frame = build_frame(rnd, index)
        cases.append({
            "id": index,
            "input": frame,
            "expect": {"label": frame_label(frame)},
        })
    return cases


def score(outputs, cases):
    if outputs is None or len(outputs) != len(cases):
        return 0.0
    correct = 0
    for output, case in zip(outputs, cases):
        if output.get("label") == case["expect"]["label"]:
            correct += 1
    return correct / len(cases)


def measure(seed=SEED, n=N, repeats=3):
    key = (seed, n, repeats)
    if key in _CACHE:
        return _CACHE[key]
    cases = build_cases(seed, n)
    payloads = [case["input"] for case in cases]
    pipeline.reset()
    pipeline.prepare(payloads)
    tracemalloc.start()
    runs = []
    outputs = None
    started = time.perf_counter()
    for _ in range(repeats):
        t0 = time.perf_counter()
        outputs = pipeline.process(payloads)
        runs.append((time.perf_counter() - t0) * 1000.0)
    total = time.perf_counter() - started
    _current, peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    result = {
        "p50_ms": statistics.median(runs),
        "p99_ms": max(runs),
        "throughput": (n * repeats) / total if total > 0 else 0.0,
        "peak_mb": peak / (1024 * 1024),
        "quality": score(outputs, cases),
        "items": n,
        "repeats": repeats,
    }
    _CACHE[key] = result
    return result


if __name__ == "__main__":
    metrics = measure()
    print(json.dumps(metrics, ensure_ascii=False, indent=2))
    for key, target in TARGETS.items():
        actual = metrics.get(key)
        if key in ("p50_ms", "p99_ms", "peak_mb"):
            flag = "PASS" if actual is not None and actual <= target else "FAIL"
        else:
            flag = "PASS" if actual is not None and actual >= target else "FAIL"
        print(f"{key:12s} target={target} actual={actual} {flag}")

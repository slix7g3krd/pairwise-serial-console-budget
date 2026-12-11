import importlib

import probe

pipeline = importlib.import_module("desktop.pipeline")


def frame(**overrides):
    base = {
        "declared_len": 16,
        "actual_len": 16,
        "checksum": 42,
        "expected_checksum": 42,
        "sequence": 100,
        "last_sequence": 99,
        "retry": False,
    }
    base.update(overrides)
    return base


def labels(frames):
    return [item["label"] for item in pipeline.process(frames)]


def test_complete_frame():
    assert labels([frame()]) == [0]


def test_truncated_by_length():
    assert labels([frame(actual_len=9)]) == [1]


def test_truncated_by_checksum():
    assert labels([frame(checksum=7)]) == [1]


def test_retransmit_by_sequence():
    assert labels([frame(sequence=99, last_sequence=99)]) == [2]


def test_retransmit_by_flag():
    assert labels([frame(retry=True)]) == [2]


def test_retransmit_precedes_truncation():
    assert labels([frame(retry=True, actual_len=4)]) == [2]


def test_volume_matches_reference():
    cases = probe.build_cases(seed=19, n=2000)
    actual = labels([case["input"] for case in cases])
    expected = [case["expect"]["label"] for case in cases]
    assert actual == expected


def test_inputs_not_mutated_by_business_path():
    payloads = [frame(sequence=index + 1, last_sequence=index) for index in range(50)]
    snapshot = [dict(payload) for payload in payloads]
    pipeline.process(payloads)
    assert payloads == snapshot

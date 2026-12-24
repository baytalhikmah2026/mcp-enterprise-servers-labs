"""The stopwatch counts honestly."""
from larkspur.perf.stopwatch import Times, measure, percentile


def test_percentiles_are_real_runs():
    hundred = [float(n) for n in range(100, 0, -1)]
    assert (percentile(hundred, 50), percentile(hundred, 95), percentile(hundred, 99)) == (50, 95, 99)
    assert percentile([3.0], 99) == 3 and Times([1.0, 9.0, 2.0]).median == 2


def test_preparation_isnt_timed():
    order = []
    times = measure(lambda: order.append("work"), runs=2, before=lambda: order.append("prepare"))
    assert order == ["prepare", "work"] * 2 and len(times.runs) == 2

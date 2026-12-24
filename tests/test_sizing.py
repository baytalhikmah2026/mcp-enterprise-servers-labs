"""The calculation for ten thousand agents."""
from larkspur.perf.sizing import calls_per_second, copies


def test_what_ten_thousand_agents_ask():
    assert round(calls_per_second(10_000, thinking=59.5, answering=0.5)) == 167
    assert calls_per_second(10_000, thinking=9.5, answering=0.5) == 1000  # busier agents, six times the work


def test_a_reserve_costs_copies():
    assert copies(167, one_copy=25) == 10  # 17.5 of each 25 may be used
    assert copies(167, one_copy=25, reserve=0) == 7

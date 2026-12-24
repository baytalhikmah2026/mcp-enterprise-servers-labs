"""From a measurement to a plan: how many copies would a much bigger crowd need?"""
import math


def calls_per_second(agents: int, thinking: float, answering: float) -> float:
    """Each agent asks, waits for the answer, thinks, and asks again. Both times are in seconds."""
    return agents / (thinking + answering)


def copies(calls: float, one_copy: float, reserve: float = 0.3) -> int:
    """How many copies carry this many calls a second, if we never want to use the last `reserve` of each."""
    return math.ceil(calls / (one_copy * (1 - reserve)))

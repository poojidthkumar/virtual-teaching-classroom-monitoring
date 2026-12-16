"""
M1-G09: Offline tests for latency optimization (no API key needed).
Run: python tests/test_latency.py
"""
import os, sys

sys.path.append(os.path.join(os.path.dirname(__file__), ".."))
from latency import average_latency, cached_llm, check_latency, timed_llm

MSG_A = [{"role": "user", "content": "Topic: Loops"}]
MSG_B = [{"role": "user", "content": "Topic: Lists"}]


def make_counting_llm():
    calls = []

    def llm(messages):
        calls.append(messages)
        return f"answer for {messages[-1]['content']}"

    return llm, calls


def test_cache_avoids_second_call():
    llm, calls = make_counting_llm()
    cached = cached_llm(llm)
    first = cached(MSG_A)
    second = cached(MSG_A)
    assert first == second
    assert len(calls) == 1


def test_different_prompt_calls_llm_again():
    llm, calls = make_counting_llm()
    cached = cached_llm(llm)
    cached(MSG_A)
    cached(MSG_B)
    assert len(calls) == 2


def test_timed_records_each_real_call():
    llm, _ = make_counting_llm()
    log = []
    timed = timed_llm(llm, log)
    timed(MSG_A)
    timed(MSG_B)
    assert len(log) == 2


def test_cache_hits_are_not_timed():
    llm, _ = make_counting_llm()
    log = []
    pipeline = cached_llm(timed_llm(llm, log))
    pipeline(MSG_A)
    pipeline(MSG_A)
    assert len(log) == 1


def test_slow_call_is_flagged():
    assert check_latency([0.5, 12.0])


def test_fast_calls_pass():
    assert check_latency([0.5, 1.2]) == []


def test_average_latency():
    assert average_latency([1.0, 3.0]) == 2.0
    assert average_latency([]) == 0.0


if __name__ == "__main__":
    test_cache_avoids_second_call()
    test_different_prompt_calls_llm_again()
    test_timed_records_each_real_call()
    test_cache_hits_are_not_timed()
    test_slow_call_is_flagged()
    test_fast_calls_pass()
    test_average_latency()
    print("PASS: all latency tests")
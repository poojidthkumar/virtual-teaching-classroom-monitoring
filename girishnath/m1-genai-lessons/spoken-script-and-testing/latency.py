"""
M1-G09: Optimize GenAI response latency.
- cached_llm(): an identical prompt is answered from memory, so the LLM is not called again
- timed_llm(): records how long each real LLM call takes
- check_latency(): flags calls that go over the time budget
Use it as cached_llm(timed_llm(llm_call, log)) so cache hits are not counted as slow calls.
The LLM call is passed in as a function, so tests run without an API key.
"""
import json
import time

LATENCY_BUDGET_SECONDS = 10.0


def cached_llm(llm_call):
    cache = {}

    def wrapper(messages):
        key = json.dumps(messages, sort_keys=True)
        if key not in cache:
            cache[key] = llm_call(messages)
        return cache[key]

    wrapper.cache = cache
    return wrapper


def timed_llm(llm_call, log: list):
    def wrapper(messages):
        start = time.perf_counter()
        result = llm_call(messages)
        log.append(time.perf_counter() - start)
        return result

    return wrapper


def check_latency(log, budget=LATENCY_BUDGET_SECONDS) -> list:
    slow = [round(t, 2) for t in log if t > budget]
    if slow:
        return [f"{len(slow)} call(s) over the {budget}s budget: {slow}"]
    return []


def average_latency(log) -> float:
    return sum(log) / len(log) if log else 0.0
"""
M1-G07: Spoken-ready lesson scripts.
Turns a lesson plan into plain text a TTS voice can read aloud:
no markdown, no bullets, no arrows, and a length limit based on a token budget.
"""
import re

MAX_TOKENS = 600                       # token budget for the LLM reply
TOKENS_PER_WORD = 1.4                  # rough estimate for English text
MAX_SCRIPT_WORDS = int(MAX_TOKENS / TOKENS_PER_WORD)

LLM_OPTIONS = {"max_tokens": MAX_TOKENS, "temperature": 0.4}


def estimate_tokens(text: str) -> int:
    return int(len(text.split()) * TOKENS_PER_WORD)


def clean_for_speech(text: str) -> str:
    text = re.sub(r"->|=>|→", " then ", text)                 # arrows first, before '>' is removed
    text = re.sub(r"[*#`>]", "", text)                       # markdown symbols (underscore kept for code like case _)
    text = re.sub(r"^\s*[-•]\s*", "", text, flags=re.MULTILINE)  # bullet points
    text = re.sub(r"\s+", " ", text).strip()
    return text


def build_spoken_script(plan: dict) -> str:
    parts = [f"Today's lesson is {plan['title']}.", plan["explanation"]]
    for i, example in enumerate(plan["examples"], 1):
        parts.append(f"Example {i}. {example}")
    return clean_for_speech(" ".join(parts))


def check_script_length(script: str) -> list:
    words = len(script.split())
    if words > MAX_SCRIPT_WORDS:
        return [f"script is {words} words, limit is {MAX_SCRIPT_WORDS}"]
    return []


def trim_to_limit(script: str, limit: int = MAX_SCRIPT_WORDS) -> str:
    """Cut to the word limit, then end at the last full sentence."""
    words = script.split()
    if len(words) <= limit:
        return script
    cut = " ".join(words[:limit])
    last_stop = max(cut.rfind(". "), cut.rfind("? "), cut.rfind("! "))
    if last_stop > 0:
        return cut[:last_stop + 1]
    return cut
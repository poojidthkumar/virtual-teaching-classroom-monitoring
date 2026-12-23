"""
Spoken-ready lesson script (from M1-G07).
Plain text for a TTS voice: no markdown, no bullets, no arrows, length limit from token budget.
"""
import json
import re

MAX_TOKENS = 600
TOKENS_PER_WORD = 1.4
MAX_SCRIPT_WORDS = int(MAX_TOKENS / TOKENS_PER_WORD)

LLM_OPTIONS = {"max_tokens": MAX_TOKENS, "temperature": 0.4}


def estimate_tokens(text: str) -> int:
    return int(len(text.split()) * TOKENS_PER_WORD)


def clean_for_speech(text: str) -> str:
    text = re.sub(r"->|=>|→", " then ", text)                 # arrows first, before '>' is removed
    # Only markdown goes away. Symbols of the lesson (#, *args, x > 5) stay: the voice says them.
    text = re.sub(r"^\s*#{1,6}\s+|^\s*>\s+", "", text, flags=re.MULTILINE)       # headings and quotes
    text = re.sub(r"\*\*(\w(?:[^*]*\w)?)\*\*", r"\1", text)                    # bold
    text = text.replace("`", "")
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
    words = script.split()
    if len(words) <= limit:
        return script
    cut = " ".join(words[:limit])
    last_stop = max(cut.rfind(". "), cut.rfind("? "), cut.rfind("! "))
    if last_stop > 0:
        return cut[:last_stop + 1]
    return cut


# ---------- Classroom style ----------
CLASSROOM_PROMPT = """
You are teaching this lesson aloud to diploma students in India. Write exactly what you say in class.

Topic: {title}
Explanation: {explanation}
Example 1: {first}
Example 2: {second}

Speak like a real, friendly teacher:
- Start with "Today's lesson is {title}." and then a short question that makes students curious.
- Explain step by step in short, simple spoken sentences (at most 18 words each).
- Ask the class one or two small questions while explaining and answer them yourself.
- Compare the idea with something from daily life in India.
- Then say the two examples. Begin them exactly with "Example 1." and "Example 2."
- End with a short recap and one encouraging sentence.
Use only facts from the explanation and the examples. No lists, headings, symbols or emojis.
Length: 130 to 260 words.

Return JSON only: {{"script": "string"}}
"""
MIN_CLASSROOM_WORDS = 90


def build_classroom_script(llm_call, plan: dict) -> str:
    """Script in the style of a class, or the plain script if the AI answer is not usable."""
    examples = plan["examples"]
    prompt = CLASSROOM_PROMPT.format(title=plan["title"], explanation=plan["explanation"], first=examples[0], second=examples[1])
    try:
        script = json.loads(llm_call([{"role": "user", "content": prompt}]))["script"]
        script = clean_for_speech(script)
    except (ValueError, KeyError, TypeError, AttributeError):
        return build_spoken_script(plan)
    in_order = 0 < script.find("Example 1.") < script.find("Example 2.")
    if not in_order or len(script.split()) < MIN_CLASSROOM_WORDS or check_script_length(script):
        return build_spoken_script(plan)
    return script

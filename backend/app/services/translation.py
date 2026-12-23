"""Translate an approved lesson script into Tamil or Telugu for the virtual teacher.

The script is split into sentences and translated in small groups, so every
translated sentence keeps its place: the player, the animations and the
transcript can follow it.
"""
import json
import re

from app.services.llm_client import extract_json_text

# code -> (name for the prompt, first and last letter of the script, word for "Example")
LANGUAGES = {
    "ta": ("Tamil", "\u0b80", "\u0bff", "உதாரணம்"),
    "te": ("Telugu", "\u0c00", "\u0c7f", "ఉదాహరణ"),
}
GROUP_SIZE = 4          # keeps each answer well inside the token limit
ATTEMPTS = 2

_ABBREVIATION = re.compile(r"\b(?:e\.g|i\.e|etc|vs|Dr|Mr|Mrs|Ms|Prof|Fig|No)\.$", re.IGNORECASE)
_EXAMPLE = re.compile(r"^Example (\d+)\.\s*", re.IGNORECASE)

# Change a number to translate the stored lessons of that language again.
PROMPT_VERSIONS = {"ta": "3", "te": "2"}

# How a teacher really talks in class. Tamil needs this most, because its written
# and spoken forms are very different.
SPOKEN_STYLE = {
    "ta": """
- Use spoken Tamil (pechu thamizh), as a friendly teacher in Tamil Nadu talks to students, not book Tamil.
  Endings to use: -னா, -ல, -க்கு, -ங்க, இருக்கு, பண்ணும், பண்ணுது, சொல்றேன், பாக்கலாம், இதனால.
  Never use book endings such as -கிறது, -கின்றன, உள்ளது, ஆகும், வேண்டும், என்பது.
- Stay respectful. No slang and no words of only one district.
- Examples:
  "A process is a running program." -> "Process-னா, ஓடிட்டு இருக்குற ஒரு program தாங்க."
  "The operating system decides which program runs first." -> "எந்த program முதல்ல ஓடணும்னு operating system தான் முடிவு பண்ணும்."
  "This keeps the computer fast for every user." -> "இதனால computer எல்லாருக்கும் வேகமா வேலை செய்யும்."
""",
}
# Endings of written Tamil. An answer full of them is asked for again.
_BOOK_TAMIL = re.compile(r"(?:கிறது|கின்றது|கின்றன|கிறார்கள்|உள்ளது|உள்ளன|ஆகும்|வேண்டும்|என்பது|படுகிறது)(?=[\s.,!?;:]|$)")

PROMPT = """You are a friendly polytechnic teacher in India, explaining a lesson aloud in {language}.
Say each English sentence the way a real teacher speaks in class: everyday spoken {language}
(not formal written or textbook {language}), short, warm and easy to follow.
Rules:
- Write in the {language} script. Keep common technical words that students know in English
  (CPU, process, memory, Python, loop) in English letters.
- Keep the meaning exactly. Do not add, drop or join sentences.
- Return only JSON: {{"sentences": ["...", "..."]}} with exactly {count} items in the same order.{style}"""


def split_sentences(script: str) -> list[str]:
    """Sentences of a script. "Example 1." stays with the sentence after it."""
    sentences: list[str] = []
    for part in re.split(r"(?<=[.!?])\s+", " ".join(script.split())):
        if not part:
            continue
        if sentences and (re.fullmatch(r"Example \d+\.", sentences[-1], re.IGNORECASE)
                          or _ABBREVIATION.search(sentences[-1])):
            sentences[-1] += f" {part}"
        else:
            sentences.append(part)
    return sentences


def _translate_group(llm_call, group: list[str], language: str) -> list[str]:
    name, first, last, _ = LANGUAGES[language]
    messages = [
        {"role": "system", "content": PROMPT.format(language=name, count=len(group), style=SPOKEN_STYLE.get(language, "").rstrip())},
        {"role": "user", "content": json.dumps({"sentences": group}, ensure_ascii=False)},
    ]
    problem, spoken_enough = "", []
    for attempt in range(ATTEMPTS):
        try:
            items = json.loads(extract_json_text(llm_call(messages)))["sentences"]
        except (ValueError, KeyError, TypeError) as exc:
            problem = f"answer is not valid JSON ({type(exc).__name__})"
            continue
        if not isinstance(items, list) or len(items) != len(group):
            problem = "answer has a different number of sentences"
            continue
        items = [" ".join(str(item).split()) for item in items]
        if all(items) and all(any(first <= letter <= last for letter in item) for item in items):
            bookish = [item for item in items if _BOOK_TAMIL.search(item)]
            if bookish and attempt + 1 < ATTEMPTS:
                # Correct, but it sounds like a textbook: ask once more, then accept it.
                messages = messages + [
                    {"role": "assistant", "content": json.dumps({"sentences": items}, ensure_ascii=False)},
                    {"role": "user", "content": "These sound like a textbook: " + " | ".join(bookish)
                     + " Say all sentences again in spoken Tamil. Return only the JSON."}]
                spoken_enough = items
                continue
            return items
        problem = f"answer is not in {name}"
    if spoken_enough:
        return spoken_enough
    raise ValueError(f"Translation failed: {problem}")


def translate_script(llm_call, script: str, language: str) -> list[dict[str, str]]:
    """[{"source": English sentence, "text": translated sentence}, ...]"""
    source = split_sentences(script)
    bodies = [_EXAMPLE.sub("", sentence) for sentence in source]
    translated: list[str] = []
    for start in range(0, len(bodies), GROUP_SIZE):
        translated += _translate_group(llm_call, bodies[start:start + GROUP_SIZE], language)
    result = []
    for sentence, text in zip(source, translated):
        example = _EXAMPLE.match(sentence)
        prefix = f"{LANGUAGES[language][3]} {example.group(1)}. " if example else ""
        result.append({"source": sentence, "text": prefix + text})
    return result

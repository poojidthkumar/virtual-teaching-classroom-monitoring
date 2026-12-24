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
GROUP_SIZE = 10          # sentences per request: free plans also count requests
ATTEMPTS = 2

_ABBREVIATION = re.compile(r"\b(?:e\.g|i\.e|etc|vs|Dr|Mr|Mrs|Ms|Prof|Fig|No)\.$", re.IGNORECASE)
_EXAMPLE = re.compile(r"^Example (\d+)\.\s*", re.IGNORECASE)

# Change a number to translate the stored lessons of that language again.
PROMPT_VERSIONS = {"ta": "4", "te": "2"}

# How a teacher really talks in class. Tamil needs this most, because its written
# and spoken forms are very different.
SPOKEN_STYLE = {
    "ta": """
- Use spoken Tamil (pechu thamizh), as a friendly teacher in Tamil Nadu talks to students, not book Tamil.
- First understand the English sentence. Then say its whole meaning the way you would explain it to a student.
  Never translate word by word. Every fact, condition and number must still be there.
- Only technical terms stay in English letters. Say ordinary words (right, order, start, increase) in Tamil.
- Add an ending to an English word only where Tamil grammar needs it. Do not put -னு after every English word,
  and do not end a sentence with a loose word such as இதனால.
- Never use book endings such as -கிறது, -கின்றன, உள்ளது, ஆகும், வேண்டும், என்பது. No slang.
- Read each sentence again before you answer: a student who hears it once must understand it.
Examples:
"Today's lesson is Variables." -> "இன்னைக்கு நாம பாக்கப் போறது Variables."
"Indentation is the whitespace at the beginning of a line that tells Python which statements belong together."
-> "Indentation-னா, ஒரு line ஆரம்பிக்கிறதுக்கு முன்னாடி நாம விடுற இடைவெளி. எந்தெந்த statements ஒண்ணா சேரும்னு அத வெச்சு தான் Python கண்டுபிடிக்கும்."
"Python will raise an error if the indentation is inconsistent, because it cannot determine the program structure."
-> "Indentation ஒரே மாதிரி இல்லன்னா, Python error காட்டும். ஏன்னா, program எப்படி அமைஞ்சிருக்குன்னு அதுக்குப் புரியாது."
"Comments are notes written in code that the computer ignores when it runs."
-> "Comments-னா, code-க்குள்ள நாம எழுதி வைக்கிற குறிப்பு. Program ஓடும்போது computer அத கண்டுக்காது."
"The operating system decides which program runs first and for how long."
-> "எந்த program முதல்ல ஓடணும், எவ்வளவு நேரம் ஓடணும்னு operating system தான் முடிவு பண்ணும்."
""",
}
# Endings of written Tamil, or a loose last word. Such an answer is asked for again.
_BOOK_TAMIL = re.compile(r"(?:கிறது|கின்றது|கின்றன|கிறார்கள்|உள்ளது|உள்ளன|ஆகும்|வேண்டும்|என்பது|படுகிறது)(?=[\s.,!?;:]|$)|,\s*இதனால\s*[.!]?$")
LONG_SENTENCE = 60       # letters of English; a translation under half as long has lost something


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
    problem, usable = "", []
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
            again = [item for item in items if _BOOK_TAMIL.search(item)]
            short = [source for source, item in zip(group, items) if len(source) > LONG_SENTENCE and len(item) < len(source) / 2]
            if (again or short) and attempt + 1 < ATTEMPTS:
                # Usable, but it sounds like a textbook or left something out: ask once more, then accept it.
                wishes = ["These sound like a textbook, say them in spoken Tamil: " + " | ".join(again)] if again else []
                wishes += ["These lost part of the meaning: " + " | ".join(short)] if short else []
                messages = messages + [
                    {"role": "assistant", "content": json.dumps({"sentences": items}, ensure_ascii=False)},
                    {"role": "user", "content": "\n".join(wishes) + "\nReturn all sentences again as the same JSON."}]
                usable = items
                continue
            return items
        problem = f"answer is not in {name}"
    if usable:
        return usable
    raise ValueError(f"Translation failed: {problem}")


def _translate_all(llm_call, sentences: list[str], language: str) -> list[str]:
    """One request for the sentences; two smaller ones when the answer is not usable."""
    try:
        return _translate_group(llm_call, sentences, language)
    except ValueError:
        if len(sentences) < 4:
            raise
        half = (len(sentences) + 1) // 2
        return _translate_all(llm_call, sentences[:half], language) + _translate_all(llm_call, sentences[half:], language)


def translate_script(llm_call, script: str, language: str, done: dict | None = None) -> list[dict[str, str]]:
    """[{"source": English sentence, "text": translated sentence}, ...]
    done keeps finished parts, so a translation that was interrupted goes on where it stopped."""
    source = split_sentences(script)
    bodies = [_EXAMPLE.sub("", sentence) for sentence in source]
    translated: list[str] = []
    for start in range(0, len(bodies), GROUP_SIZE):
        part = bodies[start:start + GROUP_SIZE]
        key = (language, PROMPT_VERSIONS[language], tuple(part))
        texts = done.get(key) if done is not None else None
        if texts is None:
            texts = _translate_all(llm_call, part, language)
            if done is not None:
                done[key] = texts
        translated += texts
    result = []
    for sentence, text in zip(source, translated):
        example = _EXAMPLE.match(sentence)
        prefix = f"{LANGUAGES[language][3]} {example.group(1)}. " if example else ""
        result.append({"source": sentence, "text": prefix + text})
    return result

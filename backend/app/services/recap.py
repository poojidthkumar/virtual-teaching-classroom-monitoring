"""One-minute recap: the most important lines of an approved lesson, in their order.

Only lines the teacher approved are used, so the recap needs no AI and no new
approval, and it works in every language of the lesson.
"""
import re
from collections import Counter

RECAP_SECONDS = 60
CHARS_PER_SECOND = 14        # the same speaking speed as in player.js
PAUSE_SECONDS = 0.5
COMMON = set("about after also because before between could does each every from have into just like make many more most "
             "only other over same some such than that their them then there these they this those through today when "
             "where which while will with would your lesson example".split())


def _words(text: str) -> list[str]:
    return [w for w in re.findall(r"[a-z0-9+#]{3,}", text.lower()) if w not in COMMON]


def recap_lines(lines: list[dict[str, str]]) -> list[int]:
    """Numbers of the lines to speak again, together about one minute."""
    body = [i for i, line in enumerate(lines) if line["kind"] in ("teach", "example")]
    if not body:
        return []
    count = Counter(w for i in body for w in set(_words(lines[i]["source"])))
    title = {w for line in lines if line["kind"] == "topic" for w in _words(line["source"])}

    def value(i: int) -> float:
        words = set(_words(lines[i]["source"]))
        score = sum(count[w] + (2 if w in title else 0) for w in words) / (len(words) + 3)
        return score + (2 if i == body[0] else 0) - (0.5 if lines[i]["kind"] == "example" else 0)

    left = float(RECAP_SECONDS)
    chosen = []
    topic = next((i for i, line in enumerate(lines) if line["kind"] == "topic"), None)
    for i in ([topic] if topic is not None else []) + sorted(body, key=value, reverse=True):
        seconds = len(lines[i]["source"]) / CHARS_PER_SECOND + PAUSE_SECONDS
        if seconds <= left:
            chosen.append(i)
            left -= seconds
    return sorted(chosen)

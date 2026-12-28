"""Good manners in the virtual class: rude words, and what the teacher says then (M2-N07).

Rude messages are never stored or written to the log. The list finds the clear cases without the AI;
in longer messages the AI decides, because a student can also report what somebody else said.
"""
import re
import unicodedata
from functools import lru_cache
from pathlib import Path

WORDS_FILE = Path(__file__).with_name("rude_words.txt")
SHORT_MESSAGE = 8           # words
_LOOKS_LIKE = str.maketrans({"@": "a", "$": "s", "0": "o", "1": "i", "3": "e"})
_HIDDEN = re.compile(r"(?<!\S)[a-z]\*{2,}[a-z]*", re.IGNORECASE)       # Chrome writes rude words as f***

# { name: { language: text } }, spoken by the teacher. "en" also chooses the picture and the gesture.
INSTRUCTIONS = {
    "interrupted": {
        "en": "One minute. I can hear someone speaking. If you have a doubt, tell me now. Next time, please raise your hand first.",
        "ta": "ஒரு நிமிஷம். யாரோ பேசுறது கேக்குது. Doubt இருந்தா, இப்போ சொல்லுங்க. அடுத்த தடவை முதல்ல கை தூக்குங்க.",
        "te": "ఒక్క నిమిషం. ఎవరో మాట్లాడుతున్నారు. Doubt ఉంటే, ఇప్పుడు చెప్పండి. వచ్చేసారి ముందు చెయ్యి ఎత్తండి.",
    },
    "continue": {
        "en": "Okay, there is no doubt now. Please listen quietly. Let us continue the lesson.",
        "ta": "சரி, இப்போ doubt எதுவும் இல்ல. அமைதியா கவனிங்க. Lesson-அ தொடரலாம்.",
        "te": "సరే, ఇప్పుడు doubt ఏమీ లేదు. నిశ్శబ్దంగా వినండి. పాఠం కొనసాగిద్దాం.",
    },
    "respect1": {
        "en": "Please use good words in our class. I am here to help you. Ask your doubt politely, and I will explain it. If someone is troubling you, please tell your class teacher.",
        "ta": "நம்ம class-ல நல்ல வார்த்தை மட்டும் பேசுங்க. உங்களுக்கு உதவத்தான் நான் இருக்கேன். மரியாதையா கேளுங்க, நான் சொல்லித் தர்றேன். யாராவது உங்களுக்குத் தொந்தரவு குடுத்தா, உங்க class teacher கிட்ட சொல்லுங்க.",
        "te": "మన తరగతిలో మంచి మాటలు మాత్రమే మాట్లాడండి. మీకు సహాయం చేయడానికే నేను ఉన్నాను. మర్యాదగా అడగండి, నేను వివరిస్తాను. ఎవరైనా మిమ్మల్ని ఇబ్బంది పెడితే, మీ class teacher కి చెప్పండి.",
    },
    "respect2": {
        "en": "This is the second reminder. In our class we respect everyone. Please think for a moment, and ask again with kind words.",
        "ta": "இது ரெண்டாவது தடவை சொல்றேன். நம்ம class-ல எல்லாருக்கும் மரியாதை குடுக்கணும். ஒரு நிமிஷம் யோசிங்க, அப்புறம் நல்ல வார்த்தைல கேளுங்க.",
        "te": "ఇది రెండోసారి చెప్తున్నాను. మన తరగతిలో అందరినీ గౌరవించాలి. ఒక్క నిమిషం ఆలోచించండి, తర్వాత మంచి మాటలతో అడగండి.",
    },
    "respect3": {
        "en": "We stop the questions for two minutes. Please listen to the lesson now. After that you can ask again politely.",
        "ta": "ரெண்டு நிமிஷத்துக்கு கேள்விகள நிறுத்தி வைக்கிறேன். இப்போ lesson-அ கவனிங்க. அதுக்கு அப்புறம் மரியாதையா கேக்கலாம்.",
        "te": "రెండు నిమిషాలు ప్రశ్నలు ఆపుతున్నాను. ఇప్పుడు పాఠం వినండి. ఆ తర్వాత మర్యాదగా అడగవచ్చు.",
    },
}


@lru_cache
def _patterns() -> re.Pattern:
    entries = [line.strip() for line in WORDS_FILE.read_text(encoding="utf-8").splitlines()]
    parts = []
    for entry in entries:
        if entry and not entry.startswith("#"):
            word = re.escape(entry.rstrip("*")).replace(r"\ ", " ")
            parts.append(word + (r"\S*" if entry.endswith("*") else r"(?!\S)"))
    return re.compile(r"(?<!\S)(?:" + "|".join(parts) + ")")


def _plain(text: str) -> str:
    """Small letters without punctuation; f.u.c.k and f u c k become one word."""
    text = unicodedata.normalize("NFC", text.lower()).translate(_LOOKS_LIKE)
    text = "".join(c if unicodedata.category(c)[0] in "LM" else "" if c in ".*_-'" else " " for c in text)
    text = re.sub(r"(?<!\S)[a-z](?: [a-z]){3,}(?!\S)", lambda m: m.group().replace(" ", ""), text)
    return " ".join(text.split())


def has_rude_word(text: str) -> bool:
    plain = _plain(text)
    return bool(_HIDDEN.search(text) or _patterns().search(plain) or _patterns().search(re.sub(r"([a-z])\1{2,}", r"\1", plain)))


def is_clearly_rude(text: str) -> bool:
    """A short message with a rude word. Longer ones are judged by the AI."""
    return len(text.split()) <= SHORT_MESSAGE and has_rude_word(text)

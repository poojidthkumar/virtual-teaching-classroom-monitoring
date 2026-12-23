"""Lines the virtual teacher speaks for an approved lesson.

The lesson itself is the approved script. Around it are a few fixed classroom
phrases (greeting, link to the examples, doubt check, closing). They hold no
lesson content, so they need no approval, and they are written by hand in every
language, so only the script itself is translated by the AI.
"""
import hashlib
import json
import logging
import re
from concurrent.futures import ThreadPoolExecutor

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.db.session import SessionLocal
from app.models.lesson import Lesson, LessonTranslation
from app.services.lesson_content import read_content
from app.services.spoken_script import build_spoken_script
from app.services.translation import LANGUAGES, PROMPT_VERSIONS, split_sentences, translate_script

logger = logging.getLogger("app.translation")

PHRASES = {
    "greet": {
        "en": "Hello everyone! Welcome to the class.",
        "ta": "எல்லாருக்கும் வணக்கம்! வாங்க, class ஆரம்பிக்கலாம்.",
        "te": "అందరికీ నమస్కారం! తరగతికి స్వాగతం.",
    },
    "listen": {
        "en": "Listen carefully, I will explain it step by step.",
        "ta": "நல்லா கவனிங்க, நான் ஒவ்வொண்ணா சொல்றேன்.",
        "te": "జాగ్రత్తగా వినండి, నేను ఒక్కొక్కటిగా వివరిస్తాను.",
    },
    "link": {
        "en": "Now, let us understand this with an example from daily life.",
        "ta": "இப்போ, நம்ம daily life-ல இருந்து ஒரு உதாரணம் பாக்கலாம்.",
        "te": "ఇప్పుడు, రోజువారీ జీవితం నుండి ఒక ఉదాహరణతో దీన్ని అర్థం చేసుకుందాం.",
    },
    "check": {
        "en": "Did you understand? If you have a doubt, press Ask a Doubt.",
        "ta": "புரிஞ்சுதா? ஏதாவது சந்தேகம் இருந்தா, Ask a Doubt button-அ அழுத்துங்க.",
        "te": "మీకు అర్థమైందా? సందేహం ఉంటే, Ask a Doubt బటన్ నొక్కండి.",
    },
    "close": {
        "en": "Well done! Now try the activities and questions below the video.",
        "ta": "ரொம்ப நல்லது! இப்போ video-க்கு கீழ இருக்குற activities, questions எல்லாம் செஞ்சு பாருங்க.",
        "te": "చాలా బాగుంది! ఇప్పుడు వీడియో కింద ఉన్న కార్యకలాపాలు, ప్రశ్నలు ప్రయత్నించండి.",
    },
}


def lesson_script(lesson: Lesson) -> str:
    content = read_content(lesson)
    script = content.spoken_script.strip()
    if not script:
        return " ".join([content.explanation] + [f"Example {i}. {e}" for i, e in enumerate(content.examples, 1)])
    # Older scripts lost symbols such as # and *. When only symbols differ from the
    # lesson, the script is built again with them; a script the teacher changed is kept.
    title = re.match(r"Today's lesson is (.+?)\. ", script)
    if title:
        full = build_spoken_script({"title": title[1], "explanation": content.explanation, "examples": content.examples})
        if re.sub(r"\W", "", full) == re.sub(r"\W", "", script):
            return full
    return script


def teaching_lines(lesson: Lesson, language: str = "en", translated: list[dict] | None = None) -> list[dict[str, str]]:
    """[{"kind", "source" (English), "text"}, ...] in speaking order."""
    script = translated or [{"source": s, "text": s} for s in split_sentences(lesson_script(lesson))]
    if not script:
        return []

    def phrase(kind: str) -> dict[str, str]:
        return {"kind": kind, "source": PHRASES[kind]["en"], "text": PHRASES[kind][language]}

    lines, linked = [phrase("greet")], False
    for i, sentence in enumerate(script):
        is_example = sentence["source"].lower().startswith("example ")
        if is_example and not linked:
            lines.append(phrase("link"))
            linked = True
        is_topic = i == 0 and sentence["source"].startswith("Today's lesson is")
        lines.append({"kind": "topic" if is_topic else "example" if is_example else "teach", **sentence})
        if is_topic and len(script) > 1 and not script[1]["source"].endswith("?"):
            lines.append(phrase("listen"))
    lines.append(phrase("check"))
    content = read_content(lesson)
    if content.activities or content.quiz:
        lines.append(phrase("close"))
    return lines


def _find(db: Session, lesson: Lesson, language: str) -> tuple[LessonTranslation | None, str]:
    source_hash = hashlib.sha256(f"{PROMPT_VERSIONS[language]}|{lesson_script(lesson)}".encode()).hexdigest()
    saved = db.scalar(select(LessonTranslation).where(
        LessonTranslation.lesson_id == lesson.id, LessonTranslation.language == language))
    return saved, source_hash


def stored_translation(db: Session, lesson: Lesson, language: str) -> list[dict[str, str]] | None:
    saved, source_hash = _find(db, lesson, language)
    return json.loads(saved.sentences) if saved is not None and saved.source_hash == source_hash else None


def get_translation(db: Session, lesson: Lesson, language: str, llm_call) -> list[dict[str, str]]:
    """Translated script sentences: the stored ones, or new ones from the LLM."""
    saved, source_hash = _find(db, lesson, language)
    if saved is None or saved.source_hash != source_hash:
        sentences = json.dumps(translate_script(llm_call, lesson_script(lesson), language), ensure_ascii=False)
        if saved is None:
            saved = LessonTranslation(lesson_id=lesson.id, language=language)
            db.add(saved)
        saved.source_hash, saved.sentences = source_hash, sentences
        try:
            db.commit()
        except IntegrityError:          # made at the same time by another request
            db.rollback()
            saved, _ = _find(db, lesson, language)
    return json.loads(saved.sentences)


def prepare_translations(lesson_id: int, llm_call) -> None:
    """Translate a lesson into every language, so students can switch at once."""
    for language in LANGUAGES:
        try:
            with SessionLocal() as db:
                lesson = db.get(Lesson, lesson_id)
                if lesson is not None:
                    get_translation(db, lesson, language, llm_call)
        except (ValueError, RuntimeError, OSError) as exc:
            # Not fatal: the first student who asks for the language starts it again.
            logger.warning("Lesson %s: %s translation not prepared: %s", lesson_id, language, exc)


# One worker: approving many lessons must not flood the LLM's request limit.
_queue = ThreadPoolExecutor(max_workers=1, thread_name_prefix="translation")


def queue_translations(lesson_id: int, llm_call) -> None:
    if get_settings().llm_api_key:
        _queue.submit(prepare_translations, lesson_id, llm_call)

"""Make the teacher's voice for every approved lesson and store it in media/speech.

For a demo with weak internet, or a server that the voice service refuses: run this
beforehand (and copy the folder to the server, if it is another computer). It then finds
every sentence in the store and does not need the voice service.

Run from the backend folder:
    python -m app.scripts.prepare_voices                       (all languages, both voices)
    python -m app.scripts.prepare_voices --languages en ta --voices female

It can be stopped and started again: stored sentences are skipped.
"""
import argparse
import sys
import time

from sqlalchemy import select

from app.core.config import get_settings
from app.db.session import SessionLocal
from app.models.lesson import LESSON_APPROVED, Lesson, LessonApproval
from app.services.llm_client import call_llm
from app.services.speech import VOICES, SpeechUnavailable, is_stored, speak, synthesize
from app.services.teaching import get_translation, teaching_lines

MAX_FAILURES = 5              # in a row: the service or the network is down


def approved_lessons(db) -> list[Lesson]:
    return list(db.scalars(select(Lesson).join(LessonApproval, LessonApproval.lesson_id == Lesson.id)
                           .where(LessonApproval.status == LESSON_APPROVED).order_by(Lesson.id)))


def prepare(db, languages, voices, synth=synthesize, llm_call=call_llm, pause=time.sleep) -> tuple[int, int]:
    """(new sentences, failed sentences)"""
    made = failed = in_a_row = 0
    lessons = approved_lessons(db)
    for number, lesson in enumerate(lessons, 1):
        for language in languages:
            try:
                translated = None if language == "en" else get_translation(db, lesson, language, llm_call)
            except (ValueError, RuntimeError, OSError) as exc:
                print(f"  {lesson.lesson_title}: no {language} translation ({exc})")
                failed += 1
                continue
            for line in teaching_lines(lesson, language, translated):
                for voice in voices:
                    if is_stored(line["text"], language, voice):
                        continue
                    try:
                        speak(line["text"], language, voice, synth)
                        made, in_a_row = made + 1, 0
                        pause(0.3)
                    except SpeechUnavailable as exc:
                        failed, in_a_row = failed + 1, in_a_row + 1
                        if in_a_row >= MAX_FAILURES:
                            raise SystemExit(f"Stopped after {MAX_FAILURES} failures in a row: {exc}. Run it again later.") from exc
                        pause(5)
        print(f"{number} of {len(lessons)}  {lesson.lesson_title}")
    return made, failed


def main() -> int:
    parser = argparse.ArgumentParser(description="Store the teacher's voice for all approved lessons")
    parser.add_argument("--languages", nargs="+", choices=list(VOICES), default=list(VOICES))
    parser.add_argument("--voices", nargs="+", choices=["male", "female"], default=["male", "female"])
    args = parser.parse_args()
    with SessionLocal() as db:
        made, failed = prepare(db, args.languages, args.voices)
    print(f"New sentences: {made}. Failed: {failed}. Folder: {get_settings().speech_dir}")
    if failed:
        print("Run it again to try the failed ones.")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())

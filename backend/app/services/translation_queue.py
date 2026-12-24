"""Makes the Tamil and Telugu lessons, one after the other, until all of them are ready.

Approving a lesson puts it into the queue, a student who asks for a language moves the
lesson to the front, and a restarted server puts in everything that is still missing.
When the AI limit is reached the queue waits and goes on; nothing is lost.
"""
import heapq
import logging
import threading
import time

from sqlalchemy import select

from app.core.config import get_settings
from app.db.session import SessionLocal
from app.models.lesson import LESSON_APPROVED, Lesson, LessonApproval, Topic
from app.services.llm_client import LLMAuthError, LLMBusyError, minutes
from app.services.teaching import get_translation, stored_translation
from app.services.translation import LANGUAGES

logger = logging.getLogger("app.translation")

STUDENT, APPROVED, MISSING = 0, 1, 2      # who is served first
MAX_FAILURES = 3
MAX_REST_SECONDS = 600.0                  # look again after ten minutes at the latest
NETWORK_REST_SECONDS = 30.0
MAX_PARTS = 200


class TranslationQueue:
    def __init__(self, rest=None):
        self._changed = threading.Condition()
        self._heap: list[tuple[int, int, tuple[int, str]]] = []
        self._waiting: dict[tuple[int, str], tuple[int, object]] = {}      # key -> (priority, llm_call)
        self._failures: dict[tuple[int, str], int] = {}
        self._failed: dict[tuple[int, str], tuple[int, str]] = {}           # key -> (HTTP status, reason)
        self._working: tuple[int, str] | None = None
        self._number = 0
        self._rest_until = 0.0
        self._why = ""
        self._parts: dict = {}
        self._thread: threading.Thread | None = None
        self._rest = rest

    def submit(self, lesson_id: int, language: str, llm_call, priority: int = APPROVED) -> None:
        key = (lesson_id, language)
        with self._changed:
            if priority == STUDENT:                 # asked for again: forget old failures
                self._failed.pop(key, None)
                self._failures.pop(key, None)
            if key == self._working or key in self._failed:
                return
            known = self._waiting.get(key)
            if known is not None and known[0] <= priority:
                return
            self._put(key, llm_call, priority)
            if self._thread is None or not self._thread.is_alive():
                self._thread = threading.Thread(target=self._run, name="translation", daemon=True)
                self._thread.start()
            self._changed.notify_all()

    def _put(self, key, llm_call, priority: int) -> None:
        self._number += 1
        self._waiting[key] = (priority, llm_call)
        heapq.heappush(self._heap, (priority, self._number, key))

    def wait(self, lesson_id: int, language: str, seconds: float) -> None:
        """Until the lesson has left the queue, or the time is over."""
        key = (lesson_id, language)
        with self._changed:
            self._changed.wait_for(lambda: key not in self._waiting and key != self._working
                                   or self._rest_until > time.monotonic(), seconds)

    def failure(self, lesson_id: int, language: str) -> tuple[int, str] | None:
        with self._changed:
            return self._failed.get((lesson_id, language))

    def reset(self) -> None:
        """Forget everything (for the tests)."""
        with self._changed:
            self._heap.clear()
            for store in (self._waiting, self._failures, self._failed, self._parts):
                store.clear()
            self._rest_until = 0.0
            self._changed.notify_all()

    def message(self, lesson_id: int | None = None, language: str = "") -> str:
        """What a person sees while a lesson is not ready."""
        with self._changed:
            rest = self._rest_until - time.monotonic()
            if rest > 0:
                return f"{self._why} It goes on in about {minutes(rest)}."
            name = LANGUAGES[language][0] if language else ""
            before = sum(1 for priority, _, key in self._heap
                         if key in self._waiting and self._waiting[key][0] == priority and priority == STUDENT) - 1
        if lesson_id is None:
            return ""
        return f"The {name} lesson is being prepared." + (f" {before} before it." if before > 0 else "")

    def waiting(self, lesson_ids: set[int]) -> int:
        with self._changed:
            keys = [*self._waiting, *([self._working] if self._working else [])]
            return sum(1 for lesson_id, _ in keys if lesson_id in lesson_ids)

    def _next(self):
        with self._changed:
            while True:
                rest = self._rest_until - time.monotonic()
                if rest > 0:
                    self._changed.wait(rest)
                    continue
                while self._heap:
                    priority, _, key = heapq.heappop(self._heap)
                    entry = self._waiting.get(key)
                    if entry is not None and entry[0] == priority:
                        del self._waiting[key]
                        self._working = key
                        return key, entry
                self._changed.wait()

    def _run(self) -> None:
        while True:
            key, (priority, llm_call) = self._next()
            again, rest, failed = None, 0.0, None
            try:
                self.translate(*key, llm_call)
            except LLMAuthError as exc:
                failed = (503, str(exc))
            except LLMBusyError as exc:
                again, rest = priority, min(exc.wait, MAX_REST_SECONDS)
                self._why = "The free AI limit is reached."
                logger.warning("Translation of lesson %s (%s) waits %.0f s: %s", *key, rest, exc)
            except OSError as exc:
                again, rest = priority, NETWORK_REST_SECONDS
                self._why = "The AI service cannot be reached."
                logger.warning("Translation of lesson %s (%s): no connection: %s", *key, exc)
            except Exception as exc:  # one bad lesson must not stop the queue
                self._failures[key] = self._failures.get(key, 0) + 1
                logger.warning("Translation of lesson %s (%s) failed: %s", *key, exc)
                if self._failures[key] < MAX_FAILURES:
                    again = MISSING             # after the others
                else:
                    failed = (502, "The AI did not give a usable translation. Please try again")
            with self._changed:
                self._working = None
                if failed:
                    self._failed[key] = failed
                elif again is not None and key not in self._waiting:
                    self._put(key, llm_call, again)
                if rest:
                    self._rest_until = time.monotonic() + (self._rest(rest) if self._rest else rest)
                self._changed.notify_all()

    def translate(self, lesson_id: int, language: str, llm_call) -> None:
        while len(self._parts) > MAX_PARTS:
            self._parts.pop(next(iter(self._parts)))
        with SessionLocal() as db:
            lesson = db.get(Lesson, lesson_id)
            if lesson is not None:
                get_translation(db, lesson, language, llm_call, self._parts)


translations = TranslationQueue()


def queue_translations(lesson_id: int, llm_call) -> None:
    if get_settings().llm_api_key:
        for language in LANGUAGES:
            translations.submit(lesson_id, language, llm_call)


def approved_lessons(db, course_id: int | None = None) -> list[Lesson]:
    """Newest course first, each course in its own order."""
    query = (select(Lesson).join(Topic, Topic.id == Lesson.topic_id)
             .join(LessonApproval, LessonApproval.lesson_id == Lesson.id)
             .where(LessonApproval.status == LESSON_APPROVED).order_by(Topic.course_id.desc(), Topic.id))
    return list(db.scalars(query if course_id is None else query.where(Topic.course_id == course_id)))


def queue_missing_translations(llm_call) -> int:
    """At startup: everything a stopped server, or an AI limit, left undone."""
    if not get_settings().llm_api_key:
        return 0
    with SessionLocal() as db:
        missing = [(lesson.id, language) for lesson in approved_lessons(db) for language in LANGUAGES
                   if stored_translation(db, lesson, language) is None]
    for lesson_id, language in missing:
        translations.submit(lesson_id, language, llm_call, MISSING)
    return len(missing)

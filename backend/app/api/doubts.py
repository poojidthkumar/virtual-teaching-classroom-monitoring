"""Doubts of students: ask the AI, and hear the answer (M2-G07, M2-N07)."""
import base64
import logging
from datetime import datetime, timedelta, timezone
from typing import Literal

import requests
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field, field_validator
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.api.monitoring import SILENT
from app.api.student_learning import _available_lesson, get_speech_service
from app.core.deps import AUTH_RESPONSES, get_current_user, require_roles
from app.core.roles import ROLE_STUDENT
from app.db.session import get_db
from app.models.course import Course
from app.models.monitoring import ClassroomSession, Question
from app.models.user import User
from app.schemas.student import SentenceSpeech
from app.services.doubts import NotRespectful, answer_doubt, ask_llm, build_messages, language_of
from app.services.llm_client import LLMAuthError, LLMBusyError, minutes
from app.services.manners import INSTRUCTIONS, has_rude_word, is_clearly_rude
from app.services.speech import SpeechUnavailable, speak
from app.services.translation import split_sentences

logger = logging.getLogger("app.doubts")

router = APIRouter(prefix="/api/doubt", tags=["doubts"], dependencies=[Depends(require_roles(ROLE_STUDENT))], responses=AUTH_RESPONSES)

MAX_PER_MINUTE = 10         # of one student, against a stuck key; there is no other limit on doubts
SAVED = "Your doubt is saved for your teacher."


class DoubtIn(BaseModel):
    lesson_id: int
    question: str = Field(max_length=500)
    language: Literal["en", "ta", "te"] = "en"
    sentence: str = Field(default="", max_length=600)      # where the lesson was stopped
    previous_id: int | None = None                           # the own doubt this one follows

    @field_validator("question", "sentence")
    @classmethod
    def one_line(cls, value: str) -> str:
        return " ".join(value.split())

    @field_validator("question")
    @classmethod
    def not_empty(cls, value: str) -> str:
        if len(value) < 3:
            raise ValueError("Write your doubt in at least 3 characters")
        return value


class TextIn(BaseModel):
    text: str = Field(max_length=500)


class TextOut(BaseModel):
    respectful: bool


class InstructionPart(BaseModel):
    text: str
    meaning: str                # in English
    speech: SentenceSpeech | None       # None: the voice service is not available


class DoubtOut(BaseModel):
    respectful: bool = True     # False: nothing was stored or answered, the teacher asks for good words
    id: int | None
    question: str
    answer: str
    language: str
    sentences: list[str]        # the parts for the voice
    meanings: list[str]         # the same parts in English, for the board picture and the gesture


def get_doubt_llm():
    """The AI function (tests replace it with a fake)."""
    return ask_llm


def _running_session(db: Session, course_id: int) -> int | None:
    """The monitored class of this course that is running now, so the doubt appears in its report."""
    return db.scalar(select(ClassroomSession.id).where(
        ClassroomSession.course_id == course_id, ClassroomSession.ended_at.is_(None),
        ClassroomSession.last_seen_at >= datetime.now(timezone.utc) - SILENT).order_by(ClassroomSession.id.desc()).limit(1))


@router.post("/ask", response_model=DoubtOut, status_code=201,
             responses={404: {"description": "Lesson not available"}, 429: {"description": "Too many doubts in one minute"},
                        502: {"description": "The AI gave no usable answer"}, 503: {"description": "The AI is busy, not reachable or not set up"}})
def ask_doubt(payload: DoubtIn, current_user: User = Depends(get_current_user), db: Session = Depends(get_db), llm_call=Depends(get_doubt_llm)):
    """Ask about an approved lesson. The doubt is stored first, so the teacher sees it even without an answer."""
    lesson, topic = _available_lesson(db, payload.lesson_id, current_user.id)
    not_respectful = DoubtOut(respectful=False, id=None, question="", answer="", language=payload.language, sentences=[], meanings=[])
    if is_clearly_rude(payload.question):
        return not_respectful
    now = datetime.now(timezone.utc)
    if db.scalar(select(func.count(Question.id)).where(Question.student_id == current_user.id,
                                                       Question.asked_at > now - timedelta(minutes=1))) >= MAX_PER_MINUTE:
        raise HTTPException(429, "That was very fast. Please wait a moment, then ask your next doubt")
    before = None
    if payload.previous_id is not None:
        last = db.get(Question, payload.previous_id)
        if last and last.student_id == current_user.id and last.lesson_id == lesson.id and last.answer_text:
            before = (last.question_text, last.answer_text)
    # The same doubt again after a problem: one line in the report, not many
    doubt = db.scalar(select(Question).where(Question.student_id == current_user.id, Question.lesson_id == lesson.id, Question.answer_text.is_(None),
                                             Question.question_text == payload.question, Question.asked_at > now - timedelta(hours=1)).limit(1))
    doubt = doubt or Question(lesson_id=lesson.id, student_id=current_user.id, session_id=_running_session(db, topic.course_id),
                     question_text=payload.question, asked_at=now)
    messages = build_messages(db.get(Course, topic.course_id).course_name, topic, lesson, payload.question, payload.language,
                              payload.sentence, before)
    db.add(doubt)
    db.commit()             # also gives the connection back while the AI writes
    try:
        answer = answer_doubt(llm_call, messages, payload.question, payload.language)
    except NotRespectful:
        db.delete(doubt)
        db.commit()
        return not_respectful
    except LLMBusyError as exc:
        raise HTTPException(503, f"The AI teacher is busy. Try again in about {minutes(exc.wait)}. {SAVED}") from exc
    except LLMAuthError as exc:
        logger.error("Doubt %s: %s", doubt.id, exc)
        raise HTTPException(503, f"The AI teacher is not set up on this server. {SAVED}") from exc
    except requests.RequestException as exc:
        logger.warning("Doubt %s: %s", doubt.id, type(exc).__name__)
        raise HTTPException(503, f"The AI teacher cannot be reached. Check the internet connection. {SAVED}") from exc
    except (ValueError, RuntimeError) as exc:
        logger.warning("Doubt %s: %s", doubt.id, exc)
        raise HTTPException(502, f"The AI teacher could not answer this doubt. Try other words. {SAVED}") from exc
    doubt.answer_text = answer.text
    db.commit()
    return DoubtOut(id=doubt.id, question=answer.question, answer=answer.text, language=language_of(answer.text),
                    sentences=answer.sentences, meanings=answer.meanings)


@router.post("/check", response_model=TextOut)
def check_words(payload: TextIn):
    """Were good words used? For speech heard in the class. The text is not stored and not sent to the AI."""
    return TextOut(respectful=not has_rude_word(payload.text))


@router.get("/say/{name}", response_model=list[InstructionPart], responses={404: {"description": "No such instruction"}})
def say_instruction(name: str, language: Literal["en", "ta", "te"] = "en", voice: Literal["male", "female"] = "male", synth=Depends(get_speech_service)):
    """A fixed instruction of the teacher, such as "please raise your hand first"."""
    if name not in INSTRUCTIONS:
        raise HTTPException(404, "Instruction not found")
    parts = []
    for text, meaning in zip(split_sentences(INSTRUCTIONS[name][language]), split_sentences(INSTRUCTIONS[name]["en"])):
        try:
            audio, marks = speak(text, language, voice, synth)
            speech = SentenceSpeech(audio=base64.b64encode(audio).decode(), marks=marks)
        except SpeechUnavailable:
            speech = None
        parts.append(InstructionPart(text=text, meaning=meaning, speech=speech))
    return parts


@router.get("/{doubt_id}/speech/{index}", response_model=SentenceSpeech,
            responses={404: {"description": "Not your doubt, or no such sentence"}, 503: {"description": "The voice service is not available"}})
def answer_speech(doubt_id: int, index: int, voice: Literal["male", "female"] = "male", current_user: User = Depends(get_current_user),
                  db: Session = Depends(get_db), synth=Depends(get_speech_service)):
    """One sentence of the answer in the voice of the teacher."""
    doubt = db.get(Question, doubt_id)
    if doubt is None or doubt.student_id != current_user.id or not doubt.answer_text:
        raise HTTPException(404, "Answer not found")
    sentences = split_sentences(doubt.answer_text)
    if not 0 <= index < len(sentences):
        raise HTTPException(404, "Sentence not found")
    try:
        audio, marks = speak(sentences[index], language_of(doubt.answer_text), voice, synth)
    except SpeechUnavailable as exc:
        raise HTTPException(503, str(exc)) from exc
    return SentenceSpeech(audio=base64.b64encode(audio).decode(), marks=marks)

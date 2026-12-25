"""Data for pages that are open to everybody: the introduction of the hologram teacher and course covers."""
import base64
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse

from app.api.student_learning import get_speech_service
from app.schemas.classroom import IntroLine, IntroOut
from app.schemas.student import SentenceSpeech
from app.services.covers import NAME, folder
from app.services.intro import INTRO
from app.services.speech import SpeechUnavailable, speak

router = APIRouter(prefix="/api/public", tags=["public"])

Role = Literal["student", "teacher"]
Language = Literal["en", "ta", "te"]


@router.get("/intro/{role}", response_model=IntroOut)
def intro(role: Role, language: Language = "en"):
    title, lines = INTRO[role][language]
    return IntroOut(title=title, lines=[IntroLine(label=label, text=text) for label, text in lines])


@router.get("/intro/{role}/speech/{index}", response_model=SentenceSpeech,
            responses={404: {"description": "No such line"}, 503: {"description": "The voice service is not available"}})
def intro_speech(role: Role, index: int, language: Language = "en", synth=Depends(get_speech_service)):
    """One of the fixed lines, never a text sent by the visitor. Stored after the first use."""
    lines = INTRO[role][language][1]
    if not 0 <= index < len(lines):
        raise HTTPException(404, "Line not found")
    try:
        audio, marks = speak(lines[index][1], language, "female", synth)
    except SpeechUnavailable as exc:
        raise HTTPException(503, str(exc)) from exc
    return SentenceSpeech(audio=base64.b64encode(audio).decode(), marks=marks)


@router.get("/covers/{name}", response_class=FileResponse, responses={404: {"description": "Picture not found"}})
def cover(name: str):
    path = folder() / name
    if not NAME.fullmatch(name) or not path.is_file():
        raise HTTPException(404, "Picture not found")
    return FileResponse(path)

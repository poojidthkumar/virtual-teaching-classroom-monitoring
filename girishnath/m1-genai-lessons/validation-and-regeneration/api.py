"""
M1-G06: Regenerate endpoint.
POST /regenerate re-creates the lesson plan for ONE topic.
Run from this folder: uvicorn api:app --reload
Needs LLM_URL, LLM_API_KEY, LLM_MODEL in .env (same as tests/test_llm.py).
"""
import os
import requests
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from regenerate import regenerate_topic

load_dotenv()
app = FastAPI()


def call_llm(messages):
    r = requests.post(
        os.getenv("LLM_URL"),
        headers={"Authorization": f"Bearer {os.getenv('LLM_API_KEY')}"},
        json={"model": os.getenv("LLM_MODEL"), "messages": messages, "temperature": 0.7},
        timeout=60,
    )
    r.raise_for_status()
    return r.json()["choices"][0]["message"]["content"]


class RegenRequest(BaseModel):
    topic: str
    objectives: list[str]
    previous_explanation: str | None = None


@app.post("/regenerate")
def regenerate(req: RegenRequest):
    previous = {"explanation": req.previous_explanation} if req.previous_explanation else None
    try:
        return regenerate_topic(call_llm, req.topic, req.objectives, previous)
    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e))
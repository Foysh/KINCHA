"""FastAPI backend for the KINCHA assistant."""

from __future__ import annotations

import logging
import os
from typing import Literal

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field, field_validator

from backend.agent import run_agent
from backend.config import get_model_configuration_error

ROOT = os.path.dirname(os.path.dirname(__file__))
load_dotenv(os.path.join(ROOT, ".env"))

logger = logging.getLogger("kincha.api")

app = FastAPI(
    title="KINCHA Assistant",
    description="Универсальный AI-ассистент с ReAct-инструментами",
    version="1.3.0",
)
CORS_ORIGINS = [
    origin.strip().rstrip("/")
    for origin in os.getenv(
        "CORS_ORIGINS",
        "http://localhost:5173,http://127.0.0.1:5173",
    ).split(",")
    if origin.strip()
]
app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_credentials=False,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["Content-Type", "Authorization"],
)


class HistoryItem(BaseModel):
    role: Literal["user", "assistant"]
    content: str = Field(min_length=1, max_length=12000)

    @field_validator("content")
    @classmethod
    def strip_content(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Сообщение в истории не должно быть пустым.")
        return value


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=4000)
    history: list[HistoryItem] = Field(default_factory=list, max_length=20)

    @field_validator("message")
    @classmethod
    def strip_message(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Сообщение не должно быть пустым.")
        return value


@app.get("/api/health")
def health() -> dict[str, object]:
    """Report API availability and whether the model key is configured."""
    configuration_error = get_model_configuration_error()
    return {
        "status": "ok",
        "service": "KINCHA Assistant",
        "model_configured": configuration_error is None,
    }


@app.post("/api/chat")
def chat(request: ChatRequest) -> dict:
    configuration_error = get_model_configuration_error()
    if configuration_error:
        raise HTTPException(status_code=503, detail=configuration_error)

    try:
        history = [item.model_dump() for item in request.history]
        return run_agent(history, request.message)
    except Exception as exc:  # noqa: BLE001
        # Keep stack traces in server logs, not in responses sent to the browser.
        logger.exception("Unhandled error while processing a KINCHA chat request")
        raise HTTPException(
            status_code=502,
            detail="Не удалось обработать запрос. Проверь соединение с моделью и доступность внешних сервисов.",
        ) from exc

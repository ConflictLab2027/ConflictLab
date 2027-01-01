"""Local model generation API."""

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from backend.config import settings
from backend.slm.client import OllamaClient, SLMError
from backend.slm.service import SLMService

router = APIRouter(prefix="/api/slm", tags=["SLM"])

class GenerationRequest(BaseModel):
    task: str = Field(min_length=1, max_length=12000)
    model: str | None = Field(default=None, max_length=200)
    temperature: float | None = Field(default=None, ge=0, le=1)
    num_ctx: int | None = Field(default=None, ge=1024, le=8192)
    num_predict: int | None = Field(default=None, ge=64, le=2048)

@router.get("/models")
def list_models():
    try:
        return {
            "models": OllamaClient().list_models(),
            "configured_model": settings.model_name,
        }
    except SLMError as exc:
        raise HTTPException(503, detail=str(exc)) from exc

@router.post("/generate")
def generate_code(request: GenerationRequest):
    try:
        return SLMService().generate_code(**request.model_dump())
    except SLMError as exc:
        message = str(exc)
        status = 409 if message == "Model is busy" else 502
        if message.startswith(("Invalid", "Requested model")):
            status = 400
        raise HTTPException(status, detail=message) from exc


@router.get("/health")
def slm_health():
    try:
        models = OllamaClient().list_models()
        return {
            "connected": True,
            "models": models,
            "configured_model": settings.model_name,
            "model_available": settings.model_name in models,
        }
    except SLMError:
        return {
            "connected": False,
            "models": [],
            "configured_model": settings.model_name,
            "model_available": False,
        }

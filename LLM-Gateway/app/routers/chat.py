
import uuid
from typing import Literal
from app.services.circuit_breaker import circuit_breaker
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
from fastapi import Request, Depends
from app.security.auth import verify_api_key
from app.security.rate_limit import limiter
from app.core.config import settings
from app.services.fallback_router import (
    fallback_router,
    AllModelsFailed
)
from app.services.analytics import (
    record_request,
    get_analytics
)


router = APIRouter()


class Message(BaseModel):
    role: Literal["system", "user", "assistant"]
    content: str


class ChatRequest(BaseModel):
    model: str | None = None
    messages: list[Message] = Field(min_length=1)
    temperature: float = Field(default=0.7, ge=0, le=2)
    max_tokens: int = Field(default=512, gt=0, le=4096)



@router.post("/v1/chat/completions")
@limiter.limit("10/minute")
async def chat_completions(
    request: Request,
    chat_request: ChatRequest,
    api_key: str = Depends(verify_api_key)
):
    try:
        result = await fallback_router.generate(
            messages=[
                message.model_dump()
                for message in chat_request.messages
            ],
            temperature=chat_request.temperature,
            max_tokens=chat_request.max_tokens,
            requested_model=chat_request.model
        )

        model = result["model"]
        latency_ms = result["latency_ms"]
        fallback_used = result["fallback_used"]

        record_request(
            model=model,
            success=True,
            fallback_used=fallback_used,
            latency_ms=latency_ms
        )

        prompt_tokens = result["usage"]["prompt_tokens"]
        completion_tokens = result["usage"]["completion_tokens"]

        return {
            "id": f"chatcmpl-{uuid.uuid4().hex}",
            "object": "chat.completion",
            "model": model,
            "choices": [
                {
                    "index": 0,
                    "message": {
                        "role": "assistant",
                        "content": result["content"]
                    },
                    "finish_reason": "stop"
                }
            ],
            "usage": {
                "prompt_tokens": prompt_tokens,
                "completion_tokens": completion_tokens,
                "total_tokens": prompt_tokens + completion_tokens
            },
            "routing": {
                "fallback_used": fallback_used,
                "latency_ms": latency_ms
            }
        }

    except AllModelsFailed as exc:
        record_request(
            model=chat_request.model or settings.PRIMARY_MODEL,
            success=False,
            fallback_used=False,
            latency_ms=0,
            error=str(exc)
        )

        raise HTTPException(
            status_code=503,
            detail={
                "message": "All configured models failed",
                "errors": exc.errors
            }
        )

 
@router.get("/v1/models")
async def list_models(
    api_key: str = Depends(verify_api_key)
):
    return {
        "object": "list",
        "data": [
            {"id": model, "object": "model", "owned_by": "ollama"}
            for model in fallback_router.models
        ]
    }


@router.get("/v1/models/health")
async def model_health(
    model: str | None = None,
    api_key: str = Depends(verify_api_key)
):
    health = await fallback_router.get_model_health()

    if model:
        health[model] = await circuit_breaker.get_status(model)

    return {"models": health}


@router.get("/v1/analytics")
async def analytics(
    api_key: str = Depends(verify_api_key)
):
    return get_analytics()
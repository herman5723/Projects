
from fastapi import FastAPI

from slowapi.errors import RateLimitExceeded
from slowapi import _rate_limit_exceeded_handler

from app.core.config import settings
from app.routers.chat import router as chat_router
from app.providers.ollama import ollama_provider
from app.services.analytics import init_db
from app.security.rate_limit import limiter


# 1. Create FastAPI application FIRST
app = FastAPI(
    title=settings.APP_NAME,
    description="LLM Gateway with Intelligent Fallback Routing",
    version="2.0.0"
)


# 2. Configure rate limiter AFTER creating app
app.state.limiter = limiter

app.add_exception_handler(
    RateLimitExceeded,
    _rate_limit_exceeded_handler
)


# 3. Initialize database
@app.on_event("startup")
async def startup_event():
    init_db()


# 4. Register API router
app.include_router(chat_router)


# 5. Root endpoint
@app.get("/")
async def root():
    return {
        "message": "LLM Gateway is running",
        "status": "online",
        "version": "2.0.0"
    }


# 6. Health endpoint
@app.get("/health")
async def health():
    try:
        result = await ollama_provider.health_check()

        return {
            "status": "healthy",
            "ollama": "connected",
            "available_models": [
                model["name"]
                for model in result.get("models", [])
            ]
        }

    except Exception as exc:
        return {
            "status": "degraded",
            "ollama": "disconnected",
            "error": str(exc)
        }

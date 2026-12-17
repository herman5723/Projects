
import logging
import time
import asyncio
import httpx

from app.core.config import settings
from app.providers.ollama import ollama_provider
from app.services.circuit_breaker import circuit_breaker


logger = logging.getLogger("llm_gateway")


class AllModelsFailed(Exception):
    def __init__(self, errors: list):
        self.errors = errors
        super().__init__("All configured LLM models failed.")


class FallbackRouter:
    def __init__(self):
        self.models = [
            settings.PRIMARY_MODEL,
            settings.FALLBACK_MODEL,
            settings.SECONDARY_FALLBACK_MODEL
        ]

    async def generate(
        self,
        messages,
        temperature=0.7,
        max_tokens=512,
        requested_model=None
    ):
        candidates = [
            requested_model or settings.PRIMARY_MODEL,
            *self.models
        ]
        candidates = list(dict.fromkeys(candidates))

        errors = []

        for model in candidates:
            if not await circuit_breaker.allow_request(model):
                errors.append(f"{model}: Circuit breaker is OPEN")
                logger.warning("Skipping model %s: circuit is OPEN", model)
                continue

            attempts = settings.MAX_RETRIES + 1

            for attempt in range(attempts):
                start_time = time.perf_counter()

                try:
                    result = await ollama_provider.chat(
                        model=model,
                        messages=messages,
                        temperature=temperature,
                        max_tokens=max_tokens
                    )

                    content = (
                        result.get("message", {})
                        .get("content", "")
                        .strip()
                    )

                    if not content:
                        raise ValueError(
                            f"{model} returned an empty response"
                        )

                    latency_ms = round(
                        (time.perf_counter() - start_time) * 1000,
                        2
                    )

                    await circuit_breaker.record_success(model)

                    logger.info("Successful response from %s", model)

                    return {
                        "model": model,
                        "content": content,
                        "usage": {
                            "prompt_tokens": result.get(
                                "prompt_eval_count", 0
                            ),
                            "completion_tokens": result.get(
                                "eval_count", 0
                            )
                        },
                        "fallback_used": model != candidates[0],
                        "latency_ms": latency_ms
                    }

                except httpx.HTTPStatusError as exc:
                    error = f"{model}: HTTP {exc.response.status_code}"

                    if 400 <= exc.response.status_code < 500:
                        errors.append(error)
                        await circuit_breaker.record_failure(model)
                        logger.warning(error)
                        break

                except httpx.TimeoutException:
                    error = f"{model}: Request timed out"

                except httpx.RequestError:
                    error = f"{model}: Connection error"

                except ValueError as exc:
                    error = f"{model}: {exc}"

                except Exception as exc:
                    error = f"{model}: Unexpected error: {exc}"

                if attempt < attempts - 1:
                    logger.warning(
                        "%s. Retrying model %s",
                        error,
                        model
                    )
                    await asyncio.sleep(1)
                else:
                    errors.append(error)
                    await circuit_breaker.record_failure(model)
                    logger.warning("Model failed: %s", error)

        raise AllModelsFailed(errors)

    async def get_model_health(self):
        health = {}

        for model in self.models:
            health[model] = await circuit_breaker.get_status(model)

        return health


fallback_router = FallbackRouter()

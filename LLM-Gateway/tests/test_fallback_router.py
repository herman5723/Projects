import pytest
from unittest.mock import AsyncMock, patch
from app.core.config import settings
from app.services.fallback_router import fallback_router
from app.providers.ollama import ollama_provider


@pytest.mark.asyncio
async def test_fallback_when_requested_model_fails():

    messages = [
        {
            "role": "user",
            "content": "Explain artificial intelligence simply."
        }
    ]

    successful_response = {
        "message": {
            "content": "AI helps computers perform intelligent tasks."
        },
        "prompt_eval_count": 10,
        "eval_count": 12
    }

    with patch.object(
        ollama_provider,
        "chat",
        new_callable=AsyncMock
    ) as mock_chat:

        mock_chat.side_effect = [
            Exception("Requested model unavailable"),
            Exception("Requested model still unavailable"),
            successful_response
        ]

        result = await fallback_router.generate(
            messages=messages,
            temperature=0.7,
            max_tokens=100,
            requested_model="nonexistent-model:1b"
        )

    assert result["content"] == (
        "AI helps computers perform intelligent tasks."
    )
    assert result["model"] == fallback_router.models[0]
    assert result["fallback_used"] is True
    assert mock_chat.await_count == 3

 
@pytest.mark.asyncio
async def test_primary_model_success_without_fallback():

    messages = [
        {
            "role": "user",
            "content": "What is Python?"
        }
    ]

    successful_response = {
        "message": {
            "content": "Python is a programming language."
        },
        "prompt_eval_count": 8,
        "eval_count": 10
    }

    with patch.object(
        ollama_provider,
        "chat",
        new_callable=AsyncMock
    ) as mock_chat:

        mock_chat.return_value = successful_response

        result = await fallback_router.generate(
            messages=messages,
            temperature=0.7,
            max_tokens=100,
            requested_model=settings.PRIMARY_MODEL
        )

    assert result["model"] == settings.PRIMARY_MODEL
    assert result["fallback_used"] is False
    assert result["content"] == "Python is a programming language."
    assert mock_chat.await_count == 1


 
from app.services.fallback_router import AllModelsFailed


@pytest.mark.asyncio
async def test_all_models_failed():

    messages = [
        {
            "role": "user",
            "content": "Explain AI."
        }
    ]

    with patch.object(
        ollama_provider,
        "chat",
        new_callable=AsyncMock
    ) as mock_chat:

        mock_chat.side_effect = Exception("Ollama unavailable")

        with pytest.raises(AllModelsFailed):
            await fallback_router.generate(
                messages=messages,
                temperature=0.7,
                max_tokens=100,
                requested_model="nonexistent-model:1b"
            )

    assert mock_chat.await_count == (
        (settings.MAX_RETRIES + 1) * 4
    )
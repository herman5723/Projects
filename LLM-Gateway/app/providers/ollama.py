
import httpx

from app.core.config import settings


class OllamaProvider:

    def __init__(self):
        self.base_url = settings.OLLAMA_BASE_URL

    async def chat(
        self,
        model: str,
        messages: list,
        temperature: float = 0.7,
        max_tokens: int = 512
    ):

        payload = {
            "model": model,
            "messages": messages,
            "stream": False,

            # Disable Qwen3 thinking mode
            "think": False,

            "options": {
                "temperature": temperature,
                "num_predict": max_tokens
            }
        }

        async with httpx.AsyncClient(
            timeout=settings.REQUEST_TIMEOUT
        ) as client:

            response = await client.post(
                f"{self.base_url}/api/chat",
                json=payload
            )

            response.raise_for_status()

            result = response.json()

            print("Model:", model)
            print("Response:", result.get("message", {}).get("content"))
            print("Thinking:", result.get("message", {}).get("thinking"))
            print("Tokens:", result.get("eval_count"))

            return result

    async def health_check(self):

        async with httpx.AsyncClient(timeout=5) as client:

            response = await client.get(
                f"{self.base_url}/api/tags"
            )

            response.raise_for_status()

            return response.json()


ollama_provider = OllamaProvider()

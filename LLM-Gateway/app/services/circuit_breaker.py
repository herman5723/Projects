
import asyncio
import time
from app.core.config import settings

class CircuitBreaker:
    def __init__(self, failure_threshold=2, recovery_timeout=30):
        self.failure_threshold = failure_threshold
        self.recovery_timeout = recovery_timeout

        self.failure_counts = {}
        self.opened_at = {}
        self.half_open_models = set()
        self.lock = asyncio.Lock()

    async def allow_request(self, model):
        async with self.lock:
            if model not in self.opened_at:
                return True

            elapsed = time.monotonic() - self.opened_at[model]

            if elapsed >= self.recovery_timeout:
                if model in self.half_open_models:
                    return False

                self.half_open_models.add(model)
                return True

            return False

    async def record_success(self, model):
        async with self.lock:
            self.failure_counts[model] = 0
            self.opened_at.pop(model, None)
            self.half_open_models.discard(model)

    async def record_failure(self, model):
        async with self.lock:
            self.half_open_models.discard(model)

            self.failure_counts[model] = (
                self.failure_counts.get(model, 0) + 1
            )

            if self.failure_counts[model] >= self.failure_threshold:
                self.opened_at[model] = time.monotonic()

    async def get_status(self, model):
        async with self.lock:
            if model not in self.opened_at:
                return {
                    "state": "CLOSED",
                    "failures": self.failure_counts.get(model, 0)
                }

            elapsed = time.monotonic() - self.opened_at[model]

            state = (
                "HALF_OPEN"
                if elapsed >= self.recovery_timeout
                else "OPEN"
            )

            return {
                "state": state,
                "failures": self.failure_counts.get(model, 0)
            }


circuit_breaker = CircuitBreaker(
    failure_threshold=settings.CIRCUIT_FAILURE_THRESHOLD,
    recovery_timeout=settings.CIRCUIT_RECOVERY_TIMEOUT
)
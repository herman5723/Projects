import pytest

from app.services.circuit_breaker import CircuitBreaker


@pytest.mark.asyncio
async def test_circuit_breaker_opens_after_failures():

    breaker = CircuitBreaker()

    model = "test-model:1b"

    await breaker.record_failure(model)
    await breaker.record_failure(model)

    status = await breaker.get_status(model)

    assert status["state"] == "OPEN"
    assert status["failures"] == 2

    allowed = await breaker.allow_request(model)

    assert allowed is False


@pytest.mark.asyncio
async def test_circuit_breaker_closes_after_success():

    breaker = CircuitBreaker()

    model = "test-success:1b"

    await breaker.record_failure(model)
    await breaker.record_failure(model)

    await breaker.record_success(model)

    status = await breaker.get_status(model)

    assert status["state"] == "CLOSED"
    assert status["failures"] == 0
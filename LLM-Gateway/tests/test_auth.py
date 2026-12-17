from fastapi.testclient import TestClient
from app.main import app
from app.core.config import settings

client = TestClient(app)


def test_missing_api_key():
    response = client.post(
        "/v1/chat/completions",
        json={
            "model": settings.PRIMARY_MODEL,
            "messages": [
                {"role": "user", "content": "Hello"}
            ]
        }
    )

    assert response.status_code == 401
    assert response.json()["detail"] == "API key is missing"


def test_invalid_api_key():
    response = client.post(
        "/v1/chat/completions",
        headers={"Authorization": "Bearer invalid-test-key"},
        json={
            "model": settings.PRIMARY_MODEL,
            "messages": [
                {"role": "user", "content": "Hello"}
            ]
        }
    )

    assert response.status_code == 401
    assert response.json()["detail"] == "Invalid API key"


 
def test_rate_limit():

    headers = {
        "Authorization": f"Bearer {settings.API_KEY}"
    }

    payload = {
        "model": settings.PRIMARY_MODEL,
        "messages": [
            {"role": "user", "content": "Hello"}
        ]
    }

    responses = []

    for _ in range(11):
        response = client.post(
            "/v1/chat/completions",
            headers=headers,
            json=payload
        )
        responses.append(response.status_code)

    assert responses[-1] == 429
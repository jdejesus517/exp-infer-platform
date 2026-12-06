import pytest
from fastapi.testclient import TestClient

from inference_api.config import Settings
from inference_api.main import app

client = TestClient(app)


def test_health_returns_ok() -> None:
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_predict_echoes_prompt() -> None:
    response = client.post("/predict", json={"prompt": "hello"})

    assert response.status_code == 200
    assert response.json() == {"response": "hello"}


def test_predict_requires_prompt() -> None:
    response = client.post("/predict", json={})

    assert response.status_code == 422


def test_metrics_exposes_request_and_latency_metrics() -> None:
    client.get("/health")
    response = client.get("/metrics")

    assert response.status_code == 200
    assert "http_requests_total" in response.text
    assert "http_request_duration_seconds" in response.text
    assert 'status="4xx"' in response.text


def test_settings_read_environment_variables(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("APP_NAME", "Test API")
    monkeypatch.setenv("APP_VERSION", "2.0")

    settings = Settings()

    assert settings.name == "Test API"
    assert settings.version == "2.0"

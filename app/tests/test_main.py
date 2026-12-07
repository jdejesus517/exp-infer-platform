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


def test_metrics_record_request_count_latency_and_errors() -> None:
    """Requests, including failed ones, show up in the Prometheus output.

    The instrumentator's metrics live in a process-global registry that every
    test in the session writes to, so counts depend on what ran before. This
    test makes its own successful and failing requests and only checks that
    the expected series exist, never their exact values.
    """
    client.get("/health")
    client.post("/predict", json={})  # 422: recorded as a 4xx error

    response = client.get("/metrics")

    assert response.status_code == 200
    assert "http_request_duration_seconds" in response.text
    assert (
        'http_requests_total{handler="/health",method="GET",status="2xx"}'
        in response.text
    )
    assert (
        'http_requests_total{handler="/predict",method="POST",status="4xx"}'
        in response.text
    )


def test_settings_read_environment_variables(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("APP_NAME", "Test API")
    monkeypatch.setenv("APP_VERSION", "2.0")

    settings = Settings()

    assert settings.name == "Test API"
    assert settings.version == "2.0"

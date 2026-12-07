import pytest
from fastapi.testclient import TestClient
from prometheus_client.parser import text_string_to_metric_families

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


HEALTH_OK = {"handler": "/health", "method": "GET", "status": "2xx"}
PREDICT_ERROR = {"handler": "/predict", "method": "POST", "status": "4xx"}
HEALTH_LATENCY = {"handler": "/health", "method": "GET"}


def _scrape_metrics() -> dict[tuple[str, frozenset[tuple[str, str]]], float]:
    """Fetch `/metrics` and index every sample by name and labels."""
    response = client.get("/metrics")
    assert response.status_code == 200
    return {
        (sample.name, frozenset(sample.labels.items())): sample.value
        for family in text_string_to_metric_families(response.text)
        for sample in family.samples
    }


def _value(
    metrics: dict[tuple[str, frozenset[tuple[str, str]]], float],
    name: str,
    labels: dict[str, str],
) -> float:
    """Return a sample's value, or 0 if the series doesn't exist yet."""
    return metrics.get((name, frozenset(labels.items())), 0.0)


def test_metrics_record_request_count_latency_and_errors() -> None:
    """Each request is counted once, with its latency and status class.

    The instrumentator's metrics live in a process-global registry that every
    test in the session writes to, so absolute values depend on what ran
    before. This test compares `/metrics` before and after its own requests
    and asserts the exact increase, which isolates it from other tests and
    proves these requests were recorded (not just that the series exist).
    """
    before = _scrape_metrics()

    client.get("/health")
    client.post("/predict", json={})  # 422: recorded as a 4xx error

    after = _scrape_metrics()

    def increase(name: str, labels: dict[str, str]) -> float:
        return _value(after, name, labels) - _value(before, name, labels)

    assert increase("http_requests_total", HEALTH_OK) == 1
    assert increase("http_requests_total", PREDICT_ERROR) == 1
    assert increase("http_request_duration_seconds_count", HEALTH_LATENCY) == 1


def test_settings_read_environment_variables(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("APP_NAME", "Test API")
    monkeypatch.setenv("APP_VERSION", "2.0")

    settings = Settings()

    assert settings.name == "Test API"
    assert settings.version == "2.0"

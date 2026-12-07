"""FastAPI application: routes, request/response schemas, and metrics."""

from fastapi import FastAPI
from prometheus_fastapi_instrumentator import Instrumentator
from pydantic import BaseModel, Field

from .config import settings


class PredictRequest(BaseModel):
    """Request body for `POST /predict`."""

    prompt: str = Field(description="Text to send to the model.")


class PredictResponse(BaseModel):
    """Response body for `POST /predict`."""

    response: str = Field(
        description="The model's output. Currently an echo of the prompt."
    )


app = FastAPI(title=settings.name, version=settings.version)


@app.get("/health")
async def health() -> dict[str, str]:
    """Report that the service is up.

    Always returns `{"status": "ok"}` while the process is serving requests.
    Suitable for container liveness checks.
    """
    return {"status": "ok"}


@app.post("/predict", response_model=PredictResponse)
async def predict(request: PredictRequest) -> PredictResponse:
    """Generate a response for a prompt.

    This is a stub: it returns the prompt unchanged until the LLM integration
    is in place.
    """
    return PredictResponse(response=request.prompt)


# Expose request count, latency, and status-code metrics at /metrics.
Instrumentator().instrument(app).expose(
    app, endpoint="/metrics", include_in_schema=False
)

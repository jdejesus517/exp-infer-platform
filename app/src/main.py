from fastapi import FastAPI
from pydantic import BaseModel
from prometheus_fastapi_instrumentator import Instrumentator

from .config import settings


class PredictRequest(BaseModel):
    prompt: str


class PredictResponse(BaseModel):
    response: str


app = FastAPI(title=settings.name, version=settings.version)


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/predict", response_model=PredictResponse)
async def predict(request: PredictRequest) -> PredictResponse:
    return PredictResponse(response=request.prompt)


Instrumentator().instrument(app).expose(app, endpoint="/metrics", include_in_schema=False)

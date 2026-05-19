from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from .artwork import attach_artwork
from .recommender import Recommender


class RecommendRequest(BaseModel):
    prompt: str


class Recommendation(BaseModel):
    id: str
    type: str
    title: str
    artwork: str | None = None


class RecommendResponse(BaseModel):
    query: str
    recommendations: list[Recommendation]


recommender = Recommender()
startup_error: str | None = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    global startup_error
    try:
        recommender.load()
    except Exception as exc:  # Keep the API alive so the frontend can show a useful error.
        startup_error = str(exc)
    yield


app = FastAPI(title="Moodboard Media API", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:4321",
        "http://127.0.0.1:4321",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/api/health")
def health() -> dict[str, str | bool | None]:
    return {
        "ok": startup_error is None,
        "error": startup_error,
        "mode": recommender.mode if startup_error is None else None,
        "collection_error": recommender.collection_error,
    }


@app.post("/api/recommend", response_model=RecommendResponse)
async def recommend(request: RecommendRequest) -> RecommendResponse:
    prompt = request.prompt.strip()
    if not prompt:
        raise HTTPException(status_code=400, detail="Enter a feeling, mood, or short sentence.")

    if startup_error:
        raise HTTPException(
            status_code=503,
            detail=(
                "The recommender could not start. Install the backend dependencies and "
                "confirm data/media.json is available. "
                f"Original error: {startup_error}"
            ),
        )

    try:
        raw_recommendations = recommender.recommend(prompt)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Recommendation failed: {exc}") from exc

    recommendations = await attach_artwork(raw_recommendations)
    return RecommendResponse(query=prompt, recommendations=recommendations)

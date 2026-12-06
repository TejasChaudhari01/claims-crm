from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import get_settings
from app.database import Base, SessionLocal, engine
from app.routers import ai, auth, claims, dashboard, imports
from app.seed import seed_sample_data, seed_users

settings = get_settings()


def _bootstrap() -> None:
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        seed_users(db)
        candidates = [
            Path(__file__).resolve().parents[2] / "data",
            Path.cwd().parent / "data",
            Path.cwd() / "data",
        ]
        for data_dir in candidates:
            result = seed_sample_data(db, data_dir)
            if result is not None:
                break
    finally:
        db.close()


@asynccontextmanager
async def lifespan(_: FastAPI):
    _bootstrap()
    yield


app = FastAPI(
    title="ERISA Recovery Mini Claims CRM",
    description="Analyst CRM for denied hospital claims",
    version="1.0.0",
    lifespan=lifespan,
)

origins = [o.strip() for o in settings.cors_origins.split(",") if o.strip()]
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins or ["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(claims.router)
app.include_router(imports.router)
app.include_router(dashboard.router)
app.include_router(ai.router)


@app.get("/api/health")
def health() -> dict[str, str]:
    return {"status": "ok"}

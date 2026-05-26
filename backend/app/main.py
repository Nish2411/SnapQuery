from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .routers.connection import router as connection_router


app = FastAPI(
    title="SnapQuery Backend",
    version="0.1.0",
    description="Backend APIs for SnapQuery's natural-language-to-SQL workflow.",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
def health_check() -> dict[str, str]:
    return {"status": "ok"}


app.include_router(connection_router, prefix="/api")

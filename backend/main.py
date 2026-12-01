from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from database import create_tables
from task_routes import router
from ai_routes import ai_router

app = FastAPI(
    title="Smart Todo AI",
    description="AI-powered task management application",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

create_tables()

app.include_router(router)
app.include_router(ai_router)


@app.get("/health")
def health_check():
    return {
        "status": "healthy",
        "application": "Smart Todo AI"
    }
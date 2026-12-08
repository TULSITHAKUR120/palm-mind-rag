
from fastapi import FastAPI
from app.api.chat import router as chat_router
from app.database.db import engine, Base
from app.database import models
from app.api.ingestion import router as ingestion_router
from app.api.booking import router as booking_router

Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="Palm Mind AI - RAG Backend",
    description="Document ingestion and conversational RAG API",
    version="1.0.0"
)

app.include_router(ingestion_router)
app.include_router(chat_router)
app.include_router(booking_router)


@app.get("/")
def home():
    return {"message": "Palm Mind AI RAG Backend is running!"}


@app.get("/health")
def health_check():
    return {
        "status": "healthy",
        "application": "Palm Mind AI RAG Backend",
        "database": "configured"
    }

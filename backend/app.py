from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.api.cases import router as cases_router
from backend.api.upload import router as upload_router
from backend.database.engine import create_database

app = FastAPI(
    title="Forensic Intelligence Platform",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

create_database()

app.include_router(upload_router)
app.include_router(cases_router)


@app.get("/")
def root():
    return {
        "message": "Forensic Intelligence Platform API"
    }


@app.get("/health")
def health():
    return {
        "status": "healthy"
    }
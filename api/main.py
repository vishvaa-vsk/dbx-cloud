from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from api.database import create_all_tables
from api.routers import databases, backups, restores, jobs
from api.models import database_model, job_model
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(
    title="DBX — Database Backup Platform",
    version="1.0.0",
    description="Cloud-native database backup and recovery platform",
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
def startup_event():
    """Initialize database on startup."""
    from api.models import database_model, job_model
    from api.database import Base, engine
    from sqlalchemy import text
    
    try:
        # Create UUID extension
        with engine.connect() as conn:
            conn.execute(text("CREATE EXTENSION IF NOT EXISTS \"uuid-ossp\""))
            conn.commit()
        
        # Try to create tables, ignore errors
        with engine.begin() as conn:  # Use transaction
            Base.metadata.create_all(bind=conn)
        
        logger.info("Database tables initialized")
    except Exception as e:
        logger.warning(f"Database init ({type(e).__name__}): {str(e)[:100]}")


@app.get("/")
def health_check():
    """Health check endpoint."""
    return {"status": "ok", "service": "dbx-api", "version": "1.0.0"}


@app.get("/health")
def health():
    """Health endpoint."""
    return {"status": "healthy"}


# Include routers
app.include_router(databases.router)
app.include_router(backups.router)
app.include_router(restores.router)
app.include_router(jobs.router)


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=8000)

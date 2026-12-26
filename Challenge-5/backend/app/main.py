from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api import auth, challenges, customers, directory, leads, reports, settings as settings_api, templates
from app.core.config import get_settings

app_settings = get_settings()

app = FastAPI(
    title="CRM API",
    description="CRM — Enterprise Customer & Revenue Management (Educational Cybersecurity CTF)",
    version="0.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=app_settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(customers.router)
app.include_router(leads.router)
app.include_router(templates.router)
app.include_router(reports.router)
app.include_router(directory.router)
app.include_router(challenges.router)
app.include_router(settings_api.router)


@app.get("/api/health", tags=["Health"])
def health_check() -> dict:
    """Health check endpoint."""
    return {"status": "ok", "app": app_settings.APP_NAME, "phase": "Phase 1 (Stage 1 Active)"}

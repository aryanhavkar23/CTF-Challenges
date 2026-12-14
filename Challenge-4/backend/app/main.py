from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from app.api.accounts import router as accounts_router
from app.api.auth import router as auth_router
from app.api.beneficiaries import router as beneficiaries_router
from app.api.challenge import router as challenge_router
from app.api.reconciliation import router as reconciliation_router
from app.api.transactions import router as transactions_router
from app.api.transfers import router as transfers_router
from app.api.users import router as users_router
from app.core.config import get_settings
from app.database.session import check_database_connection

settings = get_settings()

app = FastAPI(
    title=settings.APP_NAME,
    version="1.0.0",
    docs_url="/api/docs",
    openapi_url="/api/openapi.json",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://127.0.0.1:5173",
        "http://localhost:5173",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


app.include_router(auth_router)
app.include_router(users_router)
app.include_router(accounts_router)
app.include_router(transfers_router)
app.include_router(transactions_router)
app.include_router(beneficiaries_router)
app.include_router(reconciliation_router)
app.include_router(challenge_router)


@app.get("/api/v1/health")
def health_check() -> dict[str, str]:
    try:
        check_database_connection()
    except Exception as exc:
        raise HTTPException(status_code=503, detail="Database connection unavailable") from exc
    return {"status": "ok", "service": settings.APP_NAME, "database": "connected"}

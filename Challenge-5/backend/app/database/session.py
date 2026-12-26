from typing import Generator

from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import get_settings

settings = get_settings()

# Primary application engine (used for auth, CRM operations, challenge progress)
engine = create_engine(settings.DATABASE_URL, pool_pre_ping=True)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# Isolated read-only CTF search engine for Stage 1 customer search
ctf_search_engine = create_engine(settings.CTF_SEARCH_DATABASE_URL, pool_pre_ping=True)
CTFSearchSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=ctf_search_engine)


def get_db() -> Generator[Session, None, None]:
    """Yield a primary application database session."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def get_ctf_search_db() -> Generator[Session, None, None]:
    """Yield an isolated read-only database session for Stage 1 CTF search."""
    db = CTFSearchSessionLocal()
    try:
        yield db
    finally:
        db.close()

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, scoped_session

_engine = None
SessionLocal = None

def init_engine(database_url: str):
    global _engine
    _engine = create_engine(database_url, pool_pre_ping=True, future=True)

def init_session():
    global SessionLocal
    SessionLocal = scoped_session(sessionmaker(bind=_engine, autoflush=False, autocommit=False, future=True))

def get_db():
    if SessionLocal is None:
        raise RuntimeError("DB session not initialized")
    return SessionLocal

def close_db(e=None):
    if SessionLocal:
        SessionLocal.remove()

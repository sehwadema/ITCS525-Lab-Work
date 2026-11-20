"""PostgreSQL engine and request-scoped database sessions."""

import os
from functools import lru_cache

from sqlalchemy import URL
from sqlmodel import Session, create_engine


@lru_cache
def get_engine():
    # URL.create also handles passwords containing URL-special characters.
    url = URL.create(
        "postgresql+psycopg",
        username=os.environ["POSTGRES_USER"],
        password=os.environ["POSTGRES_PASSWORD"],
        host=os.getenv("DB_HOST", "database"),
        port=int(os.getenv("DB_PORT", "5432")),
        database=os.environ["POSTGRES_DB"],
    )
    return create_engine(url, pool_pre_ping=True)


def get_session():
    with Session(get_engine()) as session:
        yield session

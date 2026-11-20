from datetime import datetime
from typing import Any

from sqlalchemy import JSON
from sqlmodel import Field, Relationship, SQLModel


class CalculationSession(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    started_at: datetime
    ended_at: datetime | None = None

    logs: list["CalculatorLog"] = Relationship(
        back_populates="session", passive_deletes="all"
    )


class CalculatorLog(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    session_id: int = Field(
        foreign_key="calculationsession.id", ondelete="CASCADE", index=True
    )
    expr: str
    result: Any = Field(sa_type=JSON, nullable=False)
    # Store UTC consistently across database backends.
    timestamp: datetime = Field(index=True)

    session: CalculationSession = Relationship(back_populates="logs")

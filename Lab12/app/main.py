from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlmodel import Session, SQLModel, text

from app.database import get_engine, get_session
from app.routers import calculator, history


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Importing the routers registers both ORM tables before startup.
    SQLModel.metadata.create_all(get_engine())
    yield


app = FastAPI(title="Mini Calculator API", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(calculator.router)
app.include_router(history.router)


@app.get("/test-db", tags=["database"])
def test_db(session: Session = Depends(get_session)):
    """Check database connectivity."""
    return {"db_result": session.exec(text("SELECT 1")).scalar_one()}

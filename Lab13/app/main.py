import os

from fastapi import FastAPI
from sqlalchemy import create_engine, text

app = FastAPI()
engine = create_engine(os.environ["DATABASE_URL"], pool_pre_ping=True)


@app.get("/")
def read_root():
    return {"message": "FastAPI + MySQL running!"}


@app.get("/test-db")
def test_db():
    with engine.connect() as conn:
        return {"db_result": conn.execute(text("SELECT 1")).scalar_one()}


@app.get("/version")
def version():
    return {"version": "2"}

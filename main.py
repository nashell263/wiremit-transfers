import psycopg
from fastapi import FastAPI
from fastapi.responses import JSONResponse

from db import get_connection

app = FastAPI()


@app.get("/health")
def health():
    try:
        with get_connection() as conn:
            conn.execute("SELECT 1")
    except psycopg.Error:
        return JSONResponse(
            status_code=503,
            content={"status": "error", "message": "database unreachable"},
        )
    return {"status": "ok"}

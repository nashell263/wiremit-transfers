from typing import Literal

import psycopg
from decimal import Decimal
from fastapi import FastAPI, Path
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

from db import get_connection
from fee import calculate_fee

app = FastAPI(title="Transfers service")

MAX_ID = 2147483647  # the largest number a PostgreSQL INTEGER can hold
Status = Literal["PENDING", "PAID", "FAILED", "CANCELLED"]


class TransferIn(BaseModel):
    customerId: int = Field(gt=0, le=MAX_ID)
    recipientId: int = Field(gt=0, le=MAX_ID)
    amount: Decimal = Field(ge=10, le=1000, decimal_places=2)


def error(status_code, message):
    return JSONResponse(status_code=status_code, content={"error": message})


def serialize(row):
    return {
        "id": row["id"],
        "customerId": row["customer_id"],
        "recipientId": row["recipient_id"],
        "amount": str(row["amount"]),
        "fee": str(row["fee"]),
        "total": str(row["total"]),
        "status": row["status"],
        "createdAt": row["created_at"].isoformat(),
    }


@app.exception_handler(RequestValidationError)
async def invalid_input(request, exc):
    parts = []
    for problem in exc.errors():
        field = ".".join(str(p) for p in problem["loc"][1:])
        parts.append(f"{field}: {problem['msg']}" if field else problem["msg"])
    return error(400, "; ".join(parts))


@app.exception_handler(psycopg.OperationalError)
async def database_down(request, exc):
    return error(503, "database unreachable")


@app.get("/health")
def health():
    try:
        with get_connection() as conn:
            conn.execute("SELECT 1")
    except psycopg.Error:
        return error(503, "database unreachable")
    return {"status": "ok"}


@app.post("/transfers", status_code=201)
def create_transfer(body: TransferIn):
    fee = calculate_fee(body.amount)
    total = body.amount + fee
    with get_connection() as conn:
        customer = conn.execute(
            "SELECT id FROM customers WHERE id = %s", (body.customerId,)
        ).fetchone()
        if customer is None:
            return error(400, "customer not found")
        recipient = conn.execute(
            "SELECT id FROM recipients WHERE id = %s AND customer_id = %s",
            (body.recipientId, body.customerId),
        ).fetchone()
        if recipient is None:
            return error(400, "recipient not found for this customer")
        row = conn.execute(
            """INSERT INTO transfers
                   (customer_id, recipient_id, amount, fee, total)
               VALUES (%s, %s, %s, %s, %s)
               RETURNING *""",
            (body.customerId, body.recipientId, body.amount, fee, total),
        ).fetchone()
    return serialize(row)


@app.get("/transfers/{transfer_id}")
def get_transfer(transfer_id: int = Path(gt=0, le=MAX_ID)):
    with get_connection() as conn:
        row = conn.execute(
            "SELECT * FROM transfers WHERE id = %s", (transfer_id,)
        ).fetchone()
    if row is None:
        return error(404, "transfer not found")
    return serialize(row)


@app.patch("/transfers/{transfer_id}/cancel")
def cancel_transfer(transfer_id: int = Path(gt=0, le=MAX_ID)):
    with get_connection() as conn:
        # One statement checks the status and changes it, so two
        # cancel requests at the same time cannot both succeed.
        row = conn.execute(
            """UPDATE transfers SET status = 'CANCELLED'
               WHERE id = %s AND status = 'PENDING'
               RETURNING *""",
            (transfer_id,),
        ).fetchone()
        if row is not None:
            return serialize(row)
        existing = conn.execute(
            "SELECT status FROM transfers WHERE id = %s", (transfer_id,)
        ).fetchone()
    if existing is None:
        return error(404, "transfer not found")
    return error(
        409,
        f"transfer is {existing['status']}; only PENDING transfers can be cancelled",
    )


@app.get("/customers/{customer_id}/transfers")
def list_customer_transfers(
    customer_id: int = Path(gt=0, le=MAX_ID),
    status: Status | None = None,
):
    with get_connection() as conn:
        customer = conn.execute(
            "SELECT id FROM customers WHERE id = %s", (customer_id,)
        ).fetchone()
        if customer is None:
            return error(404, "customer not found")
        if status is None:
            rows = conn.execute(
                """SELECT * FROM transfers WHERE customer_id = %s
                   ORDER BY created_at DESC, id DESC""",
                (customer_id,),
            ).fetchall()
        else:
            rows = conn.execute(
                """SELECT * FROM transfers
                   WHERE customer_id = %s AND status = %s
                   ORDER BY created_at DESC, id DESC""",
                (customer_id, status),
            ).fetchall()
    return [serialize(row) for row in rows]
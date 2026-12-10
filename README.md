# Transfers Service

A small backend service for sending money in USD to saved recipients.
Built with Python, FastAPI and PostgreSQL, run with Docker.

## Where I focused and why

I focused on the **backend**: a validated API with tests, and a careful database schema.
- The database enforces the rules itself (amount 10 to 1,000, valid statuses, total = amount + fee, and a recipient must belong to the same customer as the transfer).
- Cancelling uses one atomic SQL statement, so two cancel requests at once cannot both succeed.
- Money uses exact decimals (`Decimal` in Python, `NUMERIC(10,2)` in SQL), never floats.

[Add one sentence about why backend/data suits you.]

## Start the service

Requirements: Docker Desktop (or Docker Engine with Compose).

1. Copy the example settings: `copy .env.example .env` (Windows) or `cp .env.example .env` (Mac/Linux). Change the password if you like.
2. Start everything: `docker compose up --build`
3. Open http://localhost:8000/docs to try the API, or http://localhost:8000/health.

The database schema (`schema.sql`) and sample data (`seed.sql`) load automatically the first time.
To reset everything: `docker compose down -v`.

## Run the tests

The tests use the database, so start it first:

1. `docker compose up -d db`
2. Create a virtual environment and install packages:
   - `py -m venv .venv`
   - `.venv\Scripts\python -m pip install -r requirements.txt` (Mac/Linux: `.venv/bin/python`)
3. `.venv\Scripts\python -m pytest -v`

The tests delete the transfers they create. CI (GitHub Actions) runs them on every push.

## Endpoints

| Endpoint | What it does |
|---|---|
| `GET /health` | `{"status":"ok"}`, or 503 if the database is unreachable |
| `POST /transfers` | Body: `customerId`, `recipientId`, `amount`. Returns 201 with the PENDING transfer, or 400 with a message |
| `GET /transfers/{id}` | One transfer, or 404 |
| `PATCH /transfers/{id}/cancel` | Cancels a PENDING transfer; 409 if it is not PENDING; 404 if missing |
| `GET /customers/{id}/transfers` | Newest first; optional `?status=PAID`; 404 if the customer is missing |

Fee: 3% of the amount, minimum USD 2.00, rounded to cents (half up). The customer pays amount + fee.

## SQL queries

`queries.sql` holds the three queries. With the service running:

```
docker compose cp queries.sql db:/tmp/queries.sql
docker compose exec db psql -U wiremit -d transfers -f /tmp/queries.sql
```

(Use the user and database name from your `.env`.)

## Assumptions

- An unknown customer or a recipient that belongs to another customer on `POST /transfers` returns 400, since the brief says invalid input is 400.
- Listing transfers for an unknown customer returns 404.
- Money is returned as strings (for example `"103.00"`) so no precision is lost.
- Errors look like `{"error": "message"}`.
- Query (b) counts only PENDING and PAID transfers, because failed and cancelled ones moved no money. "This month" uses the Africa/Harare time zone.
- Sample data is made up.

## Not done / what I would do next

- No web or mobile screen (the API can be tried at `/docs`).
- No authentication; any caller can use any customer ID.
- Statuses PAID and FAILED are only in the sample data; nothing in the API sets them yet.
- Next: authentication, a payment-provider step that moves PENDING to PAID or FAILED, database migrations instead of plain SQL files, and an idempotency key so a retry cannot create a duplicate transfer.

## AI use

I used an AI assistant (Claude) for guidance and code suggestions, and I ran, tested and debugged everything myself. I can explain every line.
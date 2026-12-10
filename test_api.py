import pytest
from fastapi.testclient import TestClient

from db import get_connection
from main import app

client = TestClient(app)


@pytest.fixture
def make_transfer():
    """Create transfers through the API, then delete them after the test."""
    created = []

    def _make(customer_id=1, recipient_id=1, amount="100.00"):
        response = client.post(
            "/transfers",
            json={
                "customerId": customer_id,
                "recipientId": recipient_id,
                "amount": amount,
            },
        )
        if response.status_code == 201:
            created.append(response.json()["id"])
        return response

    yield _make

    with get_connection() as conn:
        conn.execute("DELETE FROM transfers WHERE id = ANY(%s)", (created,))


def test_health_ok():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_create_transfer_calculates_fee_and_total(make_transfer):
    response = make_transfer(amount="100.00")
    assert response.status_code == 201
    body = response.json()
    assert body["status"] == "PENDING"
    assert body["customerId"] == 1
    assert body["recipientId"] == 1
    assert body["amount"] == "100.00"
    assert body["fee"] == "3.00"
    assert body["total"] == "103.00"


def test_create_transfer_applies_minimum_fee(make_transfer):
    response = make_transfer(amount="10")
    assert response.status_code == 201
    assert response.json()["fee"] == "2.00"
    assert response.json()["total"] == "12.00"


@pytest.mark.parametrize(
    "payload",
    [
        {"customerId": 1, "recipientId": 1, "amount": 9.99},
        {"customerId": 1, "recipientId": 1, "amount": 1000.01},
        {"customerId": 1, "recipientId": 1, "amount": -5},
        {"customerId": 1, "recipientId": 1, "amount": "abc"},
        {"customerId": 1, "recipientId": 1, "amount": 10.123},
        {"customerId": 1, "recipientId": 1},
        {"customerId": "x", "recipientId": 1, "amount": 50},
        {},
    ],
)
def test_create_transfer_rejects_invalid_input(payload):
    response = client.post("/transfers", json=payload)
    assert response.status_code == 400
    assert "error" in response.json()


def test_create_transfer_unknown_customer(make_transfer):
    response = make_transfer(customer_id=9999)
    assert response.status_code == 400
    assert "customer" in response.json()["error"]


def test_create_transfer_recipient_of_another_customer(make_transfer):
    # In the sample data, recipient 3 belongs to customer 2, not customer 1.
    response = make_transfer(customer_id=1, recipient_id=3)
    assert response.status_code == 400
    assert "recipient" in response.json()["error"]


def test_get_transfer(make_transfer):
    created = make_transfer().json()
    response = client.get(f"/transfers/{created['id']}")
    assert response.status_code == 200
    assert response.json() == created


def test_get_transfer_not_found():
    response = client.get("/transfers/999999")
    assert response.status_code == 404


def test_cancel_pending_transfer(make_transfer):
    transfer_id = make_transfer().json()["id"]
    response = client.patch(f"/transfers/{transfer_id}/cancel")
    assert response.status_code == 200
    assert response.json()["status"] == "CANCELLED"


def test_cancel_twice_returns_409(make_transfer):
    transfer_id = make_transfer().json()["id"]
    client.patch(f"/transfers/{transfer_id}/cancel")
    response = client.patch(f"/transfers/{transfer_id}/cancel")
    assert response.status_code == 409


def test_cancel_paid_transfer_returns_409():
    with get_connection() as conn:
        row = conn.execute(
            "SELECT id FROM transfers WHERE status = 'PAID' LIMIT 1"
        ).fetchone()
    response = client.patch(f"/transfers/{row['id']}/cancel")
    assert response.status_code == 409


def test_cancel_missing_transfer_returns_404():
    response = client.patch("/transfers/999999/cancel")
    assert response.status_code == 404


def test_list_transfers_newest_first(make_transfer):
    newest = make_transfer().json()
    response = client.get("/customers/1/transfers")
    assert response.status_code == 200
    items = response.json()
    assert items[0]["id"] == newest["id"]
    dates = [item["createdAt"] for item in items]
    assert dates == sorted(dates, reverse=True)


def test_list_transfers_status_filter():
    response = client.get("/customers/1/transfers", params={"status": "PAID"})
    assert response.status_code == 200
    items = response.json()
    assert items
    assert all(item["status"] == "PAID" for item in items)


def test_list_transfers_invalid_status():
    response = client.get("/customers/1/transfers", params={"status": "BOGUS"})
    assert response.status_code == 400


def test_list_transfers_unknown_customer():
    response = client.get("/customers/9999/transfers")
    assert response.status_code == 404

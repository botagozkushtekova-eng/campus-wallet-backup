import os
import uuid

import httpx
import pytest

BASE = os.getenv("API_URL", "http://localhost:8000")
TOKEN = os.environ["ADMIN_TOKEN"]
HEADERS = {"X-Admin-Token": TOKEN}


@pytest.fixture(scope="module")
def wallet():
    ids = []

    for balance in [100, 20]:
        response = httpx.post(
            BASE + "/accounts",
            headers=HEADERS,
            json={
                "owner_name": f"Edge-{uuid.uuid4().hex[:12]}",
                "initial_balance": balance,
            },
            timeout=30,
        )
        assert response.status_code == 201, response.text
        ids.append(response.json()["account_id"])

    return ids


def send_transfer(sender, receiver, amount):
    return httpx.post(
        BASE + "/transfers",
        headers={
            **HEADERS,
            "Idempotency-Key": str(uuid.uuid4()),
        },
        json={
            "from_account": sender,
            "to_account": receiver,
            "amount": amount,
        },
        timeout=30,
    )


@pytest.mark.parametrize("amount", [0, -1, -100, 0.001, 100001])
def test_invalid_amount(wallet, amount):
    sender, receiver = wallet
    response = send_transfer(sender, receiver, amount)
    assert response.status_code == 422, response.text


def test_self_transfer(wallet):
    sender, _ = wallet
    response = send_transfer(sender, sender, 1)
    assert response.status_code == 400, response.text


def test_nonexistent_account(wallet):
    sender, _ = wallet
    response = send_transfer(sender, str(uuid.uuid4()), 1)
    assert response.status_code == 404, response.text


def test_rejected_transfer_preserves_balances(wallet):
    sender, receiver = wallet

    before = httpx.get(
        BASE + "/accounts", headers=HEADERS
    ).json()

    response = send_transfer(sender, receiver, 99999)
    assert 400 <= response.status_code < 500

    after = httpx.get(
        BASE + "/accounts", headers=HEADERS
    ).json()

    assert before == after


@pytest.mark.parametrize("endpoint", [
    "/accounts",
    "/transfers",
    "/files",
])
def test_unauthorized_write(endpoint):
    if endpoint == "/accounts":
        kwargs = {"json": {
            "owner_name": "Unauthorized",
            "initial_balance": 10,
        }}
    elif endpoint == "/transfers":
        kwargs = {"json": {
            "from_account": str(uuid.uuid4()),
            "to_account": str(uuid.uuid4()),
            "amount": 1,
        }, "headers": {
            "Idempotency-Key": str(uuid.uuid4())
        }}
    else:
        kwargs = {"files": {
            "file": ("test.txt", b"Unauthorized")
        }, "params": {"owner_name": "Unauthorized"}}

    response = httpx.post(
        BASE + endpoint, timeout=30, **kwargs
    )
    assert response.status_code == 401, response.text


def test_empty_file():
    response = httpx.post(
        BASE + "/files",
        headers=HEADERS,
        params={"owner_name": "EdgeTest"},
        files={"file": ("empty.txt", b"")},
        timeout=30,
    )
    assert 400 <= response.status_code < 500


def test_oversized_file():
    response = httpx.post(
        BASE + "/files",
        headers=HEADERS,
        params={"owner_name": "EdgeTest"},
        files={
            "file": (
                "oversized.bin",
                b"x" * (5 * 1024 * 1024 + 1),
            )
        },
        timeout=30,
    )
    assert 400 <= response.status_code < 500

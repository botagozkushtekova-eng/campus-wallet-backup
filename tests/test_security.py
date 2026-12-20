import os
import uuid

import httpx
import pytest

BASE = os.getenv("API_URL", "http://localhost:8000")
TOKEN = os.environ["ADMIN_TOKEN"]

FAKE_ID = str(uuid.uuid4())

PROTECTED_ENDPOINTS = [
    "/accounts",
    "/files",
    f"/transfers/{FAKE_ID}",
    f"/ledger/{FAKE_ID}",
    f"/files/{FAKE_ID}",
    f"/files/{FAKE_ID}/download/original",
]


@pytest.mark.parametrize("endpoint", PROTECTED_ENDPOINTS)
def test_missing_token(endpoint):
    response = httpx.get(BASE + endpoint, timeout=30)
    assert response.status_code == 401


@pytest.mark.parametrize("endpoint", PROTECTED_ENDPOINTS)
def test_invalid_token(endpoint):
    response = httpx.get(
        BASE + endpoint,
        headers={"X-Admin-Token": "invalid-token"},
        timeout=30,
    )
    assert response.status_code == 401


def test_public_health():
    response = httpx.get(BASE + "/health", timeout=30)
    assert response.status_code == 200


def test_authorized_accounts():
    response = httpx.get(
        BASE + "/accounts",
        headers={"X-Admin-Token": TOKEN},
        timeout=30,
    )
    assert response.status_code == 200


def test_authorized_files():
    response = httpx.get(
        BASE + "/files",
        headers={"X-Admin-Token": TOKEN},
        timeout=30,
    )
    assert response.status_code == 200

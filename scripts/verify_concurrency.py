import os
import uuid
import threading
from decimal import Decimal
from concurrent.futures import ThreadPoolExecutor

import httpx

BASE = "http://localhost:8000"
HEADERS = {"X-Admin-Token": os.environ["ADMIN_TOKEN"]}

print("B3 - CONCURRENT OVERDRAFT EXPERIMENT")
print("RUN_ID:", os.environ["RUN_ID"])


def account(balance):
    r = httpx.post(
        BASE + "/accounts",
        headers=HEADERS,
        json={
            "owner_name": "B3-" + uuid.uuid4().hex[:12],
            "initial_balance": balance,
        },
        timeout=30,
    )
    assert r.status_code == 201, r.text
    return r.json()["account_id"]


sender = account(100)
receivers = [account(0), account(0)]

barrier = threading.Barrier(2)
keys = [str(uuid.uuid4()), str(uuid.uuid4())]


def transfer(i):
    barrier.wait(timeout=10)
    return httpx.post(
        BASE + "/transfers",
        headers={
            **HEADERS,
            "Idempotency-Key": keys[i],
        },
        json={
            "from_account": sender,
            "to_account": receivers[i],
            "amount": 80,
        },
        timeout=30,
    )


with ThreadPoolExecutor(max_workers=2) as pool:
    responses = list(pool.map(transfer, range(2)))

for i, r in enumerate(responses):
    print(f"Request {i+1}: HTTP {r.status_code}")
    print(r.text)

success = [
    i for i, r in enumerate(responses)
    if r.status_code == 201
]

assert len(success) == 1, "Expected exactly one success"

winner = success[0]
loser = 1 - winner

assert 400 <= responses[loser].status_code < 500

transfer_id = responses[winner].json()["transfer_id"]

replay = httpx.post(
    BASE + "/transfers",
    headers={
        **HEADERS,
        "Idempotency-Key": keys[winner],
    },
    json={
        "from_account": sender,
        "to_account": receivers[winner],
        "amount": 80,
    },
    timeout=30,
)

assert replay.status_code == 200, replay.text
assert replay.json()["transfer_id"] == transfer_id

print("PASS: Idempotent replay returned same transfer")

r = httpx.get(
    BASE + "/accounts",
    headers=HEADERS,
    timeout=30,
)
r.raise_for_status()

balances = {
    a["account_id"]: Decimal(str(a["balance"]))
    for a in r.json()
}

assert balances[sender] == Decimal("20")
assert balances[receivers[winner]] == Decimal("80")
assert balances[receivers[loser]] == Decimal("0")

total = sum(
    balances[a] for a in [sender, *receivers]
)

assert total == Decimal("100")

print("Sender balance:", balances[sender])
print("Receiver 1:", balances[receivers[0]])
print("Receiver 2:", balances[receivers[1]])
print("Combined balance:", total)

r = httpx.get(
    BASE + "/ledger/" + transfer_id,
    headers=HEADERS,
    timeout=30,
)
r.raise_for_status()

entries = r.json()
print("Ledger:", entries)

assert len(entries) == 2

assert {e["direction"] for e in entries} == {
    "DEBIT", "CREDIT"
}

assert all(
    Decimal(str(e["amount"])) == Decimal("80")
    for e in entries
)

print("PASS: Exactly one successful transfer")
print("PASS: No overdraft")
print("PASS: Total balance preserved")
print("PASS: Two matching ledger entries")
print("B3 EXPERIMENT PASSED")

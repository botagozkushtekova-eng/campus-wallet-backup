import os
import sys
import hashlib
from datetime import datetime, timezone

import boto3
import httpx
import psycopg

run_id = os.environ["RUN_ID"]
token = os.environ["ADMIN_TOKEN"]
base = "http://localhost:8000"
results = []


def check(name, condition, detail=""):
    passed = bool(condition)
    results.append(passed)
    print(f"[{'PASS' if passed else 'FAIL'}] {name}: {detail}")


print("=" * 65)
print("CAMPUS WALLET — SYSTEM INTEGRITY AUDITOR")
print("RUN_ID:", run_id)
print("UTC:", datetime.now(timezone.utc).isoformat())
print("=" * 65)

try:
    r = httpx.get(base + "/health", timeout=15)
    check("API health", r.status_code == 200)
    check("RUN_ID", r.json().get("run_id") == run_id)

    r = httpx.get(base + "/dashboard/metrics", timeout=15)
    check("Unauthorized dashboard access", r.status_code == 401)

    r = httpx.get(
        base + "/dashboard/metrics",
        headers={"X-Admin-Token": token},
        timeout=15,
    )
    check("Authorized dashboard access", r.status_code == 200)

    with psycopg.connect(os.environ["DATABASE_URL"]) as conn:
        with conn.cursor() as cur:
            cur.execute("SET TRANSACTION READ ONLY")

            cur.execute("SELECT COUNT(*) FROM yb_servers()")
            nodes = cur.fetchone()[0]
            check("Database nodes", nodes == 3, nodes)

            cur.execute("""
                SELECT COUNT(*), COALESCE(SUM(balance),0)
                FROM accounts WHERE run_id=%s
            """, (run_id,))
            accounts, balance = cur.fetchone()
            print(f"[INFO] Accounts: {accounts}")
            print(f"[INFO] Total balance: {balance:.2f}")

            cur.execute("""
                SELECT COUNT(*) FROM accounts
                WHERE run_id=%s AND balance<0
            """, (run_id,))
            n = cur.fetchone()[0]
            check("No negative balances", n == 0, n)

            cur.execute("""
                SELECT COUNT(*) FROM (
                    SELECT t.transfer_id
                    FROM transfers t
                    LEFT JOIN ledger_entries l
                        ON l.transfer_id=t.transfer_id
                    WHERE t.run_id=%s
                    GROUP BY t.transfer_id,t.amount,
                             t.from_account,t.to_account
                    HAVING COUNT(l.entry_id)<>2
                    OR COUNT(*) FILTER (
                        WHERE l.direction='DEBIT'
                        AND l.amount=t.amount
                        AND l.account_id=t.from_account
                    )<>1
                    OR COUNT(*) FILTER (
                        WHERE l.direction='CREDIT'
                        AND l.amount=t.amount
                        AND l.account_id=t.to_account
                    )<>1
                ) violations
            """, (run_id,))
            n = cur.fetchone()[0]
            check("Double-entry consistency", n == 0, n)

            cur.execute("""
                SELECT COUNT(*) FROM (
                    SELECT idempotency_key FROM transfers
                    WHERE run_id=%s
                    GROUP BY idempotency_key
                    HAVING COUNT(*)>1
                ) duplicates
            """, (run_id,))
            n = cur.fetchone()[0]
            check("Unique idempotency keys", n == 0, n)

            cur.execute("""
                SELECT COUNT(*) FROM transfers t
                LEFT JOIN files f ON f.transfer_id=t.transfer_id
                WHERE t.run_id=%s AND (
                    f.file_id IS NULL
                    OR f.original_key IS NULL
                    OR t.status<>'RECEIPT_READY'
                )
            """, (run_id,))
            n = cur.fetchone()[0]
            check("Receipt completeness", n == 0, n)

            cur.execute("""
                SELECT j.status,COUNT(*)
                FROM backup_jobs j
                JOIN files f ON f.file_id=j.file_id
                WHERE f.run_id=%s GROUP BY j.status
            """, (run_id,))
            jobs = dict(cur.fetchall())
            print("[INFO] Backup jobs:", jobs)
            check(
                "All backup jobs verified",
                jobs.get("VERIFIED", 0)>0
                and all(k=="VERIFIED" for k in jobs),
                jobs,
            )

            cur.execute("""
                SELECT f.backup_key,f.sha256
                FROM files f
                JOIN backup_jobs j ON j.file_id=f.file_id
                WHERE f.run_id=%s AND j.status='VERIFIED'
                ORDER BY f.created_at DESC LIMIT 5
            """, (run_id,))
            samples = cur.fetchall()

    s3 = boto3.client(
        "s3",
        endpoint_url=os.environ["S3_ENDPOINT_URL"],
    )
    bucket = os.environ["S3_BUCKET"]

    s3.head_bucket(Bucket=bucket)
    check("MinIO availability", True)

    matched = 0
    for key, expected in samples:
        obj = s3.get_object(Bucket=bucket, Key=key)
        with obj["Body"] as body:
            actual = hashlib.sha256(body.read()).hexdigest()
        matched += actual == expected

    check(
        "Sample backup integrity",
        bool(samples) and matched == len(samples),
        f"{matched}/{len(samples)} matching",
    )

except Exception as exc:
    check("Audit execution", False, type(exc).__name__)

print("=" * 65)
print(f"RESULT: {sum(results)}/12 checks passed")
passed = len(results) == 12 and all(results)
print("SYSTEM STATUS:", "AUDIT PASSED" if passed else "AUDIT FAILED")
print("=" * 65)

sys.exit(0 if passed else 1)

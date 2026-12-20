# Campus Wallet Backup and Recovery

## Project Information

- Student: Kushtekova Botagoz
- Student ID: s23070225
- RUN_ID: CWFB-Botagoz-RUN01
- Final release tag: final-release

## 1. Project Overview

Campus Wallet Backup and Recovery is a distributed
wallet application designed to demonstrate financial
transaction consistency, receipt backup and recovery,
fault tolerance and persistent storage.

The system supports account creation, wallet transfers,
ledger tracking, file uploads, automated backup,
receipt restoration and recovery after service failures.

## 2. Technology Stack

- Python 3.12
- FastAPI 0.115.12
- YugabyteDB 2026.1.3.2-b1
- MinIO S3-compatible object storage
- Psycopg 3.2.9
- Boto3 1.38.23
- Docker and Docker Compose
- Pytest 8.3.5
- HTTPX 0.28.1

## 3. System Architecture

The cluster deployment consists of seven services:

| Service | Responsibility |
|---|---|
| api | REST API and wallet operations |
| yb1 | YugabyteDB node 1 |
| yb2 | YugabyteDB node 2 |
| yb3 | YugabyteDB node 3 |
| minio | S3-compatible object storage |
| backup-worker-1 | Background backup processing |
| backup-worker-2 | Background backup processing |

The application uses YugabyteDB for financial records
and MinIO for file and receipt storage.

Background workers process backup tasks using
configurable worker identifiers and lease durations.

## 4. Prerequisites

- Docker Engine or Docker Desktop
- Docker Compose v2
- Git
- curl
- Sufficient CPU, RAM and disk space

The experimental environment used a Kali Linux VM
with 8 CPUs and 7.7 GiB RAM.

## 5. Deployment Guide

### 5.1 Obtain the project

Extract the supplied ZIP archive or clone the
supplied Git bundle:

    git clone campus-wallet-backup.bundle campus-wallet-backup
    cd campus-wallet-backup
    git checkout final-release

### 5.2 Configure environment variables

For a new deployment only:

    cp .env.example .env
    chmod 600 .env

Edit .env and configure:

- RUN_ID
- ADMIN_TOKEN
- S3_BUCKET
- AWS_ACCESS_KEY_ID
- AWS_SECRET_ACCESS_KEY

Replace example credentials with secure values.

Keep the actual .env file private.
Do not commit it to Git.

### 5.3 Start the cluster

    docker compose --profile cluster up -d --build

### 5.4 Check running services

    docker compose --profile cluster ps

The cluster profile starts seven services.

### 5.5 Verify API health

    curl -i http://localhost:8000/health

Expected result: HTTP 200 OK after initialization.

If services are still initializing, wait and retry.

### 5.6 Inspect service logs

    docker compose logs --tail=50 api
    docker compose logs --tail=50 backup-worker-1
    docker compose logs --tail=50 backup-worker-2

### 5.7 Access the interfaces

- API: http://localhost:8000
- Swagger documentation: http://localhost:8000/docs
- YugabyteDB interface: http://localhost:15433
- MinIO API: http://localhost:9000
- MinIO console: http://localhost:9001

Use the credentials configured in .env.

## 6. API Endpoints

| Method | Endpoint | Purpose |
|---|---|---|
| GET | /health | Service health |
| POST | /accounts | Create an account |
| GET | /accounts | List accounts |
| POST | /transfers | Execute a wallet transfer |
| GET | /transfers/{transfer_id} | Retrieve transfer |
| GET | /ledger/{transfer_id} | Retrieve ledger records |
| POST | /files | Upload a file |
| GET | /files | List files |
| GET | /files/{file_id} | Retrieve file metadata |
| GET | /files/{file_id}/download/{copy_kind} | Download a copy |
| POST | /files/{file_id}/restore | Restore a file |

Use Swagger documentation to inspect request schemas
and authentication requirements.

## 7. Financial Consistency

The wallet implementation uses database transactions,
ledger records and idempotency keys to protect
financial consistency.

Repeated transfer requests with the same idempotency
key are handled without repeating the financial
operation.

Integration tests and SQL reconciliation are used
to verify the consistency of wallet operations.

## 8. Backup and Recovery

The system stores files and transaction receipts
in S3-compatible object storage.

Background workers process backup operations.
The restoration endpoint supports recovery of files
from backup copies.

The project evaluates recovery after file loss,
worker interruption and database service failures.

## 9. Persistent Storage

Docker named volumes preserve database and object
storage data independently of container lifetimes.

Configured volumes:

- yb1-data
- yb2-data
- yb3-data
- minio-data

To recreate containers while preserving volumes:

    docker compose --profile cluster up -d --force-recreate

To stop the application:

    docker compose --profile cluster stop

To remove containers while retaining named volumes:

    docker compose --profile cluster down

WARNING: Do not use docker compose down -v
unless permanent deletion of stored data is intended.

Use the same Docker Compose project name when
redeploying an existing environment.

## 10. Integration Testing

Run the integration test suite inside the API container:

    docker compose exec api python -m pytest -q tests/

Tests should be executed against a dedicated test
environment because they may create accounts and
transactions.

Recorded experimental result:

- 6 tests passed
- 0 tests failed

## 11. Performance Evaluation

The performance experiment used 50 transfer requests
per concurrency level, a transfer amount of 1.00
and unique idempotency keys.

| Clients | Requests | Time (s) | Requests/s | Median (ms) | P95 (ms) | Errors |
|---:|---:|---:|---:|---:|---:|---:|
| 1 | 50 | 31.76 | 1.57 | 570.85 | 1134.36 | 0 |
| 5 | 50 | 9.49 | 5.27 | 863.04 | 1399.12 | 0 |
| 10 | 50 | 14.72 | 3.40 | 2213.86 | 5896.00 | 0 |

The highest measured throughput was obtained
with five concurrent clients.

All 150 HTTP requests completed successfully.

The performance script is located at:

    scripts/load_transfers.py

## 12. Final Consistency Results

- Total accounts: 19
- Total system balance: 5530.00
- Successful performance requests: 150
- Failed performance requests: 0
- Inconsistent ledger transfers: 0
- Negative account balances: 0
- Final API health: HTTP 200 OK

These values describe the recorded experimental
deployment, not a newly initialized database.

## 13. Repository Structure

    campus-wallet-backup/
    |-- app/
    |   |-- main.py
    |   |-- worker.py
    |   |-- config.py
    |   |-- db.py
    |   |-- storage.py
    |   |-- schema.sql
    |-- scripts/
    |   |-- load_transfers.py
    |   |-- simulate_loss.py
    |-- tests/
    |   |-- test_integration.py
    |-- evidence/
    |   |-- run_manifest.txt
    |-- docker-compose.yml
    |-- Dockerfile
    |-- requirements.txt
    |-- .env.example
    |-- .gitignore
    |-- README.md

## 14. Experimental Evidence

The evidence directory contains experimental
records, integration test results, reconciliation
queries and performance measurements.

The run_manifest.txt file summarizes the test
environment, deployment configuration, results
and known limitations.

## 15. Known Limitations

- Single-host virtualized deployment.
- Database nodes share the same physical host.
- Limited performance sample size.
- One measured run per concurrency level.
- Increased latency at ten concurrent clients.
- Exact performance bottleneck not isolated.
- No production-scale disaster recovery validation.
- Local development credentials and exposed ports
  require additional security hardening for production.

## 16. Conclusion

The recorded experiments demonstrate successful
wallet transactions, financial consistency,
database recovery and persistent storage under
the tested workload.

The project provides a local experimental platform
for evaluating distributed wallet services and
backup and recovery mechanisms.

## Extended System Enhancements

The excellence-upgrade branch extends the original
Campus Wallet implementation with:

- Conflicting idempotency request detection.
- Authorization for sensitive API endpoints.
- Improved distributed worker coordination.
- Attempt-based lease completion guards.
- Extended financial and security tests.
- Automated system integrity auditing.
- Live operations dashboard.

### Operations Dashboard

Open http://localhost:8000/dashboard in a browser.

Enter the administrator token from the local .env file.
The dashboard retrieves current system metrics every
five seconds.

Sensitive API read and write operations require
the X-Admin-Token header. The health endpoint remains
public.

### Automated Release Validation

Run:

    ./scripts/validate_release.sh

### System Integrity Auditor

Run:

    docker compose exec -T api python scripts/verify_system.py

### Additional Documentation

- docs/ARCHITECTURE.md
- docs/SECURITY.md
- docs/DEMO_GUIDE.md

### Experimental Reproducibility

The original B1-B9 evidence describes the original
verified implementation. Additional experiments
are stored in evidence/EXTRA-* files.

Historical benchmark results must not be interpreted
as measurements of the upgraded implementation.

### Deployment Limitations

This project is designed for a local educational
environment. It does not provide protection against
complete physical host failure or production-grade
identity and access management.

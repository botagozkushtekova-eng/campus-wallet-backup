# Campus Wallet — System Architecture

## Overview

Campus Wallet combines transactional financial
operations with asynchronous receipt generation,
backup verification and file recovery.

## Architecture

```mermaid
flowchart TD
    Client[Client / Operations Dashboard]
    API[FastAPI]
    DB[(YugabyteDB Cluster)]
    W1[Backup Worker 1]
    W2[Backup Worker 2]
    S3[(MinIO Object Storage)]

    Client --> API
    API --> DB
    API --> S3
    W1 --> DB
    W2 --> DB
    W1 --> S3
    W2 --> S3
```

## Financial consistency

- Atomic database transactions
- Row-level account locking
- Double-entry ledger
- Non-negative account balances
- Unique idempotency keys
- Conflicting idempotency payload rejection

## Backup and recovery

1. File or receipt metadata is registered.
2. A backup job is created.
3. An available worker claims the job.
4. The original object's checksum is verified.
5. The object is copied to backup storage.
6. The backup checksum is verified.
7. The job is marked VERIFIED.
8. A verified backup can be used for restoration.

## Distributed reliability

- Three YugabyteDB nodes
- Two asynchronous backup workers
- Time-limited job leases
- Attempt-based completion guards
- Persistent Docker volumes

## Observability

- Public API health endpoint
- Authenticated operations dashboard
- Automated system integrity auditor
- Saved experimental evidence

## Limitations

The deployment uses one physical host.
Database and container redundancy do not protect
against complete host failure.

MinIO is a single storage service.

The integrity auditor samples stored backups.

Lease fencing protects database completion updates,
but does not independently fence external storage writes.

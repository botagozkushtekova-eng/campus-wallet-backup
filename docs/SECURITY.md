# Security Design

## Implemented controls

| Risk | Control |
|---|---|
| Unauthorized API access | Admin token validation |
| Duplicate financial operations | Idempotency keys |
| Conflicting request replay | HTTP 409 rejection |
| Concurrent balance updates | Database row locking |
| Negative balances | Validation and database constraints |
| Inconsistent transactions | Atomic transactions and ledger |
| Corrupted backups | SHA-256 verification |
| Worker interruption | Expiring job leases |
| Stale completion updates | Worker and attempt guards |
| Oversized uploads | File size validation |
| Credential exposure in Git | Local environment configuration |

## Security boundaries

This is an educational local deployment.

Production deployment would additionally require:

- HTTPS and secure network configuration
- Individual user identities and RBAC
- Secure secret management and rotation
- Rate limiting
- Independent off-site backups
- Centralized security monitoring

The administrator token must never appear in
screenshots, reports or committed configuration.

## Verification

Security claims must be supported by actual test
results and experimental evidence.

# Security Policy

## Supported Versions

| Version | Supported |
| --- | --- |
| `2.0.0` (current `master`) | Yes |
| `1.0.0-GOLDEN` | Security fixes via `2.0.0` |
| `< 1.0.0` | No |

## Reporting a Vulnerability

Do **not** open a public issue with unpatched vulnerabilities, `SAFESTACK_API_KEY` values, private keys, or audited host/source dumps.

1. Report vulnerabilities privately to the SafeStack maintainers with:
   - Affected commit (`git rev-parse HEAD`)
   - Reproduction steps
   - Affected trust boundary (`server.py` ingress, `secure_io.py` traversal, `path_guard.py`, `audit_tool.py`, or `key_registry.py`)
   - Minimal remediation proposal (if available)
2. Allow time for verification and fix before public disclosure.

## Certification & Audit Boundaries

Internal audit reports (`AUDIT_REPORT*.md`, `docs/SECURITY_AUDIT_*.pdf`, `GOLDEN_HASH_REGISTRY.json`) document internal verification and integrity checks; they do **not** constitute an independent third-party security certification.

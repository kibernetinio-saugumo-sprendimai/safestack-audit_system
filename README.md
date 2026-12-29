<p align="center">
  <img src="docs/banner.svg" alt="SafeStack Sovereign Governance Kernel" width="100%" />
</p>

# SafeStack: Sovereign Governance Kernel (`v2.0.0`)

> **Release status:** `TECHNICAL_PREVIEW` (internal verified core) — see [`LICENSE`](LICENSE) and [`SECURITY.md`](SECURITY.md). Internal audit reports and golden hash registries document internal integrity checks and do **not** constitute an independent third-party security certification.

SafeStack is a local, model-assisted code audit system for Python and Bash projects on POSIX systems. It reads source code under a configured audit root using directory-relative, no-follow (`O_NOFOLLOW`) filesystem operations, analyzes it via a local Ollama service, and writes draft findings and proposed replacement files for human review. **It never modifies or deploys changes to the audited project.**

---

## Architecture & Trust Boundaries

<p align="center">
  <img src="docs/architecture.svg" alt="SafeStack Architecture and Trust Boundaries" width="100%" />
</p>

---

## Security Controls

| Layer | Module | Enforcement |
| :--- | :--- | :--- |
| **API Ingress** | `server.py` | Binds `127.0.0.1:8000` by default. Constant-time `X-API-Key` validation against `SAFESTACK_API_KEY`. Streamed `64 KiB` body cap across `POST`/`PUT`/`PATCH` before JSON parsing (`413`). Single-slot execution lock (`429`). Defensive HTTP headers (`nosniff`, `DENY`, `no-store`). |
| **Filesystem I/O** | `secure_io.py`, `app.py` | Directory-descriptor (`dir_fd`) traversal with `O_NOFOLLOW` and `O_NONBLOCK`. Rejects symlinks, hardlinks (`st_nlink != 1`), FIFOs, and mutated files. Owner-only runtime directories (`0700`) and atomic private writes (`0600`). |
| **Protocol & Filter** | `strict_mode.py`, `quarantine_engine.py` | Strict JSON parsing (rejects duplicate keys and non-finite numbers), per-role schema enforcement, HTTP/HTTPS-only loopback destination filter, SHA-256 hash-chain verification, and automatic quarantine of invalid outputs. |
| **Protected Zones** | `path_guard.py` | Anchored to `APP_ROOT` (CWD-independent) with case-insensitive matching across all core security modules, governance policies, canon, and `SHA256SUMS`. |
| **Deployment Audit** | `audit_tool.py` | Validates `SAFESTACK_CANON_DEPLOYMENT.json` with strict JSON parsing, bounded non-blocking regular-file reads, and exact allowlisted read-only host commands (`ufw status`, `sshd -T`) without a shell. |
| **Key Registry** | `key_registry.py` | Isolated Ed25519 per-project signing keys (`safestack.project-signature.v2`) bound to artifact hash, registry ID, and project ID. Descriptor-scoped `0600` secret writes with `O_NOFOLLOW` and bounded 32-byte key reads. |

> **Important Boundaries:**
> - Reports include an **unsigned** SHA-256 integrity digest; this digest does not authenticate an author.
> - Runtime trust labels are workflow metadata; agent functions share one process, and output text filters are not OS-level network isolation.
> - Model-generated findings and proposed replacements always require independent human review before use.

---

## Secrets & Key Hygiene

- **Never commit** `.env` files, `SAFESTACK_API_KEY` values, `*.key`, `*.pem`, `*.p12`, or private key material into Git, issues, logs, or chat.
- `.gitignore` explicitly blocks environment files, private keys, certificates, API key artifacts, runtime sessions, SQLite state, and forensic logs.
- Keep the Ed25519 root private key and every project private key **offline and outside the repository**.
- Distribute the 32-byte raw `root.pub` trust pin through an independent trusted channel. Never extract a trust pin from the registry you are verifying.

---

## Getting Started

### Prerequisites
- POSIX OS (Linux / macOS) with Python 3.10+
- Local [Ollama](https://ollama.com/) service on `127.0.0.1:11434` with `llama3` available

### Installation
```bash
git clone https://github.com/kibernetinio-saugumo-sprendimai/safestack-audit_system.git
cd safestack-audit_system
python3 -m venv .venv
. .venv/bin/activate
pip install -r requirements.txt
export SAFESTACK_API_KEY="$(python3 -c 'import secrets; print(secrets.token_urlsafe(32))')"
```

### Running an Audit
Start the API server (optionally set `SAFESTACK_AUDIT_ROOT` to restrict the allowed source tree; defaults to the repository directory):

```bash
.venv/bin/python server.py
```

Submit an audit request from another terminal:

```bash
curl -H "X-API-Key: $SAFESTACK_API_KEY" \
     -H "Content-Type: application/json" \
     -d '{"task":"audit path/to/project"}' \
     http://127.0.0.1:8000/ask
```

### Input Bounds & Outputs
- **Limits:** At most `100` `.py`/`.sh` files, `24 KB` per file and total, `10,000` directory entries, and `64 KB` model request payload. Oversized, unsafe, or changing source trees halt fail-closed without a report.
- **Excluded directories:** `.git`, `venv`, `.venv`, `__pycache__`, `node_modules`, `runtime`, `generated_code`.
- **Outputs:** Stored privately under `runtime/` (`runtime/sessions/<run_id>/report.md`, `runtime/LATEST_AUDIT_REPORT.md`, and `runtime/sessions/<run_id>/generated/`). Ephemeral SQLite checkpoints are deleted after each API run.
- **Status semantics:** `failed` means the workflow halted; `success` means a draft report was generated (not a security certification).

---

## Per-Project Ed25519 Key Registry

`key_registry.py` manages isolated Ed25519 project signing keys so revoking one project never affects another:

```bash
# Initialize root keypair and signed public registry (refuses existing/overlapping paths)
.venv/bin/python key_registry.py init-root \
  --registry public-project-keys.json \
  --private-out /offline/root.key \
  --public-out /trusted/root.pub

# Export public trust pin from an existing offline root private key
.venv/bin/python key_registry.py export-root-public \
  --root-private /offline/root.key \
  --public-out /trusted/root.pub

# Provision a project key
.venv/bin/python key_registry.py add-project \
  --registry public-project-keys.json \
  --root-private /offline/root.key \
  --project-id project-001 \
  --private-out /offline/project-001.key

# Verify registry against independently trusted root pin
.venv/bin/python key_registry.py verify \
  --registry public-project-keys.json \
  --root-public /trusted/root.pub

# Sign and verify an artifact (safestack.project-signature.v2)
.venv/bin/python key_registry.py sign-artifact \
  --registry public-project-keys.json \
  --project-private /offline/project-001.key \
  --project-id project-001 \
  --artifact release.tar \
  --signature-out release.tar.sig.json \
  --root-public /trusted/root.pub

.venv/bin/python key_registry.py verify-artifact \
  --registry public-project-keys.json \
  --artifact release.tar \
  --signature release.tar.sig.json \
  --root-public /trusted/root.pub

# Revoke a single project key
.venv/bin/python key_registry.py revoke-project \
  --registry public-project-keys.json \
  --root-private /offline/root.key \
  --project-id project-001
```

> A pinned root public key verifies authenticity, not freshness: always distribute the latest trusted signed registry so revocations cannot be bypassed with an older snapshot.

---

## Deployment Canon Audit & Forensics

```bash
# Run host deployment compliance checks against the bundled canon
.venv/bin/python audit_tool.py SAFESTACK_CANON_DEPLOYMENT.json

# Inspect the latest private quarantine records locally
.venv/bin/python tools/forensic_view.py
```

The deployment canon checks OpenSSH global effective settings via `sshd -T` and firewall status via `ufw status` (no shell). Failed commands, inaccessible files, invalid text, and malformed rules never satisfy an expected-negative check.

---

## Local Verification & Development

```bash
.venv/bin/pip install -r requirements-dev.txt
.venv/bin/pip check
.venv/bin/python -m compileall -q -x '(^|/)(\.venv|venv|runtime|__pycache__)(/|$)' .
.venv/bin/python -m unittest discover -v
.venv/bin/python sovereign_chaos_test.py
.venv/bin/python test_core.py
.venv/bin/python test_airgap.py
.venv/bin/python test_airgap_full.py
.venv/bin/python priority_3_hash_chain_audit.py
.venv/bin/python priority_4_immutability_test.py
.venv/bin/python priority_7_lockdown_test.py
.venv/bin/pip-audit
shasum -a 256 -c SHA256SUMS  # Linux: sha256sum --check SHA256SUMS
```

Automated regressions run fully offline with temporary source trees, generated test keys, and mocked model replies. `constraints.txt` enforces patched minimum versions for transitive dependencies.

---

## Historical Artifacts & Compliance Notes

- `SHA256SUMS` tracks checksums of current repository files; `GOLDEN_HASH_REGISTRY.json` is an archived historical baseline. Neither is a cryptographic signature or independent author trust anchor.
- Legacy `AUDIT_REPORT.md` and `AUDIT_REPORT_EN.md` documents record earlier checks and do not certify subsequent changes.
- Legacy governance documents under `governance/policy_bundle/` define policy context loaded by the audit workflow and are not formal verification proofs.

---

**License:** Sovereign SafeStack Protocol

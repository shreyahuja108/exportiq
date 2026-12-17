# Security review

## Intended environment

Private local education with public economic inputs and hypothetical scenarios. The application has no end-user identities, tenant isolation or user-level authorization. No service was published. Do not enter real customer, buyer or invoice details.

| Area | Controls and limitations |
|---|---|
| HTTP | Vite and Nginx proxy same-origin calls. FastAPI grants no cross-origin permissions. POST requires JSON. Body checks enforce 16 KiB including streamed requests. Nginx also limits request size and sets a restrictive content policy for the SPA. API responses include no-store, frame denial, content sniffing protection, no-referrer, request IDs and timing. |
| Abuse | Per-process fixed 60-second windows allow 240 requests per client by default. REQUESTS_PER_MINUTE overrides this. At most 4,096 client entries are retained. Proxy addresses may share a window. Multiple workers do not share counters. Add trusted ingress limits, timeouts and identity controls before wider use. |
| Secrets | Keep .env private, untracked and out of images. Configuration examples contain no keys. Access logs are disabled in launch commands. Application logs record route templates, timings and failure classes. SQLAlchemy hides statement parameters. Never log provider headers or echo environment dumps. Protect private container environments from infrastructure users. |
| Database | The dedicated Compose bootstrap job has privileged setup credentials. Its web counterpart receives a separate reader credential restricted to active observations, batches, the active pointer, run metadata and a digest-scoped function for successful archives. It cannot directly select the archive table or modify observations. Local SQLite and default single-process startup retain write privileges. File access controls matter. |
| Data | Publisher adapters use fixed endpoints, schema checks, finite values, limited ZIP extraction and retry rules. Requests still buffer responses in memory. Integrity digests identify stored bytes but do not authenticate publishers. Database owners can bypass archive triggers. |
| Analyst | Only token-authorized private requests can invoke configured ranking. The token does not authenticate other endpoints. Default and demo modes have no paid calls. Provider results cannot supply arbitrary claims. See [AI architecture](AI_ARCHITECTURE.md). |
| Delivery | Pinned dependencies, pip check, pip-audit, npm audit, detect-secrets and CI checks cover known issues and likely secret patterns. Scanners miss some findings. Container images and CI actions still use mutable tags. Review and pin digests before broader distribution. |

## Isolation for a future demonstration

Set PUBLIC_DEMO=true and INIT_SCHEMA=false with a preloaded database and a dedicated reader role. Remove provider and writer credentials. The API guard allows only GET under /api and denies pipeline monitoring, vintage queries and revision history. The analyst, financial scenario POSTs, OpenAPI and administrative surfaces are unavailable. The full private UI retains links to blocked tools. Create a reduced build and an explicit path allowlist at an authenticated HTTPS reverse proxy before any public demo. Restrict outbound access, protect backups, monitor failures and budget resource use. Never expose the ingestion command or database administration.

## Repeat local audits

```bash
.venv/bin/python -m pip check
npm --prefix frontend audit
python3 -m venv .local/audit
.local/audit/bin/python -m pip install pip-audit detect-secrets
.local/audit/bin/pip-audit --disable-pip --no-deps -r requirements-dev.txt
PATH="$PWD/.local/audit/bin:$PATH" scripts/scan.sh
```

The dependency audit checks exact pins including transitive packages. The secret scan checks Git paths and nonignored new files without printing matches. It excludes ignored files and past commits. Audit jobs require registry access. Review findings before updating locks and rerun the complete verification suite.

## Archive boundary and review scope

PostgreSQL migration 3 installs public.exportiq_archive(text) with a fixed pg_catalog search path, schema-qualified relations and no dynamic SQL. PUBLIC execute is revoked in the migration transaction. Only the private reader receives an explicit execution grant during provisioning. It can obtain compressed public data for a digest with a successful run. This is an intentional extension of historical read capability. It receives no direct archive SELECT or write grant. Keep the function owner and public schema trusted. SQLite file ownership remains the practical security boundary.

Requests use a consistent read transaction. Structured logs omit submitted questions, evidence payloads and credentials. Historical lookup verifies bytes but places no decompression limit on trusted local archives. Existing guards do not provide identity controls. The private UI uses server-owned indicator codes and fixed provider URLs instead of turning arbitrary archive strings into links. CI scopes Compose names to the job, uses ephemeral database passwords, and registers cleanup traps. Scanner results cover package advisories at execution time and heuristic secret matches in the scanned working tree. They do not cover the safety of container images, mutable action tags, ignored files, history or arbitrary provider content.

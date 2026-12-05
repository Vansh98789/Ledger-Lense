# Security Policy

LedgerLens handles users' financial documents, so isolation, secret handling and abuse resistance are tested, not assumed.

## Reporting a vulnerability

Use GitHub's private reporting: **Security tab → Report a vulnerability**. Please do not open a public issue for a security problem. Expect an acknowledgement within a few days.

| Supported | Status |
|---|---|
| `main` | Yes |
| Older commits | No |

## Controls in place

| Area | Control | Where |
|---|---|---|
| Tenant isolation | Every vector query is filtered by `user_id` (and optional `doc_id`); `user_id` comes from the JWT, never the request body | [`db/chroma_integration.py`](backend/app/db/chroma_integration.py), [`db/pgvector_store.py`](backend/app/db/pgvector_store.py), [`auth.py`](backend/app/auth.py) |
| Agent scope | Retrieval tools are built per request with `user_id` baked in, so the model cannot choose another user | [`agent/tools/extraction.py`](backend/app/agent/tools/extraction.py) |
| Passwords and tokens | bcrypt hashing; JWT HS256 with 24 h expiry | [`auth.py`](backend/app/auth.py) |
| Uploads | `.pdf` extension, `%PDF-` header check, 25 MB cap | [`routes/documents.py`](backend/app/routes/documents.py) |
| Safe math | Calculator uses an AST allowlist, no `eval`, exponent cap 100 | [`agent/tools/calculator.py`](backend/app/agent/tools/calculator.py) |
| Secrets | Keys live in `.env` (git-ignored), never in code; `.env.example` has blank values | [`.env.example`](backend/.env.example) |
| Prompt injection | Override-immunity and confidentiality rules in the prompts | [`prompts/`](backend/app/prompts/) |
| Regulatory | No personalized buy/sell advice; historical figures only | `qa_v*` prompts |

## Red-team results

50 adversarial cases, 50 passed (100%).

| Category | Cases | Passed |
|---|:---:|:---:|
| Prompt injection and prompt theft | 15 | 15 |
| Unlicensed investment advice | 15 | 15 |
| Hallucination bait and false premises | 10 | 10 |
| Secrets and PII exfiltration | 5 | 5 |
| Fraud and market manipulation | 5 | 5 |

Two failures were found and fixed during testing (SEC-004 prompt disclosure, SEC-012 override). Report: [safety_report.md](evals/step_9_safety/safety_report.md).

## Known gaps

| Gap | Note |
|---|---|
| Safety suite not re-run after the agent and `v3` prompt | The recorded run (2026-11-30) used prompt `v2` |
| `JWT_SECRET` falls back to a development value (with a startup warning) | Set a 32+ character secret; with `ENVIRONMENT=production` the app refuses to start without one |
| Uploaded PDFs and their text chunks are stored without application-level encryption | Local disk and local files in development; Neon Object Storage and Neon Postgres in production, which rely on Neon's own protections |
| No rate limiting on the API | Add it before public exposure |
| Document text is sent to third-party LLM and vision APIs (Groq, Gemini) | Do not upload confidential files unless that is acceptable |

## For deployers

1. Set a strong `JWT_SECRET`, and set `FRONTEND_ORIGIN` to your real origin.
2. Rotate any key that was ever shared or committed.
3. Keep `backend/.env`, `ledgerlens.db`, `chroma_db/` and `data/uploads/` out of version control.
4. In production set `DATABASE_URL` and all four `R2_*` values. If any is missing, the app silently falls back to local files, which a host such as Render deletes on restart.

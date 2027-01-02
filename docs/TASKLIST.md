# ClearSignal Test Targets — Task List

**Rule:** Deliver a working vertical slice early. Do not write all specifications before the server can serve one API and pass one ClearSignal run.

Legend: `- [ ]` Not started · `- [x]` Complete

## Phase 0 — Decisions and repository

- [x] Repository name: `api-workbench-sandbox` (decided).
- [x] Select Python + FastAPI, served by Uvicorn.
- [x] Confirm OpenAPI versions for the `ok` API: both. `specs/ok.yaml` stays 3.0.3; a small 3.1 variant is added (see "OpenAPI 3.1 variant" below). Decided 2026-11-22.
- [x] Confirm fixed test credentials for bearer, basic, and API-key examples: `test-token`, `admin-token`, `test-user`/`test-pass`, `test-api-key` (confirmed 2026-11-22).
- [x] Operation target: 60 to 70 operations (decided; source proposal was 80–120).
- [x] Decide where the expected-results file lives and how it relates to the ClearSignal check catalog: `expectations/<family>.yaml`, check IDs from the catalog, kept in step by the nightly CI leg against `api-workbench@main` (decided 2026-11-22).
- [x] Python 3.13.1 (decided).
- [x] Dependency management: `uv` (`pyproject.toml` + committed `uv.lock`; decided).
- [x] Create the standalone repository (`api-workbench-sandbox`).
- [x] Add `README.md` (stub), `docs/PRD.md`, `docs/TASKLIST.md`, and `CLAUDE.md`.

**Exit criteria:** Decisions that affect project structure are recorded; repository exists.

## Phase 1 — Server skeleton (first vertical slice)

- [x] Create a Python application using FastAPI.
- [x] Configure Uvicorn as the ASGI server and define the local run command.
- [x] Add a minimal dependency manifest with FastAPI, Uvicorn, Pydantic, and test dependencies only as needed.
- [x] Create one application process and one HTTP listener.
- [x] Read `PORT` (default `8080`) and `HOST` (local default `127.0.0.1`).
- [x] Implement `GET /ok/health`.
- [x] Implement `GET /contract-fail/health`.
- [x] Implement `GET /conform-fail/health`.
- [x] Implement serving of `/ok/openapi.yaml`.
- [x] Implement serving of `/contract-fail/openapi.yaml`.
- [x] Implement serving of `/conform-fail/openapi.yaml`.
- [x] Implement `PUBLIC_BASE_URL` handling for OpenAPI `servers` values.
- [x] Add a generic in-memory store helper (create, get, update, delete, list).
- [x] Protect shared store mutations with `asyncio.Lock` or an equivalent concurrency-safe mechanism.
- [x] Use async handlers and `asyncio.sleep()` for simulated latency; do not block request workers with `time.sleep()`.
- [x] Add pytest/httpx tests for health, spec serving, reset, and one stateful request flow.
- [x] Implement independent per-family stores.
- [x] Implement each `POST <prefix>/__admin/reset` with seed restoration and `204`.
- [x] Protect admin endpoints when `ADMIN_TOKEN` is set.
- [x] Add request logging (method, path, status, duration, API prefix).
- [x] Add graceful shutdown (Uvicorn `timeout_graceful_shutdown`; verified: `docker stop` exits 0 after a clean shutdown).
- [x] Add Dockerfile and verify local container startup (verified: image builds, `clrsig conform` passes on all three families in the container, admin token enforced).
- [x] Run one real ClearSignal command against the local server.

**KT checkpoint:** write `docs/kts/phase-1-server-skeleton.md` and walk through it together. (Done.)

**Exit criteria:** One command starts the server; health/spec/reset work; one end-to-end ClearSignal check works.

## Phase 2 — `ok` baseline API

### First three resources
- [x] Choose three representative resources: products, orders, projects/tasks (decided).
- [x] Hand-write their OpenAPI specification (`specs/ok.yaml`, 21 operations incl. health).
- [x] Implement list and get operations.
- [x] Implement create, update, and delete operations (PUT only; PATCH comes with breadth).
- [x] Add deterministic seed records with stable IDs (sequential, never reused, reset with the store).
- [x] Implement declared success and error response shapes (400, 404, 422 with `{code, message}`).
- [x] Reject missing required fields and wrong input types (400; no type coercion, unknown fields rejected).
- [x] Add one CRUD scenario with variable extraction (`clrsig/scenarios/ok-crud.yaml`).
- [x] Verify `clrsig conform` passes (21/21, plus 28/28 negative probes) with released `clrsig` v0.7.1 (v0.5.0 failed; F-001 and F-002, now closed in `docs/clrsig-findings.md`).
- [x] Verify scenario passes after reset (scenario starts with reset; passes on v0.7.1).
- [x] Verify repeat execution is deterministic (two consecutive runs: 20/20 steps, 29/29 assertions).

**ClearSignal findings:** tracked in `docs/clrsig-findings.md` (F-001, F-002 closed with v0.7.1; F-003 to F-021 closed with v0.8.2 except F-016; F-016 and F-022 closed with v0.8.3; F-023 to F-025 closed with v0.8.4; F-026 to F-032 closed with v0.8.5; F-033 to F-035 closed with v0.8.6). This repo does not work around ClearSignal issues. `conform` needs path-parameter values in `clrsig/environments/ok.yaml` (expected behavior).

### Expand breadth and schema coverage
- [x] Add remaining resource families (customers, payments, invoices, discount codes, notifications, reports, settings, secured examples), kept within the 60 to 70 operation target.
- [x] Add HTTP methods: GET, POST, PUT, PATCH, DELETE, HEAD, OPTIONS (HEAD and OPTIONS on products only; PATCH on all four resources).
- [x] Add path, query, header, and cookie parameters: header (`X-Request-Id`, `Accept-Language`, `If-Match`, `Idempotency-Key`, `X-Client-Id`), required cookie (`theme`), array (form, explode false and true), integer, number, boolean, enum, `date`, `date-time`, `uuid`. `conform` cannot send the cookie or the explode-false array (F-008, F-009); the scenario does.
- [x] Add request-body constraints and formats (email, date, uuid, pattern, min/max, minItems/maxItems, uniqueItems, maxProperties).
- [x] Add response codes, default responses, and status ranges. (Done: 200, 201, 202, 204, 207, 400, 401, 403, 404, 409, 410, 412, 422, 428, 429, 503, `default`, `4XX`, `2XX`.)
- [x] Add response headers: `X-Total-Count`, `Allow`, `ETag`, `Location`, `Retry-After`, `WWW-Authenticate`, `X-RateLimit-*`, `X-Request-Id` (echoed or generated), optional `Cache-Control`.
- [x] Add `$ref`, `allOf`, `oneOf`, `anyOf`, discriminators, nullable/type arrays, maps, and additionalProperties cases. (`nullable` is in the 3.0.3 `ok`; 3.1 type arrays with `null` are in `specs/ok-3.1.yaml`, verified by `expectations/ok-31.yaml`.)
- [x] Add JSON, problem+json (customers), and text/plain (`GET /ok/version`) media types.
- [x] Add bearer, basic, and API-key (header and query) security examples. Verified by `ok-schemas-and-security.yaml`; `conform` authenticates every scheme since v0.8.2 (F-005 closed).
- [x] Add pagination (offset and cursor), filtering, sorting, bulk operations (atomic create, partial delete with 200/207), sub-resources, and actions.
- [x] Add idempotency and ETag/If-Match examples.
- [x] Grow toward the agreed operation target: 65 operations (target 60 to 70).
- [x] Verify every valid operation conforms: `conform` passes 65 of 65 operations with `clrsig` v0.8.2 (v0.7.1 failed `GET /lookup` and `GET /preferences`, F-009 and F-008, closed).

### Light business rules
- [x] Unique-value conflicts (`409`): customer email, case-insensitive, freed by soft delete. (Product SKU and tag name are not modeled.)
- [x] Stock checks (`422`) and stock restoration/decrement behavior: create checks stock, pay takes it, cancelling a paid order gives it back.
- [x] Order state transitions (`409` for illegal transitions): `pay`, `ship`, `deliver`, `cancel` actions; only pending orders are editable.
- [x] Computed totals (quantity x price + 10% tax), server timestamps, sequential invoice numbers (`INV-000001`...).
- [x] Project/task ownership and cascade behavior: `409` with open tasks, `?cascade=true` deletes them too.
- [x] Expiring code/token (`410`): discount codes, evaluated against an injectable clock.
- [x] ETag/If-Match (`412`, `428`): required on order PUT/PATCH, optional on tasks.
- [x] Idempotency-key behavior on `POST /payments` (replay `200`, different body `422`).
- [x] Async report progression (`202` then `200`), computed from poll counts.
- [x] Rate limiting (`429`, `Retry-After`) on `GET /ok/rate-limited` only: 5 calls per 60 s per client.
- [x] Soft delete and include-deleted behavior (customers).

### Baseline latency
- [x] Implement bounded `GET /ok/ok-slow/{ms}` (path confirmed: `/ok-slow/{ms}` relative to `/ok`; 0 to 10000 ms, `400` above the cap, `503` when too many slow requests run).
- [x] Implement report polling delay: by poll count (202 twice, then 200), no wall-clock delay; deterministic and identical on Cloud Run (decided 2026-11-22).
- [x] Implement optional bounded delay on list operations: `?delay=<ms>` (0 to 10000) on all eight list operations, declared in the spec.
- [x] Add `LATENCY_SCALE` (0 to 10, default 1; applied to every deliberate delay; the scaled sleep is capped at 30 s).
- [x] Verify default ClearSignal timeout passes and shorter configured timeout fails as expected: `ok-latency` passes by default; `--timeout 100` fails the two slow steps (exit 1); `conform --request-timeout 500` against a 1500 ms delay fails with `context deadline exceeded`.

**Exit criteria:** Baseline `ok` conformance and CRUD scenarios pass; reset produces repeatable state.

## Phase 3 — `contract-fail` response cases

- [x] Create the `contract-fail` OpenAPI specification.
- [x] Implement `CS-RESP-001` undeclared status.
- [x] Implement default-response control case that passes.
- [x] Implement `CS-RESP-002` wrong content type.
- [x] Implement `CS-RESP-003` missing required response header.
- [x] Implement `CS-RESP-004` wrong response-header type.
- [x] Implement `CS-RESP-005` missing required response field.
- [x] Implement `CS-RESP-006` wrong response field type.
- [x] Add array-for-object and nested wrong-type cases.
- [x] Add enum, numeric/string/array constraints, nullability, and format cases.
- [x] Add invalid JSON and empty-body cases.
- [x] Add oneOf/discriminator cases.
- [x] Add additionalProperties cases.
- [x] Add writeOnly leak case.
- [x] Add XML case (`resp-012-xml-valid`). The current catalog makes this "not checked" (CS-NC-009), not a failure as the source notes expected; the expectation follows the catalog.
- [x] Add multi-problem case and document first-reported behavior.
- [x] Add known-gap cases (`gap-format-email-uuid`, `gap-undeclared-header`, `gap-slow-response`) and not-checked cases (`nc-002-no-content-declared`, `nc-octet-stream`, `nc-no-content-type`, undocumented path). `nc-204-with-body` became `nc-002-no-content-declared`: HTTP forbids a body on a 204.
- [x] Add scenario/expectation for every case: `expectations/contract-fail.yaml` (35 cases) and `clrsig/scenarios/contract-fail-checkers.yaml` (both response checkers side by side).
- [x] Verify exact check IDs and exit codes: `scripts/check_expectations.py` runs every case, the whole spec and the scenario (35/35 cases, 14/14 steps). Since v0.8.2 the runner uses the standard specs (F-010 closed) and the `checkId` of each finding (F-012 closed).

**ClearSignal findings from this phase:** F-010 (response checks silently skipped for specs with `servers`), F-011 (imprecise kinds and messages), F-012 (no check IDs in output); all closed with v0.8.2, and the spec-copy script is deleted.

**Exit criteria:** Every listed case has a spec operation, handler behavior, expected result, and automated verification.

## Phase 4 — `conform-fail` API and run cases

### Negative probes and lenient/strict controls
- [x] Implement lenient missing-field case (`POST /conform-fail/lenient/missing-field`, fails CS-PROBE-001).
- [x] Implement lenient wrong-type case (fails CS-PROBE-002).
- [x] Implement lenient missing-query case (fails CS-PROBE-003).
- [x] Implement lenient no-auth case (fails CS-PROBE-004).
- [x] Add known-gap controls for wrong auth (CS-GAP-008), enum/boundary and unknown fields (CS-GAP-009): lenient, but not probed today, so they pass.
- [x] Implement strict control operations that correctly reject invalid requests (seven `/strict/*` twins; verified by `scripts/check_expectations.py --expectations expectations/conform-fail.yaml`: 26 probes, 4 fail, all as expected).

### Spec/server disagreement
- [x] Implement declared ghost route (`GET /ghost`: declared, not served; CS-RESP-001).
- [x] Implement orphan operation (`DELETE /orphan`: the server implements only POST, so 405; CS-RESP-001).
- [x] Implement undocumented route (`GET /undocumented`; a scenario step on it is the catalog's CS-NC-001, which no report format shows).
- [x] Implement wrong-method case (`PATCH /wrong-method`: the server implements only PUT; CS-RESP-001).
- [x] Implement path-parameter type mismatch (`GET /path-param/{id}`: integer in the spec, UUID on the server; CS-RESP-001).
- [x] Implement undeclared extra-header requirement (`POST /requires-extra-header`; CS-RESP-001).
- [x] Add form/multipart and callback known-gap fixtures: `POST /form` and `/multipart` (CS-GAP-006 is closed: v0.8.2 builds the bodies and they pass, F-015) and `POST /subscribe` with a callback (CS-GAP-010; passes). 3.1 `webhooks` are not covered (the spec is 3.0.3).

### Request construction and runtime failures
- [x] Add wrong parameter environment value (`conform-fail-bad-values.yaml`, `itemId=abc` on `GET /requests/param-type/{itemId}`; CS-REQ-001).
- [x] Add wrong body environment value (`amount=cheap` on `POST /requests/body-value`; CS-REQ-002, the message names the field and the declared type since v0.8.2, F-017).
- [x] Add missing placeholder case (`conform-fail-missing-value.yaml`: the request is not sent; CS-RUN-001).
- [x] Add bad dynamic function cases: through an environment value (exit 1) and in a scenario (only that step fails and the run exits 1 since v0.8.3, F-016 closed); CS-RUN-002.
- [x] Add server-down/wrong-base-URL case (`-b http://localhost:1`; CS-RUN-003).
- [x] Add unreadable/invalid spec cases: invalid YAML, valid YAML that is not OpenAPI, a missing file, a URL that returns 404; all CS-RUN-004, exit code 2.
- [x] Add unset process-variable warning case (`conform-fail-unset-var.yaml`; CS-RUN-005, a warning, exit code unchanged).

### Timing and instability
- [x] Implement `/slow` (15 s times `LATENCY_SCALE`, past the default 10 s timeout; CS-RUN-003).
- [x] Implement deterministic `/flaky` counter (every 3rd call is a 500; pass, pass, fail repeating; reset restores it).
- [x] Implement `/rate-limited` (counter based: the 4th call and later get an undeclared 429 with `Retry-After`).
- [x] Implement fixed `/latency/{ms}` with a safe cap (0 to 30000 ms, 400 outside).
- [x] Implement jitter latency (a seeded sequence per call number, so a run after reset repeats exactly: 160, 906, 477, 477, 507, 264 ms with the defaults).
- [x] Implement degrading latency and reset behavior (100 ms, then +300 ms per call, capped at 5 s; reset restarts it).
- [x] Implement hanging request within hosting limits (`/timeout/hang`: 30 s times `LATENCY_SCALE`, then gives up; local only).
- [x] Implement slow headers (`/timeout/slow-headers`, 4 s) and slow body (`/timeout/slow-body`: headers at once, 50 bytes at 5 per second); local only. Made 75 bytes (15 s) on 2026-12-28: at 10 s it sat on `clrsig`'s default time limit and a run could count it either way.
- [x] Implement truncated body (declares 1000 bytes, sends 100; CS-RUN-003, not CS-RESP-008) and connection reset (a TCP reset through the live server's own connection); local only.
- [x] Implement write-then-timeout behavior (`POST /timeout/after-write`: the record is stored, the answer comes 15 s later; shown by a scenario).
- [x] Implement unavailable (`503` with `Retry-After`) and unavailable-then-OK (503 for the first 2 calls after reset) cases.
- [x] Implement redirect loop (`/redirect-loop` only ever redirects to itself; ClearSignal stops after 10 redirects; CS-RUN-003).
- [x] Implement bounded large responses around the client size cap (`/large` and `/large/json`, 0 to 60 MB; 49 MB passes, 51 MB is reported as CS-RESP-013, F-019); local only.
- [x] Add idempotency (`POST /idempotent`) and lost-update (`PUT /lost-update`) failure cases, visible only in `clrsig/scenarios/conform-fail-write-bugs.yaml`.
- [x] Mark transport cases that cannot be reproduced reliably on Cloud Run as local-only (`local_only: true` in the expectations; `--cloud` skips them). Nothing is claimed for Cloud Run until it is verified there (Phase 6).

### Drift, diff, coverage, and business-rule failures
- [x] Implement startup `DRIFT`/`--drift` behavior (`python -m app --drift=<n>`, the flag wins over the variable; level 1 breaks `GET /conform-fail/drift/report`).
- [x] Add drift 0 and drift 1 expectations: the baseline ratchet with a real server per level (3 known/0 new at drift 0; 3 known/1 new, exit 1, CS-RUN-006 at drift 1; 1 fixed in the other direction; a missing baseline is exit 2).
- [x] Add all spec-diff v1/v2 fixture pairs (13 under `specs/diff/`, one change each; `expectations/diff.yaml`). The notes' `deprecated-operation` is INFO in oasdiff, not WARN; the WARN case is `optional-param-removed`.
- [x] Add impact cases (`clrsig/scenarios/impact/`): a literal id and a `{{userId}}` placeholder are both matched (CS-IMP-001); the notes expected the placeholder to be missed (CS-GAP-007), but that gap is closed in v0.7.1 and the catalog.
- [x] Add coverage-signal scenarios (`clrsig/scenarios/coverage-gaps.yaml` with `specs/coverage/coverage.yaml`: one gap each of CS-COV-001 to 004). The command exits 0 since v0.8.2 (F-020) and matches the standard spec (F-010).
- [x] Add business-rule failure scenarios (`clrsig/scenarios/conform-fail-business-rules.yaml`): stock, state transition, duplicate email, insufficient funds answered 200, unstable pagination, expired token; the stale ETag rule is the existing `PUT /lost-update` scenario.

**Exit criteria:** Each case has an explicit expected result and is checked by the test harness.

## Phase 5 — Expectations and CI

- [x] Define the expectations format (`expectations/<family>.yaml`, one file per family; described in each file's header): command, expected exit code, expected check IDs. `expectations/ok.yaml` added for the `ok` API (F-008/F-009 pinned).
- [x] Support `local-only` cases and cloud-specific expectation overrides.
- [x] Write a script/runner that executes all fixture commands.
- [x] Compare actual exit codes and check IDs with expected values.
- [x] Fail CI when a case no longer produces its expected outcome.
- [x] Install pinned Python dependencies in CI.
- [x] Run pytest unit and integration tests.
- [x] Build and start server in CI.
- [x] Poll readiness endpoint before tests.
- [x] Run `ok`, `contract-fail`, and `conform-fail` checks, plus diff and scenario checks.
- [x] Add CI leg against released `clrsig`.
- [x] Add nightly leg against `api-workbench@main` where practical (cron 03:17 UTC; a manual run can pick `main` too; verified once by hand, the cron itself has not fired yet).
- [x] Document local test commands in README.

**Exit criteria:** CI detects both accidental fixture changes and ClearSignal regressions.

## Phase 6 — Cloud Run deployment

> Prepared, not started: `docs/cloud-run-prep.md` has the local verification, proposed settings and an unverified runbook. Everything that needs Google Cloud is still open.

- [ ] Confirm public versus private access.
- [ ] Confirm Google Cloud project and region.
- [ ] Configure billing budget alerts.
- [x] Build and test the production container image locally using the Python/FastAPI application and Uvicorn (run with `PORT=9000`, a token, a public URL, 512 MB: see `docs/cloud-run-prep.md`).
- [ ] Create Artifact Registry repository.
- [ ] Store `ADMIN_TOKEN` in Secret Manager.
- [ ] Deploy Cloud Run service with `max-instances=1` initially.
- [ ] Configure `PORT`, `HOST`, `PUBLIC_BASE_URL`, `DRIFT`, `LATENCY_SCALE`, and admin secret.
- [ ] Set request timeout based on longest intended cloud delay.
- [ ] Set appropriate concurrency and resource limits.
- [ ] Verify health and all OpenAPI documents.
- [ ] Verify reset requires the admin token.
- [ ] Run ClearSignal checks against deployed service.
- [ ] Record cloud-specific overrides for transport-sensitive cases.
- [ ] Verify two sequential scenarios produce expected results.
- [ ] Document scale-to-zero and in-memory state-loss behavior.
- [ ] Document that concurrent users share the same API stores in MVP.

**Exit criteria:** The same container runs locally and on Cloud Run; cloud expectations pass, with documented local-only exceptions.

## OpenAPI 3.1 variant (added scope, decided 2026-11-22)

Why: `ok` is the baseline for what ClearSignal must handle, and valid OpenAPI 3.1 (type arrays, `null`, `const`, `examples`) is a different dialect from 3.0.3's `nullable`. It adds a document, not an API: no new handlers or state.
- [x] Write `specs/ok-3.1.yaml` (15 operations, derived once from `ok.yaml`): a subset of `ok` (health, products, customers) in the 3.1 dialect, describing behavior the server already has.
- [x] Serve it at `GET /ok/openapi-3.1.yaml` (same `servers` rewrite; not part of the 3.0.3 document).
- [x] Verify with ClearSignal (generate, conform, probes) outcome in `expectations/ok-31.yaml`: 15 of 15 operations pass and 16 of 16 probes (F-021 closed with v0.8.2).
- [x] Add to CI, README and a KT note (`docs/kts/ok-openapi-31.md`).

## Beyond the catalog (added scope, decided 2026-11-22)

Why: the catalog was fully mentioned except six IDs, and neither the OpenAPI features nor the CLI commands outside the checks were exercised. See `docs/kts/beyond-the-catalog.md`.
- [x] Close the six catalog IDs with no case (CS-NC-004, -005, -006, CS-PROBE-005, CS-RUN-007, CS-GAP-004); the runner learns `not_output`.
- [x] Pin the commands and flags (`runs` in `expectations/ok.yaml`, `docs/commands-and-flags.md`): read-only, tags, explain, fail-fast, seed, var, timeout, coverage, formats, validate, request, import, bundle.
- [x] Write `specs/ok-features.yaml` (19 operations) with handlers, tests (`tests/test_ok_features.py`), environment, scenario and `expectations/ok-features.yaml`; serve it at `GET /ok/openapi-features.yaml`; add to CI and README.
- [x] Add a 3.1 `webhooks` entry to `specs/ok-3.1.yaml`.
- [x] Record what the pass found: F-023 (`run` sends an undefined placeholder), F-024 (`--seed` depends on the path spelling), F-025 (a TRACE operation is dropped).
- [ ] Decide the oauth2 / openIdConnect URLs under `PUBLIC_BASE_URL` (Phase 6); see the KT note.
- [x] Write `docs/clrsig-gaps.md` (what clrsig cannot cover, per kind) and add its fixtures to `ok-features`: credentials (expired, read-only), a cookie session, Link-header pagination, an XML request body; scenario `ok-credentials-and-session.yaml`.
- [x] Write `docs/contract-and-conformance-guide.md`: 60 problems (what goes wrong, why, a real fixture), how clrsig finds and helps solve each, and notes and instructions for the NotebookLM videos (14 episodes).
- [x] Found with v0.8.5: F-033 (NDJSON read as one document), F-034 (XML example rejected), F-035 (the no-credentials probe keeps a cookie key).
- [x] Move to clrsig v0.8.4: F-023, F-024 and F-025 verified closed; CI pinned to `v0.8.4`; `ok-features` is 19 of 19 (TRACE), seeds pinned by value, `run-001b` pins the not-sent step.

## Adversarial group (added scope, decided 2026-11-22)

Why: the fixtures so far test what was thought of in advance; the findings came from poking at what was not. See `docs/kts/adversarial-group.md`. PRD section 5.4 says what it is: part of `conform-fail`, not a fourth family.
- [x] Amend the PRD (5.4): an adversarial group under `/conform-fail/hostile/*`, with the rule for undefined behavior (record a question, pin what is observed).
- [x] Serve 20 hostile bodies and HTTP shapes (`app/conform_fail/hostile.py`, `specs/conform-fail.yaml`: 56 to 76 operations) with tests (`tests/test_conform_fail_hostile.py`) and expectations (`hostile-*` cases).
- [x] Hostile documents without a server (`specs/hostile/`, 14 files) and a generated 500-operation spec for scale (`scripts/make_specs.py`, `{bigspec}` and `max_seconds` in the runner).
- [x] Random valid specs (`scripts/fuzz_specs.py`, deterministic per seed; a CI step runs 60; 900 seeds were run when it was written).
- [x] Scenario robustness: assertions and extractions on the hostile bodies (`clrsig/scenarios/conform-fail-edge-assertions.yaml`).
- [x] Record what it found: F-026 to F-032 (open). The runner gained `extracted` for scenario steps.
- [x] Re-run the pinned outcomes when F-026 to F-032 were fixed (clrsig v0.8.5): each flipped its expectation; F-033 to F-035 were found while doing it.

## Phase 7 — Release readiness

- [x] Complete README with architecture, startup, reset, scenarios, and troubleshooting.
- [x] Document all fixed test credentials (never use real secrets). (README table; whether these are the final credentials is still an open decision).
- [x] Document admin-token setup.
- [x] Document request and latency caps. (README table).
- [x] Verify no outbound caller-controlled requests are possible. (no HTTP client in `app/`; the only redirect points at itself).
- [x] Verify request-body and response-size limits. (found no request-body cap: added a 1 MiB limit, `app/limits.py`; checked against the container; `/large` caps at 60 MB and streams).
- [x] Verify concurrent slow-request limits. (container: 25 parallel slow requests gave 20 x 200 and 5 x 503; later requests succeed).
- [x] Tag first release (`v0.1.0`, with a GitHub Release).
- [x] Record known gaps and cloud-specific limitations. (README section).

## Knowledge transfer

At the end of every phase, add a note under `docs/kts/` (see `docs/kts/README.md`) and review it together before starting the next phase.

## Definition of done

A feature is done only when:
- Its behavior is represented in the relevant OpenAPI spec.
- Its handler is implemented.
- Its seed/reset behavior is deterministic where relevant.
- A ClearSignal scenario or automated check exercises it.
- Expected check IDs and exit codes are recorded.
- CI verifies the expectation.
- Local/cloud differences are documented where applicable.

## ClearSignal v0.8.2 migration

- [x] Verify every open finding against v0.8.2: F-003 to F-021 closed except F-016 (partly fixed); new F-022 (`writeOnly` finding without `checkId`).
- [x] Move the expectations runner to the standard specs (no spec copy) and to `checkId`; delete `scripts/clrsig_spec_copy.py`.
- [x] Flip the expectations the fixes changed (`ok` 65 of 65, form and multipart pass, new probes, CS-RESP-013, coverage exit 0, `lost-update` missing `If-Match` probe fails).
- [x] Pin CI to `v0.8.2` (`CLRSIG_VERSION`); moved to `v0.8.3` below.
- [x] Use `--max-response-time` and the `duration` assertion for the timing cases (F-018 closed): degrading and jitter sequences, three new limit cases, a `duration` step in `ok-latency`.
- [x] Move to clrsig v0.8.3: F-016 and F-022 verified closed, `run-002b` now exits 1 with the good step running, `resp-011` pins `CS-RESP-011` / `write-only-property`, CI pinned to `v0.8.3`.

## ClearSignal v0.11.0

- [x] Pin CI to `v0.11.0` and flip the changed outcomes (`email`/`uuid` formats are checked since 0.9.0; a baseline is recorded from a full run since 0.10.0).
- [x] Rerun every expectation file against the container, and the fuzz run (2026-11-24).
- [x] Pin the new commands and flags: `validate --spec` (CS-SPEC-001 to 003, `specs/lint/`), `validate --strict` on a weak scenario, the project file, `init --dry-run`, `conform --setup`, `--changed-against`, refused `--write-baseline`.
- [x] Bring README, the guide, `commands-and-flags.md`, `clrsig-gaps.md` and the Action smoke test up to v0.11.0 (KT: `docs/kts/clrsig-0-11-0.md`).
- [ ] Run the "Action smoke test" workflow once with v0.11.0 (manual dispatch, after the push). *Not run; superseded by the v0.12.0 run below.*

## ClearSignal v0.12.0

- [x] Pin CI and the Action smoke test to `v0.12.0`; the 500-operation case now expects only the "not sent" wording.
- [x] Rerun every expectation file with the released v0.12.0 on the maintainer's machine (2026-11-25).
- [x] CI (container) with v0.12.0 (commit `780bc2e`, run 45674886070).
- [x] Run the "Action smoke test" workflow once with v0.12.0 (run 45675734135, passed: `good=0 bad=1`). It was not run for v0.11.0.

## ClearSignal v0.13.0

- [x] Pin CI and the Action smoke test to `v0.13.0`.
- [x] Pin `conform --list`, `init --spec`, and the empty-value rule with its basic-password gap (CS-GAP-013) in `expectations/ok.yaml`.
- [x] Record F-036 (`--paths` and path parameters).
- [x] Rerun every expectation file with the released v0.13.0 on the maintainer's machine (2026-11-25).
- [x] CI (container) with v0.13.0 (commit `087c064`, run 45696085705).
- [x] Run the "Action smoke test" workflow once with v0.13.0 (run 45696872577, passed: `good=0 bad=1`).

## ClearSignal v0.13.2

- [x] Pin CI and the Action smoke test to `v0.13.2` (takes in v0.13.1).
- [x] Close F-036 and pin both spellings of a path parameter in `--paths`.
- [x] Pin that `conform` and `run` reports do not quote the token a failing response holds (CS-RUN-011).
- [x] Record F-037 (`"expected": "<nil>"` for `schema` assertions).
- [x] Rerun every expectation file with the released v0.13.2 on the maintainer's machine (2026-11-25).
- [x] CI (container) with v0.13.2 (commit `b85137f`, run 45722287678; all eight new entries passed).
- [x] Run the "Action smoke test" workflow once with v0.13.2 (run 45722923402, passed: `good=0 bad=1`).

## ClearSignal v0.13.3

- [x] Pin CI and the Action smoke test to `v0.13.3`.
- [x] Pin several problems in one OpenAPI 3.1 response, and baselines with them (CS-RUN-012).
- [x] Pin that written-out passwords are masked in `run` reports and in a request value that does not fit (CS-RUN-011).
- [x] Record F-038 (`schema` assertions and unknown statuses).
- [x] Rerun every expectation file with the released v0.13.3 on the maintainer's machine (2026-11-25).
- [x] CI (container) with v0.13.3 (commit `820f315`, run 45746771073; all seven new run entries passed). Also passed against clrsig `main` at `22e2d5d` (run 45747363708).
- [x] Run the "Action smoke test" workflow once with v0.13.3 (run 45747312695, passed: `good=0 bad=1`).

## ClearSignal v0.13.4

- [x] Pin CI and the Action smoke test to `v0.13.4`; one expected value again for `resp-001-undeclared-status`.
- [x] Close F-037 and F-038 and pin them, with `generate` over an edited file and a run with no probes.
- [x] Rerun every expectation file with the released v0.13.4 on the maintainer's machine (2026-11-25).
- [x] CI (container) with v0.13.4 (commit `32496d8`, run 45758415844; the four new entries and the changed step passed).
- [x] Run the "Action smoke test" workflow once with v0.13.4 (run 45758942081, passed: `good=0 bad=1`).

## ClearSignal v0.13.5

0.13.5 changes only the `mcp` command, which this sandbox does not exercise: no fixture or expectation changed.

- [x] Pin CI and the Action smoke test to `v0.13.5`.
- [x] Rerun every expectation file with the released v0.13.5 on the maintainer's machine (2026-11-25): all six pass.
- [ ] CI (container) with v0.13.5: not checked.
- [ ] Run the "Action smoke test" workflow with v0.13.5.

## ClearSignal v0.14.1

0.14.0 changed what is sent and how coverage is stored; 0.14.1 fixes its coverage migration. No fixture or expectation had to change.

- [x] Pin CI and the Action smoke test to `v0.14.1`.
- [x] Rerun every expectation file with the released v0.14.1 on the maintainer's machine (2026-11-26): all six pass.
- [ ] CI (container) with v0.14.1: not checked.
- [ ] Run the "Action smoke test" workflow with v0.14.1.
- [x] Expectations for what 0.14.0 changed (2026-11-26, `expectations/ok.yaml`, fixtures in `clrsig/fixtures/v014/`): a value not sent, an unsupported `schemaVersion`, the export placeholder (`run` and `bundle run`), an unknown method, the coverage gate with no data, a missing workspace. Not covered: the migration of coverage recorded by 0.13.5 (B-152), and the app.
- [x] `clrsig/scenarios/ok-dynamic-values.yaml` had `extract:` for `extractions:` (and `from:` for `source:`), so it never extracted anything; no release said so. Found with the next release's unknown-key check.


## ClearSignal v0.15.0

0.15.0 checks `format: uri` and `hostname`: `gap-format-uri` flipped from passing to CS-RESP-007, so 28 of 37 contract-fail operations fail (corrected 2026-12-02: it is 27; that commit already had 36 cases with 9 passing, plus `/health`) and `--fail-fast` stops at the second.

- [x] Pin CI and the Action smoke test to `v0.15.0`.
- [x] Update the expectations, the case table and the guide for `gap-format-uri`.
- [x] Rerun every expectation file with `clrsig` built from the release code on the maintainer's machine (2026-11-26).
- [ ] CI (container) with v0.15.0: not checked.
- [ ] Run the "Action smoke test" workflow with v0.15.0.
- [ ] Expectations for the rest of what 0.15.0 changed (unknown keys, doubtful probes, response-time rules by tag or operation): not written.

## ClearSignal v0.16.0

0.16.0 fixes results that looked better than they were (MCP `run_scenario`, conformance runs that checked nothing). No fixture or expectation had to change.

- [x] Pin CI and the Action smoke test to `v0.16.0`.
- [x] Rerun every expectation file with the released v0.16.0 on the maintainer's machine (2026-11-29): see the commit.
- [ ] Expectations for what 0.16.0 changed (the JSON report header, nothing-checked in report files): not written.

## ClearSignal v0.16.1

`run` and `bundle run` now refuse a spec they cannot load. This found `clrsig/bundles/ok-smoke.yaml` naming a spec that did not exist, so its responses had not been checked.

- [x] Pin CI and the Action smoke test to `v0.16.1`.
- [x] Fix the bundle's spec path.
- [x] Rerun every expectation file with the released v0.16.1 on the maintainer's machine (2026-11-29): see the commit.
- [ ] Action smoke test of `command: run` with a `spec` input: not written.

## ClearSignal v0.17.0

Scenario runs that send nothing are no longer a pass, and failed requests are explained.

- [x] Pin CI and the Action smoke test to `v0.17.0`.
- [x] Rerun every expectation file, and 60 fuzzed specs, with the released v0.17.0 on the maintainer's machine (2026-11-30).
- [ ] Expectations for what 0.17.0 changed (nothing-checked runs, the run JSON header, the explanations): not written.

## ClearSignal v0.18.0

A request that uses an unset `${NAME}` is no longer sent, and what `conform --setup` extracts is used as received (security).

- [x] Pin CI and the Action smoke test to `v0.18.0`.
- [x] `run-005` expects the refused request (CS-RUN-036).
- [x] Rerun every expectation file, and 60 fuzzed specs, with the released v0.18.0 on the maintainer's machine (2026-11-30).
- [ ] An expectation for the setup extraction (CS-RUN-037): not written.

## ClearSignal v0.19.0

A run without a spec says so, and `validate` fails a scenario whose spec file is missing.

- [x] Pin CI and the Action smoke test to `v0.19.0`.
- [x] Rerun every expectation file, and 60 fuzzed specs, with the released v0.19.0 on the maintainer's machine (2026-11-30).
- [ ] Expectations for the no-spec line and the stricter `validate`: not written.

## ClearSignal v0.20.0

Through `clrsig mcp`, `run_scenario` sends writes only when allowed. `clrsig run` and `conform` are unchanged.

- [x] Pin CI and the Action smoke test to `v0.20.0`.
- [x] Rerun every expectation file, and 60 fuzzed specs, with the released v0.20.0 on the maintainer's machine (2026-11-30).
- [ ] The sandbox runs nothing through `clrsig mcp`, so it does not test this change.

## ClearSignal v0.20.1

A security fix in what `clrsig mcp` may attach. `clrsig run` and `conform` are unchanged.

- [x] Pin CI and the Action smoke test to `v0.20.1`.
- [x] Rerun every expectation file, and 60 fuzzed specs, with the released v0.20.1 on the maintainer's machine (2026-11-30).
- [ ] The sandbox runs nothing through `clrsig mcp`, so it does not test this fix.

## ClearSignal v0.20.2

Fixes in the desktop app (the environment of a scenario run, the Run Log) and in `clrsig mcp` protocol basics.

- [x] Pin CI and the Action smoke test to `v0.20.2`.
- [x] Rerun every expectation file, and 60 fuzzed specs, with the released v0.20.2 on the maintainer's machine (2026-11-30).
- [ ] The sandbox runs neither the desktop app nor `clrsig mcp`, so it does not test these fixes.

## ClearSignal v0.21.0

The desktop app keeps a scenario result for each environment. No `clrsig` command changed.

- [x] Pin CI and the Action smoke test to `v0.21.0`.
- [x] Rerun every expectation file, and 60 fuzzed specs, with the released v0.21.0 on the maintainer's machine (2026-11-30).
- [ ] The sandbox does not run the desktop app, so it does not test this change.

## ClearSignal v0.22.0

The desktop app gains a tips window at start, a first-steps section on the Workspace page, a left bar with names and readable text in the light theme. No `clrsig` command changed.

- [x] Pin CI and the Action smoke test to `v0.22.0`.
- [x] Rerun every expectation file, and 60 fuzzed specs, with `clrsig` built from the `v0.22.0` tag on the maintainer's machine (2026-12-01), against a sandbox server that was already running. This ran after the tag was pushed, not before.
- [ ] The sandbox does not run the desktop app, so it does not test these changes.

## ClearSignal v0.23.0

The desktop app's CLI Command Builder now covers every `clrsig` command, the Tips window opens when a workspace opens, and the first-run theme is light. No `clrsig` command changed.

- [x] Pin CI and the Action smoke test to `v0.23.0`.
- [x] Rerun the expectation files and 60 fuzzed specs on the maintainer's machine (Windows, 2026-12-02), **before** the tag, with `clrsig` built from `main` at the commit the tag was made from (`b872d76`; the tag is two documentation commits later), against a sandbox server that was already running. `ok`, `ok-31`, `ok-features`, `contract-fail`, `diff` and the fuzz run came out as expected. `conform-fail` had one mismatch, `seeded-jitter-repeats`, in three runs (a different pattern each time) and also with `clrsig` built from the `v0.22.0` tag: timing on a Windows host (see `CLAUDE.md`: timing expectations are verified in the Docker container). It was not run with the released binary on that machine.
- [ ] The first sandbox CI run on Linux with the released `v0.23.0` is the check for the line above; if it is red, this entry is wrong.
- [ ] The sandbox does not run the desktop app, so it does not test the builder, the tips or the theme.

Follow-up, 2026-12-02: the first sandbox CI run on Linux with the released `v0.23.0` passed (`pytest` and `expectations (clrsig released)`, run `46837899085`), `conform-fail` included. The line above that asked for it is satisfied; the `seeded-jitter-repeats` mismatch seen on the Windows host did not appear there.

## ClearSignal v0.24.0-rc.1 and v0.24.0-rc.2 (pre-releases)

The release gains Linux packages (a `.deb` and a `.tar.gz` for the desktop app). No `clrsig` command changed, and the expectation files do not test the desktop app or its packages.

- [x] The pin stays at `v0.23.0` (CI and the Action smoke test): a pre-release is not what the expectations are written for, and the tag with a hyphen is not `latest`.
- [ ] Pin to `v0.24.0` when the stable release follows, after the same checks as for 0.23.0 (the expectation files and 60 fuzzed specs before the tag, the Linux CI run with the released binary after).

## ClearSignal v0.24.0

The release adds Linux packages for the desktop app (a `.deb` and a `.tar.gz`), a left-bar setting and small fixes in the app, and **new wording for a file that is not there** in the command line: `scenario file not found: x.yaml` (also spec, environment, request, bundle, export and baseline files) instead of `reading file…`, `reading spec: open …` and `reading baseline…`.

- [x] Pin CI and the Action smoke test to `v0.24.0`.
- [x] Update the three expectations that quoted the old wording: `ok.yaml` (`validate` of a missing file), `conform-fail.yaml` (a missing spec and a missing baseline file). clrsig's behaviour changed, so the expectations change (see `CLAUDE.md`).
- [x] Before the tag, with `clrsig` built from the release commit, the expectation files showed the three mismatches above and nothing else (2026-12-02). After the release, with the **released** Windows `clrsig` v0.24.0 (checked against its published checksum) on the maintainer's computer: `ok`, `ok-31`, `ok-features`, `contract-fail`, `diff`, `conform-fail` and 60 fuzzed specs came out as expected.
- [ ] CI no longer starts by itself (2026-12-02): start it with `gh workflow run CI -R fuvito/api-workbench-sandbox`. The Linux run with the released binary has not been started yet; this line stays open until it is, and if it is red, the lines above are wrong for Linux.
- [ ] The sandbox does not run the desktop app, so it does not test the packages, the left bar or the other app changes.

Follow-up, 2026-12-02: the sandbox's Linux run with the released `v0.24.0`, started by hand (run `46935396915`, `pytest` and `expectations (clrsig released)`), passed. The line above that asked for it is satisfied: the pin and the three changed expectations hold on Linux as well as on the maintainer's Windows computer.

## ClearSignal v0.25.0

The release adds a setting for which sections the desktop app's left bar lists and arranges Settings in groups. No `clrsig` command changed.

- [x] Pin CI and the Action smoke test to `v0.25.0`.
- [x] With the **released** Windows `clrsig` v0.25.0 (its checksum checked against the published one) on the maintainer's computer, 2026-12-02: `ok`, `ok-31`, `ok-features`, `contract-fail`, `diff`, `conform-fail` and 60 fuzzed specs came out as expected.
- [ ] CI starts only when asked (`gh workflow run CI -R fuvito/api-workbench-sandbox`). The Linux run with the released binary has not been started yet; this line stays open until it is.
- [ ] The sandbox does not run the desktop app, so it does not test the left-bar setting or the Settings groups.

Follow-up, 2026-12-02: the sandbox's Linux run with the released `v0.25.0`, started by hand (run `46968935308`, `pytest` and `expectations (clrsig released)`), passed. The line above that asked for it is satisfied.

## ClearSignal v0.26.0

The release limits `clrsig mcp` (one folder for files, allowed hosts, allowed process variables) and fixes desktop layouts. No other `clrsig` command changed.

- [x] Pin CI and the Action smoke test to `v0.26.0`.
- [x] With the **released** Windows `clrsig` v0.26.0 (its checksum checked against the published one) on the maintainer's computer, 2026-12-02: `ok`, `ok-31`, `ok-features`, `contract-fail`, `diff`, `conform-fail` and 60 fuzzed specs came out as expected.
- [ ] CI starts only when asked (`gh workflow run CI -R fuvito/api-workbench-sandbox`). The Linux run with the released binary has not been started yet; this line stays open until it is.
- [ ] The sandbox has no test of `clrsig mcp`, so it does not test the new limits (the project's own tests do).

Follow-up, 2026-12-02: the sandbox's Linux run with the released `v0.26.0`, started by hand (run `47017581366`), passed. The line above that asked for it is answered.

## ClearSignal v0.27.0

The release adds Start from a spec in the desktop app, marks and shortens what a tested server says in `clrsig mcp` replies, and says when a web page is given as a spec. No other `clrsig` command changed.

- [x] Pin CI and the Action smoke test to `v0.27.0`.
- [x] With the **released** Windows `clrsig` v0.27.0 (its checksum checked against the published one) on the maintainer's computer, 2026-12-02: `ok`, `ok-31`, `ok-features`, `contract-fail`, `diff`, `conform-fail` and 60 fuzzed specs came out as expected.
- [ ] CI starts only when asked (`gh workflow run CI -R fuvito/api-workbench-sandbox`). The Linux run with the released binary has not been started yet; this line stays open until it is.
- [ ] The sandbox does not run the desktop app or `clrsig mcp`, so it does not test Start from a spec or the reply limits.

Follow-up, 2026-12-02: the sandbox's Linux run with the released `v0.27.0`, started by hand (run `47045583045`), passed. The line above that asked for it is answered.

## ClearSignal v0.28.0

The release adds read-only smoke scenarios (`init --smoke`, and in Start from a spec) and keeps coverage results per environment.

- [x] Pin CI and the Action smoke test to `v0.28.0`.
- [x] With the **released** Windows `clrsig` v0.28.0 (its checksum checked against the published one) on the maintainer's computer, 2026-12-02, against the Docker container (on port 18080, from a copy of this repository with the port replaced): `ok`, `ok-31`, `ok-features`, `contract-fail`, `conform-fail`, `diff` and 60 fuzzed specs came out as expected. `pytest` on the host: 771 passed.
- [x] New run pinned: `init-smoke-says-what-it-covers`.
- [x] Tried by hand: smoke scenarios for `ok` passed (28 steps). For `contract-fail` and `conform-fail` they failed on deliberately broken operations; not every failure was compared with its case. For the OpenAPI features document, 3 of 12 steps failed: two are F-039 (open), one is an example id that is not seeded.
- [x] Tried by hand: one operation failed with one environment and passed with another afterwards stays `Failing` in coverage, with the failing environment named.
- [ ] CI starts only when asked (`gh workflow run CI -R fuvito/api-workbench-sandbox`). The Linux run with the released binary has not been started yet; this line stays open until it is.
- [ ] The sandbox does not run the desktop app.

Follow-up, 2026-12-02: the sandbox's Linux run with the released `v0.28.0`, started by hand (run `47060082711`), passed (`pytest` and the expectations). The CI line above that is still open is answered.

## ClearSignal v0.28.2

v0.28.1 writes `label` and `matrix` path parameters in their style. v0.28.2 loads a published spec with harmless faults, writes large numbers in full, holds back only what uses a broken environment value, and no longer records or compares a baseline as if an unanswered operation had been checked.

- [x] Pin CI and the Action smoke test to `v0.28.2`.
- [x] With the **released** Windows `clrsig` v0.28.2 (installed with Scoop) on the maintainer's computer, 2026-12-03, against the Docker container (on port 18080, from a copy of this repository with the port replaced): `ok`, `ok-31`, `ok-features`, `contract-fail`, `conform-fail`, `diff` and 60 fuzzed specs came out as expected.
- [x] New runs pinned: `run-002c`, `run-002d`, `run-052`, `run-053` in `conform-fail`, `a-published-specs-harmless-faults-are-warnings` in `ok`. All pass with v0.28.2; with v0.28.1 all but `run-002d` fail, as they should.
- [x] F-039 retried by hand and closed.
- [x] The Linux run with the released `v0.28.2`, started by hand (run `47136884743`), passed (`pytest` and the expectations), and so did the Action smoke test (run `47136913975`).
- [ ] Not pinned: that `--write-baseline` leaves an existing file unchanged (only that it refuses), and large numbers. The sandbox does not run the desktop app.
- [x] After v0.28.3: pinned that recording while an operation does not answer warns and names it, and that a variable name holding a secret value stays readable (see below).

## ClearSignal v0.28.3

v0.28.3 turns `validate --spec` into a spec report (every fault of a refused spec, possible problems that may or may not be errors), warns when a baseline is recorded while some operations do not answer, and keeps variable names readable when a secret value is part of them.

- [x] Pin CI and the Action smoke test to `v0.28.3`.
- [x] With the **released** Windows `clrsig` v0.28.3 (installed with Scoop) on the maintainer's computer, 2026-12-03, against the Docker container (on port 18080, from a copy of this repository with the port replaced): `ok`, `ok-31`, `ok-features`, `contract-fail`, `diff` and `conform-fail` came out as expected.
- [x] New cases in `ok`: `a-refused-spec-lists-every-fault`, `possible-problems-never-fail-the-check`, `a-variable-name-holding-a-secret-stays-readable`, `recording-while-one-operation-does-not-answer-warns`. The third one found a bug in the unreleased v0.28.3 (a name that nothing defines), fixed before the release.
- [ ] Not pinned: that the earlier entries of an unanswered operation stay in the new baseline (only the warning), and the HTML and Markdown report pages. The sandbox does not run the desktop app.
- [x] The Linux run with the released `v0.28.3`, started by hand (run `47162418648`), passed (`pytest` and the expectations), and so did the Action smoke test (run `47162431345`).

## ClearSignal v0.28.4

v0.28.4 changes only the desktop app (a spec report on any file or address). `clrsig` is unchanged.

- [x] Pin CI and the Action smoke test to `v0.28.4`.
- [x] With the **released** Windows `clrsig` v0.28.4 (installed with Scoop) on the maintainer's computer, 2026-12-03, against the Docker container (on port 18080, from a copy of this repository with the port replaced): `ok`, `ok-31`, `ok-features`, `contract-fail`, `diff` and `conform-fail` came out as expected. No new cases.
- [ ] The sandbox does not run the desktop app.
- [x] The Linux run with the released `v0.28.4`, started by hand (run `47175500370`), passed, and so did the Action smoke test (run `47175507842`).

## ClearSignal v0.28.5

v0.28.5 changes only the desktop app (the Spec Report page). `clrsig` is unchanged.

- [x] Pin CI and the Action smoke test to `v0.28.5`.
- [x] With the **released** Windows `clrsig` v0.28.5 (installed with Scoop) on the maintainer's computer, 2026-12-03, against the Docker container (on port 18080, from a copy of this repository with the port replaced): `ok`, `ok-31`, `ok-features`, `contract-fail`, `diff` and `conform-fail` came out as expected. No new cases.
- [ ] The sandbox does not run the desktop app.
- [x] CI on Linux with the released `v0.28.5` (run 47200596314) and the Action smoke test (run 47200600980) passed, 2026-12-03.

## ClearSignal v0.28.6

`clrsig` behaves as in v0.28.5 apart from keeping all digits of large whole numbers in JSON scenarios. The app changes: scenario runs no longer send cookies by themselves (as `clrsig`), so `ok-credentials-and-session` should now pass in both.

- [x] Pin CI and the Action smoke test to `v0.28.6`.
- [x] With the **released** Windows `clrsig` v0.28.6 (Scoop) on the maintainer's computer, 2026-12-03, against the Docker container: `ok`, `ok-31`, `ok-features`, `contract-fail`, `diff` and `conform-fail` all as expected. The app was not run.
- [x] CI on Linux with the released `v0.28.6` (run 47225299029) and the Action smoke test (run 47225233783) passed, 2026-12-03.

## ClearSignal v0.30.0

- [x] Pin CI and the Action smoke test to `v0.30.0` (one pin now, Agent Readiness included).
- [x] CI on Linux with the released `v0.30.0` against the Docker container (run 51887742059: `pytest` and every expectation file) and the Action smoke test (run 51887744481) passed, 2026-12-25. Not run on the maintainer's computer (Docker was not running).

## ClearSignal v0.32.0

A scenario spec check now leaves a step to another server than `baseUrl` or the spec's servers unchecked; no expectation here changed by it.

- [x] Pin CI and the Action smoke test to `v0.32.0`.
- [x] With the **released** Windows `clrsig` v0.32.0 (checksum verified) on the maintainer's computer, 2026-12-28, against the server run directly (not the container): `ok`, `ok-31`, `ok-features`, `contract-fail`, `conform-fail`, `diff`, `agent-readiness` and 60 random specs all as expected. `pytest`: 776 passed, 1 timing test of the slow-body case failed on Windows.
- [x] CI on Linux with the released `v0.32.0` against the Docker container (run 52246117677: `pytest` and every expectation file) and the Action smoke test (run 52246121903) passed, 2026-12-28.

## ClearSignal v0.33.0

A GET or HEAD now takes a path id from the spec's example when nothing else gives one, so `ok`'s `conform --list` has 38 operations ready, 25 before. One expectation changed by it (`conform-list-sends-nothing`).

- [x] Pin CI and the Action smoke test to `v0.33.0`.
- [x] With the **released** Windows `clrsig` v0.33.0 (checksum verified) on the maintainer's computer, 2026-12-28, against the server run directly (not the container): `ok-31`, `ok-features`, `contract-fail`, `conform-fail`, `diff` and `agent-readiness` as expected; `ok` had the one change above.

## ClearSignal v0.34.0

The first release with Agent Interoperability.

- [x] Pin CI and the Action smoke test to `v0.34.0`.
- [x] CI on Linux with the released `v0.34.0` (run 53279185733) and the Action smoke test (run 53279188622) passed, 2027-01-02.

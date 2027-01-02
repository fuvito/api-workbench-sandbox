# api-workbench-sandbox

ClearSignal test targets: three REST API families (plus two spec-only Agent Readiness targets) served by one FastAPI process on one port, used to test API Contract Validation and Spec Conformance. A test fixture, not a production API. See `docs/PRD.md` and `docs/TASKLIST.md`.

## Run locally

```
uv sync
uv run python -m app          # http://127.0.0.1:8080
uv run pytest
```

Environment variables: `PORT` (8080), `HOST` (127.0.0.1), `PUBLIC_BASE_URL`, `DRIFT` (0), `ADMIN_TOKEN`, `LATENCY_SCALE`.

## Run the test agents

The test agents in `agents/` are targets for ClearSignal's Agent Interoperability checks (gRPC, MCP, A2A, REST and WebSocket). They are separate from the REST program above and run beside it, one port each (50051 to 50099), on `127.0.0.1` only. Run them in a second terminal:

```
uv run --group agents python -m agents          # all of them
uv run --group agents python -m agents good     # one
```

`Ctrl+C` stops them. The stop commands in the next section are for the REST server only. The ports, what each agent does and what `clrsig` should report are in [agents/README.md](agents/README.md).

## Check whether it is running, and stop it

Use this when starting fails because the port is in use. A server can keep running without a window you can see, or from another copy of the repository. Use the commands for your shell, and change the port in them if you changed `PORT`.

On every system: if you can see the terminal the server runs in, press `Ctrl+C` there. `curl http://127.0.0.1:8080/ok/health` (`curl.exe` in Windows PowerShell) answering `{"status":"ok"}` shows that a sandbox is responding.

### Windows (PowerShell)

**Is it running?**

```powershell
$port = 8080
$found = Get-NetTCPConnection -LocalPort $port -State Listen -ErrorAction SilentlyContinue
if (-not $found) { "nothing is listening on port $port" }
$found | ForEach-Object { Get-CimInstance Win32_Process -Filter "ProcessId=$($_.OwningProcess)" } |
  Format-List ProcessId, Name, CommandLine, CreationDate
```

The sandbox shows as `python.exe` with `-m app` at the end of `CommandLine`; the path in it tells you which copy of the repository it was started from.

**Stop it**

This stops the process on the port, but only if it was started with `-m app`:

```powershell
$port = 8080
Get-NetTCPConnection -LocalPort $port -State Listen -ErrorAction SilentlyContinue | ForEach-Object {
  $p = Get-CimInstance Win32_Process -Filter "ProcessId=$($_.OwningProcess)"
  if ($p.CommandLine -match '-m app(\s|$)') { Stop-Process -Id $p.ProcessId; "stopped process $($p.ProcessId)" }
  else { "not stopped, port $port is used by: $($p.Name) $($p.CommandLine)" }
}
```

`Stop-Process` ends the server at once, without waiting for requests in progress. The in-memory state is lost, as on any restart. Run the "Is it running?" commands again to confirm the port is free.

### macOS and Linux (bash or zsh)

**Is it running?** No output means that `lsof` sees nothing listening on the port.

```sh
port=8080
lsof -nP -t -iTCP:$port -sTCP:LISTEN | while read -r pid; do
  ps -ww -o pid=,lstart=,command= -p "$pid"
  lsof -a -p "$pid" -d cwd -Fn | sed -n 's/^n/  started in: /p'
done
```

**Stop it** (only if it was started with `-m app`):

```sh
port=8080
lsof -nP -t -iTCP:$port -sTCP:LISTEN | while read -r pid; do
  case "$(ps -ww -o command= -p "$pid")" in
    *"-m app") kill "$pid" && echo "asked process $pid to stop" ;;
    *) echo "not stopped, port $port is used by process $pid" ;;
  esac
done
```

`kill` sends `SIGTERM`, so the server finishes requests in progress before it exits. `lsof` shows only your own processes; if the port is in use and nothing is listed, run `sudo lsof -nP -iTCP:8080 -sTCP:LISTEN` to see who owns it. On Linux without `lsof`, `ss -ltnp 'sport = :8080'` shows the process ID.

### Windows Command Prompt (cmd)

```bat
netstat -ano | findstr :8080 | findstr LISTENING
```

The last column is the process ID. Check what that process is before stopping it (replace `1234`):

```bat
powershell -NoProfile -Command "(Get-CimInstance Win32_Process -Filter 'ProcessId=1234').CommandLine"
taskkill /PID 1234 /F
```

In Git Bash the same commands work, but write the `taskkill` options with two slashes: `taskkill //PID 1234 //F`.

### Docker (any system)

A container is not stopped by the commands above. Find it and stop it by its ID:

```
docker ps --filter "publish=8080"
docker stop <container-id>
```

A server started inside WSL is stopped from inside WSL with the Linux commands.

## APIs

| Family | Base path | Spec | Health | Reset |
|---|---|---|---|---|
| ok | `/ok` (products, orders, projects/tasks, customers, payments, settings, version, secured examples) | `/ok/openapi.yaml` | `GET /ok/health` | `POST /ok/__admin/reset` |
| contract-fail | `/contract-fail` | `/contract-fail/openapi.yaml` | `GET /contract-fail/health` | `POST /contract-fail/__admin/reset` |
| conform-fail | `/conform-fail` | `/conform-fail/openapi.yaml` | `GET /conform-fail/health` | `POST /conform-fail/__admin/reset` |

The `ok` family also serves a small OpenAPI 3.1 variant at `GET /ok/openapi-3.1.yaml` (`specs/ok-3.1.yaml`: health, products and customers in the 3.1 dialect: type arrays with `"null"`, `const`, `examples` lists). It describes the same behavior, so it must conform too (`expectations/ok-31.yaml`).

It serves a third document, `GET /ok/openapi-features.yaml` (`specs/ok-features.yaml`): one small operation per OpenAPI feature `ok.yaml` does not use (parameter styles, `not`, `multipleOf`, formats, a response link, TRACE, CSV/PNG/NDJSON bodies, `requestBodies`, oauth2 and openIdConnect). A plain-language guide to every kind of problem these fixtures show, how clrsig finds it, and notes for making videos is in `docs/contract-and-conformance-guide.md`. It also has credentials (valid, unknown, expired, read-only tokens), a cookie session, Link-header pagination and an XML request body, which `docs/clrsig-gaps.md` explains (what clrsig cannot cover). Its expectations are `expectations/ok-features.yaml`; the commands and flags pinned in `expectations/ok.yaml` are listed in `docs/commands-and-flags.md`.

Reset returns `204` and is not declared in the public specs. When `ADMIN_TOKEN` is set, reset and `GET <prefix>/__admin/state` need `Authorization: Bearer <ADMIN_TOKEN>`. State is in memory, shared by all callers, and lost on restart.

## Agent Readiness targets (spec only, experimental)

Two further paths serve a spec and a health route and nothing else. `clrsig agent-readiness` (v0.29.0 or later, experimental) reads a spec and sends no request, so these are not API families: no operation is implemented, there is no store and no reset route, and the operations the specs describe answer `404`.

| Target | Spec | Result with `clrsig agent-readiness` |
|---|---|---|
| agent-ready | `GET /agent-ready/openapi.yaml` (`specs/agent-readiness/ready.yaml`) | "ready as far as a spec can show": 5 notes, exit 0 |
| agent-poor | `GET /agent-poor/openapi.yaml` (`specs/agent-readiness/poor.yaml`) | "not ready": 1 failure (a `GET` that declares a request body, CS-AGENT-016), 51 warnings, 15 notes; exit 1 |

```
clrsig agent-readiness http://localhost:8080/agent-ready/openapi.yaml    # exit 0
clrsig agent-readiness http://localhost:8080/agent-poor/openapi.yaml     # exit 1 (the failure); with --fail-on warning the warnings fail it too
```

The specs are the ticket service of the Agent Readiness probe kit in `api-workbench-failure-catalog` (`agent-readiness/probe`), described well and poorly. The expected results are pinned in `expectations/agent-readiness.yaml`; this file needs clrsig v0.29.0 or later while the other expectations stay pinned to v0.28.6.

A step-by-step demo that uses all of the above (seven steps, about ten minutes) is in `docs/showcase.md`.

The practice files for the Agent Readiness course are in [course/agent-readiness](course/agent-readiness/).

## Run ClearSignal

Start the server, then (the scenario resets the `ok` store itself; reset before a conform run):

```
curl -X POST http://localhost:8080/ok/__admin/reset
clrsig conform http://localhost:8080/ok/openapi.yaml --env clrsig/environments/ok.yaml --negative
clrsig run clrsig/scenarios/ok-crud.yaml --env clrsig/environments/ok.yaml --spec http://localhost:8080/ok/openapi.yaml
clrsig run clrsig/scenarios/ok-schemas-and-security.yaml --env clrsig/environments/ok.yaml --spec http://localhost:8080/ok/openapi.yaml
clrsig run clrsig/scenarios/ok-business-rules.yaml --env clrsig/environments/ok.yaml --spec http://localhost:8080/ok/openapi.yaml
clrsig run clrsig/scenarios/ok-latency.yaml --env clrsig/environments/ok.yaml --spec http://localhost:8080/ok/openapi.yaml
clrsig run clrsig/scenarios/ok-parameters-and-paging.yaml --env clrsig/environments/ok.yaml --spec http://localhost:8080/ok/openapi.yaml
```

Expected with `clrsig` v0.34.0: all scenarios pass, `conform` reports 65 of 65 operations and `conform --negative` runs 62 probes that all pass. Latency timeout check: `clrsig run clrsig/scenarios/ok-latency.yaml ... --timeout 100` exits 1 (the two slow steps fail with "context deadline exceeded"); that is the intended result, it shows ClearSignal's timeout handling.

Verified with released `clrsig` v0.28.6 (earlier versions have known issues; see `docs/clrsig-findings.md`; up to 0.13.1, reports quote a failing response in full, secrets included). With a spec that has `servers`, `-b` is the family's base (`http://localhost:8080/ok`) and `--paths` takes the spec's own paths.

## Run all the checks

```
uv run pytest                                   # unit and integration tests, no ClearSignal needed
uv run python -m app                            # the server, then in another terminal:
uv run python scripts/check_expectations.py --expectations expectations/ok.yaml
uv run python scripts/check_expectations.py --expectations expectations/ok-31.yaml
uv run python scripts/check_expectations.py --expectations expectations/ok-features.yaml
uv run python scripts/check_expectations.py --expectations expectations/contract-fail.yaml
uv run python scripts/check_expectations.py --expectations expectations/conform-fail.yaml   # about 2 minutes
uv run python scripts/check_expectations.py --expectations expectations/diff.yaml           # no server
uv run python scripts/check_expectations.py --expectations expectations/agent-readiness.yaml  # needs clrsig 0.29.0 or later
uv run python scripts/fuzz_specs.py --count 60                                             # random specs, no server
```

Each prints one line per case and ends with `ALL AS EXPECTED` (exit 0) or `<n> MISMATCH(ES)` (exit 1): a case that unexpectedly passes, fails with another check, or changes exit code is a mismatch. `--section`, `--only` and `--cloud` narrow a run. The plain commands in "Run ClearSignal" above only show the results; these runners compare every one with its expected outcome.

CI (`.github/workflows/ci.yml`): pytest, then the Docker image is built and started, `/health` of each family is polled, and the five expectation files run against the container (timing needs it). Pushes and pull requests use the released `clrsig` pinned in `CLRSIG_VERSION`; a nightly run builds `clrsig` from `api-workbench@main` to catch ClearSignal regressions. When a `clrsig` release changes behavior, the expectations it affects must flip with it (a fixed bug, or a new check such as the `email` and `uuid` formats of 0.9.0); update them in the same change that bumps `CLRSIG_VERSION`.

## `contract-fail` cases

36 operations under `GET /contract-fail/cases/<check-id>-<slug>`, each declaring the correct behavior in `specs/contract-fail.yaml` while the server breaks exactly one thing. The expected ClearSignal outcome of every case is in `expectations/contract-fail.yaml` (table: `docs/contract-fail-cases.md`).

```
uv run python scripts/check_expectations.py          # server running on :8080; exit 0 = all as expected
uv run python scripts/check_expectations.py --only resp-003-missing-required-header
```

A plain run works too: `clrsig conform specs/contract-fail.yaml -b http://localhost:8080/contract-fail` reports 27 of 37 operations failing (9 cases pass on purpose, and the 37th operation is `/health`). (`clrsig` v0.7.1 silently skipped response validation for specs with `servers`, F-010, and needed a generated copy of the spec; that is fixed in v0.8.2.)

## `conform-fail` cases

76 operations (`specs/conform-fail.yaml`) where the *behavior* is wrong rather than a response. The expected ClearSignal outcome of everything is in `expectations/conform-fail.yaml` (tables: `docs/conform-fail-cases.md`).

| Group | What it shows |
|---|---|
| `/lenient/*` and `/strict/*` | a server that accepts bad requests (negative probes, CS-PROBE-001 to 004) and its correct twins |
| `/ghost`, `/orphan`, `/wrong-method`, `/path-param/{id}`, `/requires-extra-header`, `/form`, `/multipart`, `/subscribe` | the spec and the server disagree about what exists |
| `/requests/*` with the wrong environments in `clrsig/environments/` | requests that do not fit (CS-REQ-001/002) and runs that cannot happen (CS-RUN-001 to 005); unreadable specs in `clrsig/fixtures/` |
| `/slow`, `/flaky`, `/rate-limited`, `/latency/*`, `/unavailable*`, `/redirect-loop`, `/large*`, `/timeout/*`, `/idempotent`, `/lost-update` | timing and instability; counters live in the family store and reset restores them |
| `/drift/report` with `--drift=1` | the baseline ratchet (CS-RUN-006) |
| `/rules/*` | seven business rules broken on purpose, visible only to scenarios |
| `/hostile/*` | the adversarial group: 20 odd or malformed response bodies and HTTP shapes (deep or wide JSON, duplicate keys, a BOM, invalid UTF-8, NaN, trailing text, numbers beyond float64, gzip, duplicate headers, a 60 KB header, chunked) |

Without a server: 15 awkward documents in `specs/hostile/` (circular `$ref`, discriminator, 60-branch `oneOf`, unsatisfiable `allOf`, JSON and 3.2 documents, three invalid ones) and a generated 500-operation spec for scale, both pinned in `expectations/conform-fail.yaml`; three documents in `specs/lint/` for the spec checks of `clrsig validate --spec` (CS-SPEC-001 to 003, pinned in `expectations/ok.yaml`); `scripts/fuzz_specs.py` runs clrsig on random valid specs (`make_specs.py`, deterministic per seed); 13 spec-diff pairs in `specs/diff/` and the impact scenarios in `clrsig/scenarios/impact/` (`expectations/diff.yaml`, `docs/diff-cases.md`). Coverage signals: `clrsig/scenarios/coverage-gaps.yaml` with `specs/coverage/coverage.yaml`.

```
uv run python scripts/check_expectations.py --expectations expectations/conform-fail.yaml   # about 2 minutes
uv run python scripts/check_expectations.py --expectations expectations/diff.yaml           # no server
uv run python scripts/check_expectations.py --expectations expectations/conform-fail.yaml --section coverage,drift   # parts only
```

Read before trusting a result:
- **Timing expectations must run against the Docker container.** On a Windows host the server's delays overshoot intermittently, so the same expectations can fail there. Slowness is pinned with `--max-response-time` (a slow response is still compared with the spec, CS-RESP-014); a request timeout is used where the response never arrives (CS-RUN-003).
- Entries marked `local_only` (transport behavior, bodies over 32 MB) are not claimed for Cloud Run; `--cloud` skips them.
- Every wrong environment is marked DELIBERATELY WRONG. Run the drift cases with real servers: the runner starts them itself.

## Latency

`GET /ok/ok-slow/{ms}` (0 to 10000) answers correctly after the delay, and every list operation accepts an optional `?delay=<ms>` (0 to 10000). `LATENCY_SCALE` (0 to 10, default 1) multiplies every deliberate delay; use `0` for fast test runs. Caps: the scaled sleep is at most 30 s and at most 20 slow requests run at once (more get `503`). Delays never block other requests or the store.

Note for Windows hosts: when the server runs as a hidden background process, delays overshoot intermittently (a 2000 ms delay sometimes took 3.7 s). The same requests in the Docker container were exact (12 of 12 within 6 ms), so use the container or CI for timing-sensitive checks.

## Business rules in the `ok` API

Orders: `pending -> paid -> shipped -> delivered`, and `pending/paid -> cancelled` through `POST /orders/{id}/pay|ship|deliver|cancel`; paying takes stock, cancelling a paid order returns it; only pending orders can be edited (`PUT`/`PATCH` need `If-Match`, `428` if missing, `412` if stale). Totals are quantity x price + 10% tax. `POST /orders/{id}/invoice` issues sequential `INV-nnnnnn` numbers. Customer emails are unique (`409`) and customers are soft-deleted. A project with open tasks cannot be deleted unless `?cascade=true`. `POST /payments` honors `Idempotency-Key`. Discount code `OLD5` is expired (`410`). Reports are asynchronous (`202` twice, then `200`). `GET /ok/rate-limited` allows 5 calls per 60 s per client (`X-Client-Id`). Reset restores all of it.

## Test credentials (fake fixtures, not secrets)

Only the secured example operations of the `ok` API use them (`/me`, `/stats`, `/audit-events`, `/feature-flags`, `/partner-status`). Everything else is public.

| Scheme | Operation | Credential |
|---|---|---|
| HTTP bearer | `GET /ok/me` | `Authorization: Bearer test-token` (scope `read`) |
| HTTP bearer, admin scope | `GET /ok/stats` | `Authorization: Bearer admin-token` (scopes `read`, `admin`); `test-token` gets `403` |
| HTTP basic | `GET /ok/audit-events` | `test-user` / `test-pass` |
| API key (header) | `GET /ok/partner-status` | `X-API-Key: test-api-key` |
| API key (query) | `GET /ok/feature-flags` | `?api_key=test-api-key` |

The admin token (`ADMIN_TOKEN`) is separate and only protects `__admin` routes.

## Docker

```
docker build -t api-workbench-sandbox .
docker run --rm -p 8080:8080 api-workbench-sandbox
```

Set `ADMIN_TOKEN` when running anywhere other than your own machine.

## Architecture

One Python 3.13 / FastAPI process, served by Uvicorn on one port. Each family is a router under its own prefix with its own in-memory `Store` (`app/store.py`: one `asyncio.Lock` per store, atomic multi-step rules through `Store.tx()`, seed factories that reset restores). The OpenAPI specs in `specs/` are hand-written and are the source of truth: they are served as checked in, except that `servers[0].url` becomes `PUBLIC_BASE_URL` (or the request's own base URL). FastAPI's generated `/openapi.json` is not used. Layout: `app/ok/` (the conforming API), `app/contract_fail/` and `app/conform_fail/` (the deliberate deviations), `app/latency.py` (every deliberate delay), `app/limits.py` (request-body cap), `clrsig/` (environments and scenarios), `expectations/` and `scripts/` (what ClearSignal must report and the runner that checks it).

## Admin token

`ADMIN_TOKEN` is optional locally and mandatory anywhere shared. When set, `POST <prefix>/__admin/reset` and `GET <prefix>/__admin/state` answer `401` without `Authorization: Bearer <ADMIN_TOKEN>`; it is never logged. Generate one with `python -c "import secrets; print(secrets.token_urlsafe(32))"`, pass it as an environment variable (a Secret Manager secret on Cloud Run), and export it for the expectations runner, which resets families with it.

## Limits and safety

| Limit | Value | Where |
|---|---|---|
| request body | 1 MiB, then `413` (also for chunked bodies) | `app/limits.py` |
| deliberate delay requested | 10 000 ms, then `400` | `app/latency.py` |
| scaled sleep | 30 s, after `LATENCY_SCALE` (0 to 10) | `app/latency.py` |
| simultaneous slow requests | 20, then `503` | `app/latency.py` |
| `/conform-fail/large` response | 60 MB, then `400`; streamed, so memory stays flat (a 60 MB answer used about 43 MiB) | `app/conform_fail/timing.py` |
| records per collection | bounded (200 in the business-rule cases), then `422` | handlers |

No handler makes an outbound request from caller input: there is no HTTP client in the application, and the only redirect (`/conform-fail/redirect-loop`) points at itself. Verified by reading the code and in `tests/test_limits.py`; the caps were also exercised against the Docker container.

## Troubleshooting

- **A response check passes in a plain `clrsig conform` run with an older `clrsig`:** v0.7.1 and earlier skip response validation for specs with `servers` (F-010). Use v0.8.2 or later (v0.20.1 is what the expectations are written for).
- **Timing cases fail on Windows:** the host overshoots delays; run against the Docker container.
- **Reset answers `401`:** `ADMIN_TOKEN` is set; send the bearer token, and export `ADMIN_TOKEN` for the runner.
- **State looks wrong:** it is shared by every caller and lost on restart; reset the family first.
- **A run reports a case mismatch after a `clrsig` upgrade:** an expectation that encodes a known bug flipped; see `docs/clrsig-findings.md` and update the expectation in the same change that bumps `CLRSIG_VERSION`.
- **Port in use:** see "Check whether it is running, and stop it", or set `PORT` to use another port.

## Known gaps and Cloud Run

Known gaps: one ClearSignal finding is open, F-039 (`docs/clrsig-findings.md`); the `local_only` transport and large-body cases (not verified on Cloud Run), unconfirmed fake credentials, and the report polling delay (poll-count progression, not wall-clock). Cloud Run is not deployed yet; preparation, verified settings and an unverified runbook are in `docs/cloud-run-prep.md`. On Cloud Run, scale-to-zero, a restart or an instance replacement erases all state, and simultaneous users share the same stores and can interfere with one another.

## KT notes

Per-phase walkthroughs live in `docs/kts/` (index: `docs/kts/README.md`).

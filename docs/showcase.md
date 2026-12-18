# Showcase: show clrsig with this sandbox, step by step

For a demo, a video, a course session or a check of your own. Every command below was run against this server with clrsig v0.29.0 (written 2026-12-18); the outputs are quoted from those runs. About 10 minutes for all seven steps; each step stands alone after step 1.

You need: clrsig v0.29.0 or later on the path (`clrsig --version`), and either Docker or `uv`. Run every command from the root of this repository. The examples use port 8080.

## Step 1. Start the sandbox

```
uv sync
uv run python -m app                 # http://127.0.0.1:8080, leave it running
```

or `docker build -t api-workbench-sandbox .` then `docker run --rm -p 8080:8080 api-workbench-sandbox`. In another terminal:

```
curl http://localhost:8080/ok/health          # {"status":"ok"}
```

If the port is taken, see "Check whether it is running, and stop it" in the README. Stop only a server you started.

## Step 2. An API that matches its spec (Spec Conformance, passes)

```
curl -X POST http://localhost:8080/ok/__admin/reset
clrsig conform http://localhost:8080/ok/openapi.yaml --env clrsig/environments/ok.yaml
```

Expect `PASSED  65 operations  ·  65 passed  ·  0 failed`, exit 0. Say: clrsig built a request for each operation in the spec, sent it, and compared each answer with the spec. The `ok` family is the example of an API that keeps its spec.

## Step 3. An API that breaks its spec in one way (Spec Conformance, fails)

```
clrsig conform specs/contract-fail.yaml -b http://localhost:8080/contract-fail --paths /cases/resp-005-missing-required-field
```

Expect `FAILED ... 1 failed`, exit 1, with `property "id" is missing` for `GET /cases/resp-005-missing-required-field`. (The other operations are listed as skipped because `--paths` picked one.) Each of the 36 `contract-fail` cases breaks exactly one thing; the list is in `docs/contract-fail-cases.md`. Change the last word of the path to try another case, for example `resp-003-missing-required-header`.

Then show a server that is too lenient, a different kind of problem:

```
clrsig conform http://localhost:8080/conform-fail/openapi.yaml --env clrsig/environments/conform-fail.yaml --negative --paths /lenient/missing-field
```

Expect `1 passed · 1 failed`, exit 1: the server accepted a request it should have rejected (`server accepted invalid request with 201`).

## Step 4. Contract Validation with a scenario (no spec needed)

```
curl -X POST http://localhost:8080/ok/__admin/reset
clrsig run clrsig/scenarios/ok-crud.yaml --env clrsig/environments/ok.yaml
```

Expect `PASSED  21 passed, 0 failed, 0 skipped  (31/31 assertions passed)`, exit 0. A scenario states what a consumer relies on (create, read, change, delete a product) and checks it step by step. No spec is needed: add `--spec http://localhost:8080/ok/openapi.yaml` to also compare each answer with it (the result is the same, with one line about an answer that matched no operation). Say how far it reaches: only what the scenario asserts is checked.

## Step 5. Will a change break a consumer? (Contract Validation, spec against spec)

```
clrsig diff specs/diff/removed-endpoint/v1.yaml specs/diff/removed-endpoint/v2.yaml
clrsig impact specs/diff/impact-hit/v1.yaml specs/diff/impact-hit/v2.yaml clrsig/scenarios/impact/calls-removed-endpoint.yaml
```

The first prints `[ERR] ! API path removed without deprecation  GET /users/{id}` and `1 change(s) · 1 breaking`, exit 1. The second lists the scenario step that calls the removed path (`Fetch user 1`) and ends `1 scenario(s) affected — review before shipping the spec revision`, exit 1. No server is needed. The 13 pairs are in `specs/diff/` (`docs/diff-cases.md`).

## Step 6. Agent Readiness: a spec that is ready, and one that is not (experimental)

Agent Readiness reads a spec and sends no request. It says whether the spec describes its operations well enough to offer them as tools to an AI agent. It is experimental and separate from the two purposes above.

```
clrsig agent-readiness http://localhost:8080/agent-ready/openapi.yaml
clrsig agent-readiness http://localhost:8080/agent-poor/openapi.yaml
```

| Address | Verdict | Counts | Exit |
|---|---|---|---|
| `/agent-ready` | ready as far as a spec can show | 0 failures, 0 warnings, 5 notes | 0 |
| `/agent-poor` | not ready | 1 failure, 51 warnings, 15 notes | 1 |

Both specs describe the same 14-operation ticket service. The poor one uses meaningless operation names (`process`, `execute`), leaves out summaries and descriptions, and does not type its parameters; its one failure is a `GET /tickets/search` that declares a request body (CS-AGENT-016). Point out three things in the output: the verdict line, the "A person should confirm before an agent may call" line, and one finding with its `Why:` and `Fix:` lines. Then show the exit codes:

```
clrsig agent-readiness http://localhost:8080/agent-ready/openapi.yaml --fail-on warning ; echo $?     # 0
clrsig agent-readiness http://localhost:8080/agent-poor/openapi.yaml --fail-on warning ; echo $?      # 1
```

Say what it does not do: it does not run anything and it does not say the API works; the "ready" verdict means only "as far as a spec can show". The `/agent-ready` and `/agent-poor` paths serve a spec and `/health` only; the operations in them are not implemented (a call answers 404). Both are pinned in `expectations/agent-readiness.yaml`.

To show it without the server: `clrsig agent-readiness specs/agent-readiness/ready.yaml`.

## Step 7. Show that the results are pinned

```
uv run python scripts/check_expectations.py --expectations expectations/agent-readiness.yaml
uv run python scripts/check_expectations.py --expectations expectations/diff.yaml
uv run python scripts/check_expectations.py --expectations expectations/contract-fail.yaml
```

Each ends with `ALL AS EXPECTED` (exit 0). The point for the audience: every failure above is a fixture with a written expected result, so a clrsig change that stops finding it, or finds something else, fails CI. `expectations/conform-fail.yaml` takes about two minutes. The expectation files other than the Agent Readiness one are written for clrsig v0.28.6 (see the README); the Agent Readiness one needs v0.29.0 or later.

## Where each demo is explained

| Demo | Read more |
|---|---|
| Steps 2 and 3, the problems and how clrsig finds them | `docs/contract-and-conformance-guide.md` (60 problems, notes for videos) |
| `contract-fail` and `conform-fail` cases | `docs/contract-fail-cases.md`, `docs/conform-fail-cases.md` |
| Step 5 | `docs/diff-cases.md` |
| Step 6 | `api-workbench-failure-catalog/agent-readiness/` (the probe kit with the same ticket service in eight variants) and the Agent Readiness pages on the website |
| What clrsig cannot do | `docs/clrsig-gaps.md` |

## Stop

Press `Ctrl+C` in the terminal that runs the server (or stop the container you started). State is in memory and is lost on restart.

# Test agents

Targets for ClearSignal's **Agent Interoperability** checks. Each agent is one use case, listens on `127.0.0.1` only and is separate from the REST program in `app/`. Not part of the container image.

```bash
uv run --group agents python -m agents          # all of them
uv run --group agents python -m agents good     # one
```

| Agent | Port | What it is | `clrsig grpc` should say |
|---|---|---|---|
| `good` | 50051 | gRPC echo, no TLS, reflection on | passes with `--plaintext` |
| `tls` | 50052 | The same over TLS with its own certificate | `CS-GRPC-003` without `--ca-cert agents/certs/tls-ca.pem`, passes with it |
| `expiring` | 50053 | Certificate valid for 5 days | `CS-GRPC-006` (warning) with `--ca-cert agents/certs/expiring-ca.pem` |
| `web` | 50054 | A plain web server | `CS-GRPC-004` with `--plaintext` |
| `silent` | 50055 | Accepts and never answers | `CS-GRPC-005` with `--plaintext --timeout 2s` |
| `noreflect` | 50056 | The echo agent without server reflection | `CS-GRPC-009`, not a failure |
| `errors` | 50057 | Answers with the status the request's text names | `CS-GRPC-016` with `--call … --data '{"text":"NOT_FOUND"}'` |
| `slow` | 50058 | Replies after 15 seconds | `CS-GRPC-017` with `--call … --timeout 2s` |
| `auth` | 50060 | Asks for `Bearer sandbox-test-token`, for reflection too | `CS-GRPC-009` and `015` without it; passes with `--metadata-env authorization=VARIABLE` |
| `wrongreply` | 50061 | Replies with bytes echo.proto does not describe | `CS-GRPC-019`; `CS-GRPC-018` with `--data '{"text":"broken"}'` |

The call is `--call sandbox.echo.v1.EchoAgent/Echo`. Port 50059 is left closed on purpose.

The agents with reflection offer the older `v1alpha` version only (that is what Python's library has).

## Contracts

| File | Give it to `good` with `--plaintext --proto` | `clrsig grpc` should say |
|---|---|---|
| `agents/echo.proto` | what the agents really serve | the server has everything |
| `agents/contracts/echo-expected.proto` | expects more than the agent serves | `CS-GRPC-011` (a method is missing), `CS-GRPC-012` (a field missing), `CS-GRPC-022` (a field of another type that still reads; a warning) |

A closed port (any unused one) gives `CS-GRPC-002`. Certificates are made at each start and are not committed.

## Two agents that work together (A2A)

A **Shipping Agent** (A2A 1.0 over JSON-RPC, asks for `Bearer sandbox-test-token`) and an **Order Agent** that calls it. All parcels are made up.

| Agent | Port | What it is |
|---|---|---|
| `shipping` | 50062 | Tracks a parcel and books a pickup; a repeated message gets the first booking |
| `shippingnext` | 50063 | The same, but books again for a repeated message: `clrsig interop --agent … --calls` with `again: true` gives `CS-LIFE-008` |

The message is text: `track P-1001`, `book P-1001`, `track P-9999` (no such parcel: a failed task) or `track P-SLOW` (no reply for 15 seconds).

The parcel's `weight` is in **pounds**, and neither the card nor the reply says so. The Order Agent reads it as kilograms. Every protocol check passes; the fault is one of meaning.

```bash
AGENT_TOKEN="Bearer sandbox-test-token" uv run --group agents python -m agents.order_agent http://127.0.0.1:50062 P-1001
```

## MCP agents (`clrsig mcp check http://127.0.0.1:<port>/mcp`)

| Agent | Port | What it is | `clrsig mcp check` should say |
|---|---|---|---|
| `mcp` | 50070 | MCP `2026-07-28` | answers as MCP, no warning |
| `mcpold` | 50071 | The `initialize` handshake, a session, answers as an event stream | answers as MCP, "not 2026-07-28" |
| `mcpauth` | 50072 | Asks for `Bearer sandbox-test-token` | `CS-MCP-014` without it; passes with `--header-env Authorization=VARIABLE` |
| `mcpcareless` | 50073 | Accepts any `Origin` and answers any method | `CS-MCP-010` and `CS-MCP-015` (warnings) |
| `mcpclaims` | 50074 | Declares tools and resources, has no resource list, lists an undeclared prompt, and a tool argument with no type | `CS-MCP-016` (tools hold, resources do not), `CS-DISC-002` and `CS-DISC-003` |
| `mcpschema` | 50075 | A tool with a wrong default, a broken reference, a date with no format and a number as identifier | `CS-SCHEMA-001`, `002`, `005`, `006` |
| `mcplax` | 50076 | Accepts any token, and offers no PKCE | `CS-SEC-001`, `003` |
| `mcpcalls` | 50077 | Tools to call: `find_order` behaves, `find_sloppy` accepts anything and answers with another type, `cancel_order` is not marked read-only | `CS-CALL-002`, `004` for `find_sloppy` |
| `mcpsessions` | 50078 | The older handshake, and serves any session ID, also a closed one | `CS-LIFE-001`, `002` |

The `web` agent (50054) is not MCP: `CS-MCP-004`.

## A2A agents (`clrsig a2a check http://127.0.0.1:<port>`)

Needs a `clrsig` with `a2a check` (not in 0.33.0).

The message chooses the reply: `fail`, `ask`, `slow`, or `work`, a task that runs until it is cancelled (`a2aloose` says it cancelled it and finishes it).

| Agent | Port | What it is | `clrsig a2a check` should say |
|---|---|---|---|
| `a2a` | 50080 | A2A 1.0 over JSON-RPC | answers as A2A, no warning |
| `a2arest` | 50081 | 1.0 over HTTP+JSON | answers as A2A |
| `a2aold` | 50082 | A2A 0.3 | answers as A2A, "0.3 or earlier form" |
| `a2aauth` | 50083 | Asks for `Bearer sandbox-test-token` (the card is public) | `CS-A2A-016` without it; passes with `--header-env Authorization=VARIABLE` |
| `a2acareless` | 50084 | Card at the old path, no description, an undescribed skill, asks to sign in and does not check | `CS-A2A-008` (failure); `009`, `010`, `017` (warnings) |
| `a2aelsewhere` | 50085 | The card names `localhost` in place of `127.0.0.1` | `CS-A2A-011`; `--send` gives `CS-A2A-022` without `--allow-host` |
| `a2aclaims` | 50086 | Claims streaming, push notifications and an extended card; only push notifications is true | `CS-DISC-001` |
| `a2aloose` | 50087 | Cancels a task it never had, and takes a message it cannot read | `CS-LIFE-003`, `004` |
| `a2agrpc` | 50088 | The card offers only a gRPC interface, which `clrsig a2a check` does not speak | `CS-A2A-013`, "could not check", exit code 1 |

## REST and WebSocket

| Agent | Port | What it is | `clrsig rest check` or `ws check` should say |
|---|---|---|---|
| `rest` | 50090 | JSON API at `/api` with a spec at `/openapi.json` | only `CS-REST-007` (not encrypted) |
| `restcareless` | 50091 | The same page for every path, with a version header | `CS-REST-012`, `014`, `015` |
| `restauth` | 50092 | Asks for `Bearer sandbox-test-token` | `CS-REST-011` with a wrong token |
| `restschema` | 50093 | A spec with a wrong default and a date with no format | `CS-SCHEMA-001`, `005`, `006` |
| `restlax` | 50094 | Accepts any token | `CS-SEC-001` |
| `ws` | 50095 | Echoes text, refuses foreign web pages | only `CS-WS-007` (not encrypted) |
| `wscareless` | 50096 | Accepts any web page and answers no ping | `CS-WS-010` and `CS-WS-012` |
| `wsauth` | 50097 | Asks for `Bearer sandbox-test-token` | `CS-WS-011` without it |
| `wslax` | 50098 | Accepts any token | `CS-SEC-001` |
| `wsloose` | 50099 | Passes over a frame of no defined type | `CS-LIFE-004` |

With `--send` the text chooses the reply: `fail` gives a failed task (`CS-A2A-024`), `ask` one that waits for input (`CS-A2A-026`), `slow` no reply for 15 seconds (`CS-A2A-025` with `--timeout 2s`), anything else is echoed. The `web` agent (50054) has no card: `CS-A2A-004`.

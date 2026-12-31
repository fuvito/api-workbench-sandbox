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
| `agents/contracts/echo-expected.proto` | expects more than the agent serves | `CS-GRPC-011` (a method is missing), `CS-GRPC-012` (a field of another type, a field missing) |

A closed port (any unused one) gives `CS-GRPC-002`. Certificates are made at each start and are not committed.

## MCP agents (`clrsig mcp check http://127.0.0.1:<port>/mcp`)

| Agent | Port | What it is | `clrsig mcp check` should say |
|---|---|---|---|
| `mcp` | 50070 | MCP `2026-07-28` | answers as MCP, no warning |
| `mcpold` | 50071 | The `initialize` handshake, a session, answers as an event stream | answers as MCP, "not 2026-07-28" |
| `mcpauth` | 50072 | Asks for `Bearer sandbox-test-token` | `CS-MCP-014` without it; passes with `--header-env Authorization=VARIABLE` |
| `mcpcareless` | 50073 | Accepts any `Origin` and answers any method | `CS-MCP-010` and `CS-MCP-015` (warnings) |

The `web` agent (50054) is not MCP: `CS-MCP-004`.

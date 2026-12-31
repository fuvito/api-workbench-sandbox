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

A closed port (any unused one) gives `CS-GRPC-002`. Certificates are made at each start and are not committed.

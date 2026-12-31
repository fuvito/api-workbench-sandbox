"""Run one agent, or all: uv run --group agents python -m agents [name]."""

import sys
import threading

from agents.servers import AGENTS


def main() -> int:
    names = sys.argv[1:] or list(AGENTS)
    unknown = [name for name in names if name not in AGENTS]
    if unknown:
        print(f"unknown agent: {', '.join(unknown)}; choose from {', '.join(AGENTS)}", file=sys.stderr)
        return 2
    running = []
    for name in names:
        start, port = AGENTS[name]
        agent = start(port)
        running.append(agent)
        trust = f"  --ca-cert {agent.ca_file}" if agent.ca_file else ""
        print(f"{name:<9} 127.0.0.1:{agent.port}{trust}", flush=True)
    print("Ctrl+C stops.", flush=True)
    try:
        while not threading.Event().wait(1):
            pass
    except KeyboardInterrupt:
        pass
    for agent in running:
        agent.stop()
    return 0


if __name__ == "__main__":
    sys.exit(main())

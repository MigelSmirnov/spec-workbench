"""The kernel side of a shadow run, in a process of its own.

``cabinet_kernel`` keeps its installation and store in module state, so it is
never imported into a Workbench process. The worker reads one request on stdin,
builds a disposable installation (data directory, git manifest, credential),
serves the nodes of the named graph as ``read`` operations on loopback, composes
them, runs it once and prints one JSON answer.
"""
from __future__ import annotations

import contextlib
import json
import os
import secrets
import subprocess
import sys
import tempfile
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from typing import Any

from kernel_workbench import adapter
from kernel_workbench.graphs import DECISION, GRAPHS, scenario_decision
from kernel_workbench.model import encode

SERVICE = "spec_workbench"
HEADER = "X-Workbench-Key"
OBJECT = {"type": "object"}
STRING = {"type": "string"}
CAUSE = "cause"  # the result a scenario is entered with
NO_BRANCH = "no_report"  # a command that failed names no scenario; no edge is open on this


def _private(path: Path, text: str) -> None:
    with os.fdopen(os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "w", encoding="utf-8") as handle:
        handle.write(text)


def _manifest(work: Path, record: dict[str, Any]) -> tuple[Path, str]:
    repository = work / "platform"
    location = repository / "manifest"
    location.mkdir(parents=True)
    (location / f"{SERVICE}.json").write_text(json.dumps(record), encoding="utf-8")
    env = {"PATH": os.environ.get("PATH", "/usr/bin:/bin"), "HOME": str(work), "GIT_CONFIG_NOSYSTEM": "1"}
    identity = ["-c", "user.name=spec-workbench", "-c", "user.email=spec-workbench@localhost"]

    def git(*args: str) -> str:
        return subprocess.run(["git", "-C", str(repository), *identity, *args], env=env, check=True,
                              capture_output=True, text=True).stdout.strip()

    git("init", "-q")
    git("add", "manifest")
    git("commit", "-q", "-m", "disposable manifest")
    return location, git("rev-parse", "HEAD")


def _server(request: dict[str, Any], key: str) -> HTTPServer:
    case, graph = Path(request["case"]), GRAPHS[request["graph"]]
    bound = {"snapshot": request["snapshot"], "tools": request["tools"]}
    factory_root = Path(request["factory_root"]) if request["factory_root"] else None
    checks = frozenset(request["checks"])
    caused: set[str] = set()
    decisions = {DECISION: (graph, checks)} if graph.decide else {}
    for (_, branch), name in graph.scenarios.items():
        scenario = GRAPHS[name]
        decisions[scenario_decision(branch)] = (scenario, frozenset(scenario.nodes))
        checks |= frozenset(scenario.nodes)
        caused |= set(scenario.nodes)

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args: Any) -> None:
            pass

        def do_POST(self) -> None:
            body = self.rfile.read(int(self.headers.get("Content-Length", 0)))
            name = self.path.removeprefix("/")
            if not secrets.compare_digest(self.headers.get(HEADER, ""), key):
                return self.send_error(403)
            if name not in checks and name not in decisions:
                return self.send_error(404)
            given = json.loads(body)
            if name in caused and given.pop(CAUSE, None) is None:
                return self.send_error(409)
            decider, expected = decisions.get(name, (graph, frozenset()))
            if {key: given.pop(key, None) for key in bound} != bound or set(given) != expected:
                return self.send_error(409)
            with contextlib.redirect_stdout(sys.stderr):
                result = decider.decide(given, **bound) if name in decisions else \
                    graph.served(case, name, factory_root=factory_root, **bound)
            # what the check read is what the request named, or there is no result
            if graph.snapshot(case) != request["snapshot"] or graph.tools() != request["tools"]:
                return self.send_error(409)
            answer = encode({"result": result, **({adapter.BRANCH: result.get(adapter.BRANCH, NO_BRANCH)}
                                                  if (name in {node for node, _ in graph.scenarios}) else {})})
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(answer)))
            self.end_headers()
            self.wfile.write(answer)

    return HTTPServer(("127.0.0.1", 0), Handler)


def execute(request: dict[str, Any], work: Path, port: int, key: str) -> dict[str, Any]:
    from cabinet_kernel import bindings, flows, installation, runs, store
    from cabinet_kernel.models import Actor, EdgeGuard, FlowEdge, FlowNode, JsonPayload, Port, StoredValueSource

    graph = GRAPHS[request["graph"]]
    scenarios = [(node, branch, GRAPHS[name]) for (node, branch), name in graph.scenarios.items()]
    served = [*request["checks"], *([DECISION] if graph.decide else []),
              *(name for _, branch, scenario in scenarios for name in (*scenario.nodes, scenario_decision(branch)))]
    location, revision = _manifest(work, {
        "service": SERVICE,
        "instances": {"local": {"class": "disposable_rig", "api_base_url": f"http://127.0.0.1:{port}"}},
        "capabilities": [{"name": name, "effect_class": "read", "exposed_as": {"http_api": ["POST /" + name]}}
                         for name in served],
    })
    (work / "data").mkdir(mode=0o700)
    _private(work / "service.secret", key)
    _private(work / "installation.json", json.dumps({
        "data_directory": str(work / "data"), "manifest_location": str(location), "manifest_revision": revision,
        "service_instances": [{"service_id": SERVICE, "instance_name": "local"}],
        "service_credentials": [{"service_id": SERVICE, "header_name": HEADER,
                                 "secret_file": str(work / "service.secret")}],
        "owner_token": secrets.token_urlsafe(32), "agent_tokens": [], "mcp_listen_address": "127.0.0.1:1",
    }))
    installation.load_installation(str(work / "installation.json"))
    store.open_store(str(work / "data"))
    owner = Actor(kind="owner")

    def make_port(name: str, direction: str, schema: dict[str, str], disclosure: str | None = "open") -> Any:
        return Port(name=name, direction=direction, value_schema=encode(schema).decode(), carriage="value",
                    cardinality="one", disclosure_class=disclosure)

    inputs = (make_port("snapshot", "input", STRING), make_port("tools", "input", STRING))
    branches = {node: adapter.load_operations()[node][adapter.BRANCH] for node, _ in graph.scenarios}

    nodes, edges, outputs = [], [], []

    def add(checks: tuple[str, ...], decision: str | None, entered: tuple[str, str] | None = None) -> None:
        """The checks and the decision that reads them all; a scenario's are ``entered`` by a node on one branch."""
        for name in (*checks, *([decision] if decision else [])):
            before = checks if name == decision else ()
            taken = [*inputs, *(make_port(item, "input", OBJECT) for item in before)]
            given = [make_port("result", "output", OBJECT)]
            if name in branches:
                given.append(make_port(adapter.BRANCH, "output",
                                       {"enum": sorted([*branches[name]["actions"], NO_BRANCH])}))
            edges.extend(FlowEdge(from_node=item, from_port="result", to_node=name, to_port=item) for item in before)
            if entered and name != decision:
                # open on this branch only: on any other the kernel skips the step, and the decision after it
                node, branch = entered
                taken.append(make_port(CAUSE, "input", OBJECT))
                edges.append(FlowEdge(from_node=node, from_port="result", to_node=name, to_port=CAUSE, guard=EdgeGuard(
                    guard_port=adapter.BRANCH, guard_value=encode(branch).decode())))
            proposed = bindings.propose_binding(SERVICE, name, tuple(taken), tuple(given), owner)
            accepted = bindings.accept_binding(proposed.binding_id, owner)
            nodes.append(FlowNode(node_id=name, kind="operation", binding_id=accepted.binding_id, map_over=()))
            edges.extend(FlowEdge(from_node="", from_port=port.name, to_node=name, to_port=port.name) for port in inputs)
            edges.append(FlowEdge(from_node=name, from_port="result", to_node="", to_port=name))
            outputs.append(make_port(name, "output", OBJECT, None))

    add(tuple(request["checks"]), DECISION if graph.decide else None)
    # A scenario's steps stand in this flow and not in a nested one: the kernel (b7cc8cf) does not carry an edge
    # closed by its guard into a nested flow, and the run fails there instead of skipping (its rule A13-4).
    for node, branch, scenario in scenarios:
        add(scenario.nodes, scenario_decision(branch), (node, branch))
    composed = flows.compose_flow_version(graph.flow, graph.purpose, inputs, tuple(outputs),
                                          tuple(nodes), tuple(edges), (), owner)
    if not composed.proof.proven or composed.proof.highest_effect_class != "read":
        raise RuntimeError(f"the kernel did not prove the graph as read-only: {composed.proof}")
    version = composed.flow_version.flow_version_id
    flows.activate_flow_version(version, owner)
    answer = runs.start_run(graph.flow, tuple(JsonPayload(port=item, canonical_json=encode(request[item]))
                                        for item in ("snapshot", "tools")), owner)
    results = {output.port: json.loads(store.read_value_bytes(StoredValueSource(value_id=output.value_id)))
               for output in answer.outputs if output.output_kind == "produced"}
    return {"status": str(getattr(answer.status, "value", answer.status)), "run_id": answer.run_id,
            "flow_version_id": answer.flow_version_id, "composed_version_id": version, "results": results}


def main() -> int:
    request = json.loads(sys.stdin.read())
    kernel_package = Path(request["kernel_package"]).resolve()
    sys.path.insert(0, str(kernel_package))
    import cabinet_kernel

    if not Path(cabinet_kernel.__path__[0]).resolve().is_relative_to(kernel_package):
        raise RuntimeError("cabinet_kernel was loaded from another checkout")
    key = secrets.token_hex(32)
    # the kernel refuses a path through a symbolic link
    with tempfile.TemporaryDirectory(prefix="spec-workbench-kernel-") as temp, _server(request, key) as server:
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            answer = execute(request, Path(temp).resolve(), server.server_port, key)
        finally:
            server.shutdown()
            thread.join()
    print(json.dumps(answer))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

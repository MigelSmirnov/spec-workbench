# Technical debt — run-time defects (2026-12-01, added to 2026-12-27)

Recorded by the owner's decision of 2026-12-01 as technical debt, beside
`TECH_DEBT_DISCLOSURE_20261201.md`. Defects 1 and 2 were met on the first real
runs of the home server's agent through Kernel, defect 3 by the Workbench's own
graphs (added by the owner's decision of 2026-12-27). Each is worked around
outside the kernel; this file records no fix. No design state of this case is changed by this
note; the debt enters State 0 as a question round when the owner opens it.
Code references are to `projects/cabinet_kernel` at Factory release
`cabinet-20261201-184727-d31e1363`.

## Defect 1 — a count bound in a port schema is accepted and then refused at every run

`propose_binding` checks a port schema with `functions._supported_schema_text`,
which parses it with `json.loads`: `{"type":"string","minLength":1}` gives the
int `1` and the schema is accepted. At run time `canonical_values.fit_port_value`
parses the same text with the kernel's own `_JsonParser`, which reads every
JSON number as a float (`float(token)`), so `minLength` becomes `1.0`;
`_valid_schema` wants `minItems`, `maxItems`, `minLength`, `maxLength` as an
`int` (`_valid_nonnegative_integer`) and declares the schema unsupported.
Every value then fails with `input <port> failed schema check`, before the
service is called.

Met: the agent bound PresuPro's estimate creation, PDF and XLSX by the
manifest ports (`minLength: 1` on ids and names); the flows were proved and
activated, and every run was refused. Reproduced in the Factory with
`fit_port_value` on `{"type":"string","minLength":1}` and `"est-123"`.

Worked around: the four keywords left PresuPro's ports (Factory `8bc4675c`);
the Factory's surface gate refuses them; `tools/test_presupro_ports_runtime.py`
judges every PresuPro port with the kernel's own checks.

To close: one reading of a schema at proposal and at run time, and a count
bound that is an integral number accepted as such (`1.0` is `1`), or refused
at `propose_binding` if the subset excludes it. A binding the kernel accepts
must never be refused for its own schema at run time.

## Defect 2 — one idle client connection blocks every other caller

`surface.py` serves MCP with `http.server.HTTPServer`: one thread, and
`protocol_version = "HTTP/1.1"` keeps a connection open between requests. A
client that keeps its connection alive and sends nothing holds the only
thread; every other connection waits in the listen backlog until that client
leaves.

Met: with the agent's session (`sudo -iu cabinet-agent claude`) open, the
owner's `owner.py review` hung without output; `ss` showed one established
connection on 127.0.0.1:8830 and two more queued unaccepted. `kernel_installation.py
pin` talks to the kernel the same way and hangs alike.

Worked around: the owner closes the agent's session before `review` or `pin`
and resumes it after (`claude --continue`).

To close: the owner and the agent work with the kernel at the same time — an
idle keep-alive connection is closed after a short timeout, or each request
is served on its own connection, or requests are served concurrently with the
store's single-writer discipline kept.

## Defect 3 — an edge closed by its guard does not skip the nodes of a nested flow

A guarded edge leads into a flow node, and the guard value differs. The nodes
inside must be recorded `skipped_by_guard`: A13 rule 4 applies transitively,
and A26 runs the nested graph as if it were written in the node's place.
Instead they get no record, the flow output is `not_produced` and the run ends
`failed`.

`run_graph` hands the closed input on correctly, as a `PortDelivery` with
`closed_by_guards`. `run_delivery.derive_run_delivery` then loses it: for an
edge whose origin is wiring (no `origin_conclusion`) it reads the origin's
`upstream_failed` and takes the origin as not closing, whatever
`origin.closed_by_guards` says. The note of `derive_run_delivery` asks for
both: "For wiring use the supplied origin flags." So the specification is
right and the generated code does not follow it. By the same line, an output of
a nested flow closed by a guard inside it should not reach its consumer in the
parent as closed; that case was read in the code, not run.

Reproduced on 2026-12-27 on `execution-kernel` `b7cc8cf`, two read operations
and one guarded edge that is closed; `run_delivery.py` of the Factory's
`projects/cabinet_kernel` is the same file:

| The second step | Run | Output | Its record |
|---|---|---|---|
| in the flow itself | `succeeded` | `skipped_by_guard` | `skipped_by_guard` |
| inside a nested flow | `failed` | `not_produced` | none |

Met: the State 7 graph of the Workbench enters a scenario by a guarded edge
(#321). Whether any flow on the home server has such an edge was not checked.

Worked around: the Workbench puts a scenario's steps into the parent flow, each
behind its own guarded edge (`tools/kernel_workbench/worker.py`).

To close: `closed_by_guards` of a wiring origin closes the port, as its
`upstream_failed` fails it, and a witness test runs both directions: a closed
edge into a flow node, and a flow output closed inside one. No existing A26
witness runs either.

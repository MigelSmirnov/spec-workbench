# State 4 — Cabinet Kernel reviewed flows

## Status

Draft of 2026-10-03. The flows of the owner-accepted `40_flow_plan.json`, walked
against the State 3 ownership of `30_modules.md`. On 2026-12-09 K-18 to K-21
added `flow:compose_activate_read_process` and `flow:label_and_list_targets`
(A24, A25) and the flow node and the map in step to the flows below (A26,
K-20). Wherever a flow names a node of a run or of a flow version, a node
inside a flow node is named by its node path and element indexes (State 1),
and an order by `node_id` is an order by node path (A26 rule 7). They name who triggers, what
crosses each boundary, who decides next, who produces each result and each
failure. They do not yet freeze State 5 public APIs or State 6 Python
signatures; the names of store calls stay the closed set `record_change` of
State 3.

Every flow enters through `module:surface`, which handles one request at a time
to its end (A18 rule 3) and applies A16 rule 1 in its order — size, token,
message depth, operation schema with the JSON texts the request carries,
actor — before any operation's own check. A refusal there
reaches no other module and records nothing. A request naming a record that
does not exist is refused as an unknown reference by the module that owns the
record, recording nothing (State 0) — a contract version or binding named
inside a composed flow version's content is not such a request: the version
is kept and its proof fails phase 1 (A05 rule 7), while a flow version a flow
node names is refused at composition (A26 rule 2) — except in the inspection, trace and
repair reads `module:surface` assembles from `store` itself, where `surface`
gives that refusal (State 3, "Inspection, traces and the repair view"); the closed set of refusal codes is State
5's (K-17). Every identity of a content record
is computed by the module that writes it through `module:canonical_values` (A01
rule 1); an equal submission returns the existing record and records nothing for
it (A01 rule 4). A flow references `module:canonical_values` only
where its own steps compute an identity, write a value's canonical JSON — the
values, body and description of a service request among them (60_contracts.md
decision 71) —, fit a value to a port or compare disclosure classes.

Every record is written through `module:store`, one call and one transaction
(K-17). A flow references `module:store` only where its own steps use a
capability of it beyond that: reading records, value bytes, the spool, paging,
the start. A step that says "writes" means one such store call by the module
named; a store call that fails changes no record (A18 rules 3-4) and the request
is answered as an internal error by `module:surface` (A16 rule 7) — except the
removal of a run's spool after the record that ends or releases the run, which
fails nothing and is finished by the next start (A18 rule 4). Every
timestamp a step records comes from `module:clock`; a flow
references the clock where a step stamps a time it names or sets a deadline.
`module:installation` is referenced wherever its facts are read: the token list
for every request, the manifest source and selected instances, credentials.

## `flow:author_and_admit_function`

### Trigger

An agent with the author right issues a contract version, adds trial cases to
it and submits an implementation; any agent may then try a submitted
implementation on the corpus — trying names an existing implementation and
never runs code that was not submitted (A04 rule 6; State 0, A16 rule 3).

### Boundary

`module:surface` checks the request's token against
`capability:installation.current_token_list` (A16 rules 1–2) and admits the request and decides only whether the caller may make
it. `module:functions` owns every rule of the flow: the contract version and its
ceilings (A02), the slot and its purpose (A01 rule 5), the trial cases and the
corpus (A04 rule 1), trying, admission and the kernel's activation (A04 rules
2–4, 6). `module:sandbox` executes the agent's code and owns how an execution
ends (A03); `module:sandbox_runner` owns what happens inside the environment —
the runner's text, its command line and the report it sends (decision 32).
`module:canonical_values` computes identities, judges whether a
schema is within the supported subset, fits values to ports and orders
disclosure classes; it decides nothing about what a failed fit
means. `module:store` holds every record and every byte; it decides
nothing.

`module:installation` gives the current token list; `module:clock` the
sandbox's deadline and the records' times.

Crossing models: the request's contract content enters `module:functions` and
leaves as ContractVersion M03 (and Slot M02 when new); trial values enter as
port values and leave as TrialCase M06 and StoredValue M21; implementation code
enters and leaves as Implementation M05; one implementation, one case's inputs
and the contract's ResourceBounds M04 cross into `module:sandbox`, and one
execution outcome with its outputs crosses back; TrialExecution M07,
AdmissionVerdict M08 and Activation M09 are written by `module:functions`.

### Steps

1. **Issue a contract version.**
   `capability:functions.issue_contract_version` takes the contract content.
   It checks the purpose rule first (A01 rule 5: a new slot name needs a
   purpose; an existing slot refuses a different one). It then computes
   `contract_version_id` with `capability:canonical_values.content_identity`;
   an equal version is returned unchanged and does not become current again
   (A01 rule 4), without the A02 rule 1 checks, which bind only a new version —
   so an equal one is returned even after a release lowered a ceiling below its
   bounds (A20 rule 4). A new version is checked against the A02 rule 1
   conditions in their order, naming the first failure, each port's schema
   judged by `capability:canonical_values.schema_supported`; a bound above its
   ceiling or omitted is refused, never clamped (A02 rule 2). Then one
   `capability:store.record_change` writes the ContractVersion, and the Slot
   when the name is new, and makes it the slot's current contract version.
   The answer is the version with its identity. Next decision: the agent's.
2. **Add trial cases.** `capability:functions.add_trial_case` takes a contract
   version and the case's input values, expected outputs optional. It checks
   each value against its port with `capability:canonical_values.fit_port_value`,
   ports in name order — presence, carriage, schema,
   size — and the size ceilings `stored_value_bytes_max` and
   `trial_fixture_bytes_max`, naming the first failure (A04 rule 1). A
   request field over those bounds never gets here: `module:surface` refuses
   it at schema validation (A16 rule 4); the check of `module:functions`
   decides for the canonical value and for captured cases, which do not
   arrive as a request field. Value
   bytes and file fixtures go to the content-addressed area through
   `capability:store.put_value_bytes`, which stores equal bytes once (A18 rule
   4); `module:functions` writes their StoredValues, a `many` port's stored
   schema from `capability:canonical_values.array_schema` (M21) — an input with the class its
   contract input port declares, an expected output with the highest class of
   the case's inputs (M21, A07 rule 3) — and the TrialCase in one
   `capability:store.record_change`. The case's place in the corpus is the
   store's order of first addition; an equal case is that case and keeps its
   place. Next decision: the agent's.
3. **Try an implementation (optional, any agent).**
   `capability:functions.try_implementation` names an existing implementation
   and optionally cases. Unknown cases, cases of another contract version, a
   case named twice and an empty corpus (`empty_corpus`) are refused before
   anything executes (A04 rule 6). Each case, in corpus order, is one call of
   `capability:sandbox.execute_function` with the implementation's code, the
   case's inputs and the contract's bounds; the sandbox writes the runner from
   `capability:sandbox_runner.runner_source` into the exchange directory,
   starts it with `capability:sandbox_runner.runner_arguments` — the
   descriptors it writes to passed by inheritance at their own numbers —,
   sets its wall deadline from a `capability:clock.monotonic_ns` reading,
   reads what the runner sent with `capability:sandbox_runner.read_runner_report`
   and returns one outcome of
   the closed A03 rule 5 order and, on success, outputs that fit the output
   ports. `module:functions` stores the value outputs through
   `capability:store.put_value_bytes`, each StoredValue with the highest class
   of the case's inputs, computed by
   `capability:canonical_values.highest_disclosure_class` (A07 rule 3), and
   records a file output by its facts only — digest, size and media type, no
   class (M07) —, compares them with the expected outputs by digest (A04
   rule 3) and writes one TrialExecution per case. No verdict, no activation.
   The answer is the trial evidence per case.
4. **Submit an implementation.** `capability:functions.submit_implementation`
   takes code for one contract version and computes `implementation_id` from
   the code with the contract version (K-04). A new implementation is written;
   an equal one is that implementation, first submitter kept (A01 rule 4). It
   then reads the corpus in store order through
   `capability:store.read_records` and computes the current corpus digest
   (A04 rule 2):
   - when an AdmissionVerdict for this implementation and this digest exists,
     that verdict is used and nothing executes;
   - otherwise admission runs every case of the corpus in corpus order, each
     through `capability:sandbox.execute_function` and recorded as one
     TrialExecution as in step 3, never stopping early; the verdict is
     `admitted` exactly when the corpus is non-empty and every case passed,
     else `refused` with `empty_corpus` or the first failing case and its
     outcome (A04 rule 3), and is written by `module:functions`.
5. **Activate what is admitted.** On `admitted`, `module:functions` asks
   `capability:functions.current_activation` for the slot's contract version;
   when the implementation is not already current, it writes an Activation by
   the kernel, stamped with `capability:clock.kernel_now`, in the same request (A04 rule 4, K-15: the kernel is the actor).
   When it is already current, nothing is recorded. On `refused`, nothing is
   activated and the current activation keeps serving.
6. `module:surface` returns the implementation with its verdict and, when one
   was written or already current, its activation.

### Outcomes

- A contract version with its identity — new, or the existing equal one; a new
  slot name creates the slot. Produced by `module:functions`.
- A trial case with its identity and corpus place. Produced by
  `module:functions`.
- Trial evidence per case: outcome, output digests, pass or
  `output_mismatch`. Produced by `module:functions` from outcomes produced by
  `module:sandbox`.
- An implementation with its AdmissionVerdict, and when admitted an Activation
  by the kernel, so the slot serves the new code at once. Verdict and
  activation produced by `module:functions`; no human records, edits or waives
  either (A04 rule 8).
- Nothing in this flow touches a service, a flow or a run.

### Errors

- Size, token, schema and actor refusals: produced by `module:surface` before
  any operation (A16 rules 1, 3, 4); an agent without the author right asking
  to issue, add or submit is refused there. A caller-supplied content identity
  is refused by the operation (A01 rule 1).
- A trial value or fixture over its bound as a request field: refused by
  `module:surface` at schema validation, before `module:functions` (A16
  rule 4).
- Purpose, ceiling, port and case-fit refusals, unknown or foreign cases,
  `empty_corpus`: produced by `module:functions`, which names the first failing
  condition of the rule's order. Each refusal records nothing.
- A refused verdict is a result, not an error: it names the first failing case
  and its outcome (`timeout`, `resource_exhausted`, `sandbox_violation`,
  `crashed`, `contract_violation` from `module:sandbox`, or `output_mismatch`
  from `module:functions`). No failure is ever success (State 0).
- Cleanup duty: `module:sandbox` completes an execution only after every
  process is reaped and the exchange directory removed. If it cannot confirm
  that, it reports the execution `crashed` with `cleanup_failed`, output
  discarded (A03 rule 7), and stops nothing itself. `module:functions` writes
  that TrialExecution, then executes no further case and writes no verdict and
  no activation; `module:surface` answers with an internal error and ends the
  process (State 3, "Unconfirmed cleanup"). What was written stays; the next
  submission of the same implementation finds no verdict and runs admission
  again (A04 rule 2).
  No spool is involved: trial values live in the content-addressed area.
- `module:surface` translates every refusal into an answer that carries no
  host path, credential or stack trace (A16 rule 7); an agent receives a
  `personal_data` value of a case or a classified `failure_detail` only as
  digest or length and class (A07 rules 4 and 5).

## `flow:propose_and_accept_binding`

### Trigger

An agent proposes an operation binding for one operation of one service; the
owner accepts it, or leaves it proposed (State 0 question 6).

### Boundary

`module:surface` checks the request's token against
`capability:installation.current_token_list` (A16 rules 1–2) and admits the request: any agent may propose, only the owner
accepts (A16 rule 3). `module:bindings` owns reading the manifest record, the
proposal checks in their order, the digest pin and acceptance (A08).
`module:service_invoker` owns the request-shape rules a binding's ports must
satisfy (A09 rules 2 and 3) and offers them to `module:bindings`; it sends
nothing in this flow. `module:canonical_values` measures the manifest
record's depth, judges whether each port's schema is within the supported
subset and computes the digest of the operation's capability entry.

`module:installation` gives the token list, the manifest source and the
selected instance.

Crossing models: the proposal — `service_id`, operation name and ports with
their schemas and classes — enters `module:bindings`; the ports cross into
`module:service_invoker` with the operation's method and path and come back as
a shape verdict; the capability entry crosses into `module:canonical_values` and
comes back as `record_digest`; Binding M11 is written by `module:bindings`. The
manifest location and revision fixed at start (M28) and the selected instance
come from the installation.

### Steps

1. **Propose.** `capability:bindings.propose_binding` takes service, operation
   and ports. The proposer states no effect class and no key fields; a request
   that does is refused, because both are copied from the manifest (M11, A08
   rule 5). It refuses a malformed `service_id` before a path is built, reads
   `<manifest_location>/<service_id>.json` at the configured revision, both
   from `capability:installation.manifest_source` (A08 rule 1), and runs the A08 rule 5 checks in their order, naming the first
   failing one: record — valid JSON whose depth, measured before it is parsed
   with `capability:canonical_values.json_depth`, is within `json_depth_max`
   (A20 rule 1) —, duplicate entry names, operation present, effect class
   one of the five, invocable (A08 rule 3, A09 rule 1), the key syntax for an
   operation other than `read`, the instance
   `capability:installation.selected_instance_name` selects, with an
   `api_base_url` and no repeated or invalid required header, key fields as
   `value` input ports (A08 rule 4),
   request shape through `capability:service_invoker.check_request_shape`, then
   the contract-port rules — each port's schema within the supported subset,
   judged by `capability:canonical_values.schema_supported` (A02 rule 1) — and
   classes of M01.
2. **Pin.** `module:bindings` computes `record_digest` of the one capability
   entry with `capability:canonical_values.content_identity` (A08 rule 2),
   and writes the Binding `proposed` with effect class, key fields and digest
   copied from the manifest through `capability:store.record_change`, which
   mints `binding_id` inside that change (A01 rule 2, State 3). The answer
   is the proposed binding. Next decision: the owner's.
3. **Inspect.** The owner, or any agent, reads the proposal through
   `capability:bindings.read_binding`, as `module:surface` returns it.
4. **Accept.** `capability:bindings.accept_binding`, owner only: an unknown
   `binding_id` is refused; an `accepted` binding is returned unchanged; a
   `proposed` one is read against the manifest again as before a send (A08
   rule 6) and, on the first failing check in A08 rule 5 order, refused naming
   it — `binding_stale` when only the digest differs (A08 rule 7). Otherwise it
   becomes `accepted`. Next decision: the agent's, who composes a flow version
   that names it (`flow:compose_prove_activate_flow`); a version whose proof
   failed only because this binding was `proposed` is proven again without a
   new version (A05 rule 6).

### Outcomes

- A proposed binding with its identity, effect class, key fields and pinned
  digest. Produced by `module:bindings`.
- An accepted binding. Produced by `module:bindings`; only the owner's request
  reaches this step.
- A proposal the owner never accepts stays proposed; nothing expires it.
- The manifest is never written (A08 rule 8); no service is called.

### Errors

- Actor refusal: an agent's acceptance is refused by `module:surface` before
  `module:bindings` sees it (A16 rule 3).
- Manifest mismatch on proposal, and the same checks on acceptance, with
  `binding_stale` for a changed digest: produced by `module:bindings`, the
  first failing check named. A request-shape failure is judged by
  `module:service_invoker` and reported by `module:bindings` as that check.
- A refusal records nothing. No cleanup duty: the flow writes one record at
  most and opens no file but the manifest record, read only.

## `flow:compose_prove_activate_flow`

### Trigger

An agent composes a flow version and asks for its proof; the agent or the owner
asks to activate a proven version.

### Boundary

`module:surface` checks the request's token against
`capability:installation.current_token_list` (A16 rules 1–2) and admits the request: any agent composes and proves; the owner
or any agent asks to activate, an agent only a `read` version (A16 rule 3,
A06). `module:flows` owns composition with its pre-proof refusals, the purpose
rule for flows, the nine-phase proof, the highest effect class and activation
(A05, A06), and the proof-time reach of classes (A07 rule 2).
`module:functions` answers which contract version a function node names;
`module:bindings` answers a binding's status and declared classes.
`module:canonical_values` computes the version's identity, compares schemas by
canonical form and orders classes.

`module:installation` gives the token list.

Crossing models: the version content — nodes, edges, guards, constants, flow
ports, purpose — enters `module:flows` and is written as FlowVersion M13 with
its nodes and edges (M14–M16) and its constants' StoredValues M21; ContractVersion
M03 and Binding M11 cross up into the proof by read; ProofResult M17 leaves as
the answer and is not stored; FlowActivation M18 is written by `module:flows`.

### Steps

1. **Compose.** `capability:flows.compose_flow_version` checks the purpose
   rule first (A01 rule 5: a new flow name needs a purpose and creates the
   flow), then the pre-proof refusals of A05 rule 7 in their order — an empty
   node id, repeated node ids, repeated flow port names, a `file` flow port, a flow input without
   a class, a flow output with one, a constant whose value does not fit the
   schema declared with it, a flow node naming a flow version
   `capability:flows.read_flow_version` does not find (A26 rule 2). A refused composition is not a version and
   records nothing. Otherwise it computes `flow_version_id` with
   `capability:canonical_values.content_identity`, sorting order-free lists as
   A01 rule 1 says; an equal version is returned unchanged. A new version is
   written with its constants, each with the class the agent declared (A07
   rule 3).
2. **Prove.** `capability:flows.prove_flow_version` runs the nine phases of
   A05 rule 1 in their fixed order and returns the first failure with its
   phase, node or edge and reason, or `proven`. Phase 1 reads each function
   node's contract version through
   `capability:functions.read_contract_version` and each operation node's
   binding through `capability:bindings.read_binding`, which must be
   `accepted`; for a flow node it proves the named version with
   `capability:flows.prove_flow_version`, a failure failing the parent at that
   node with the inner path (A26 rule 2), and adds each node's executing count
   against `flow_expanded_nodes_max` in `node_id` order (A26 rule 6). Phase 5
   checks every `map_over` port of a node (K-20) and refuses a mapped flow
   node whose version has a `many` or skippable output (A26 rule 4). Phase 3 compares the ports' own `value_schema`s as equal canonical JSON (A05
   rule 2); phase 2 compares a constant's declared schema with its port's
   stored schema, a `many` port's from `capability:canonical_values.array_schema` (M21).
   Phase 8 computes the class that can reach each source (A07 rule 2) with
   `capability:canonical_values.highest_disclosure_class` and refuses an edge
   into an input accepting less; at a flow node's input the class accepted is
   the named version's flow input class (A26 rule 3). The proof also yields
   the highest effect class, operations inside flow nodes included (A05 rule
   5, A26 rule 11). The answer is the version with its proof result; the
   version is kept either way. Next decision: the agent's — fix and compose
   again, or ask to activate.
3. **Activate.** `capability:flows.activate_flow_version` checks in A06 rule 4
   order: it proves the version again and refuses an unproven one with its
   failure; it refuses an agent asking for a version above `read`, even an
   already active one, and keeps nothing for the owner; it returns the active
   activation unchanged when the version already is active, read through
   `capability:flows.active_flow_version`; otherwise it writes a FlowActivation
   that replaces the previous one at once — by the kernel when the highest
   effect class is `read`, by the owner otherwise. Runs already started keep
   their pinned version (A12 rule 2). Next decision: whoever runs the flow
   (`flow:run_read_only_flow`, `flow:run_effect_with_approval`), and for an
   effectful flow the owner, who may grant standing approvals for its nodes.

### Outcomes

- A flow version with its identity, kept whether proven or not. Produced by
  `module:flows`.
- A proof result: `proven` with the highest effect class, or the first failure.
  Produced by `module:flows`, computed on demand and not stored (A05 rule 6).
- The flow's active version and its FlowActivation naming the kernel or the
  owner as actor (K-15). Produced by `module:flows`.
- A new version inherits no activation, approval or grant (A06 rule 5).

### Errors

- Actor and schema refusals: `module:surface` (A16 rules 1, 3, 4). An agent's
  activation of an effectful version is not an actor refusal: it depends on the
  record named and is refused by `module:flows` (A16 rule 1, A06 rule 3).
- A constant over `stored_value_bytes_max` as a request field: refused by
  `module:surface` at schema validation (A16 rule 4), before composition.
- Purpose and pre-proof refusals: `module:flows`, recording nothing. A
  constant whose value does not fit the schema declared with it is one of
  them (A05 rule 7), so every kept constant is a validated StoredValue (M21);
  a constant whose declared schema is not its port's stored schema, or whose
  port is missing, is a proof failure of phase 2, not a composition refusal
  (A05 rules 1 and 7).
- A proof failure is a result, not an error; activation turns it into a
  refusal with the same failure. `module:functions` and `module:bindings`
  only answer reads; they decide nothing for the proof.
- No cleanup duty: composition and activation are single store calls; a proof
  writes nothing.

## `flow:run_read_only_flow`

### Trigger

The owner or an agent runs a flow whose active version has highest effect
class `read` — acceptance case 2: functions the agent just admitted, over
declared read operations, returning an analysis.

### Boundary

`module:surface` checks the request's token against
`capability:installation.current_token_list` (A16 rules 1–2) and admits the request; the owner or any agent may run (A16 rule
3), and it answers only once the run rests or ends (A18 rule 3).
`module:runs` owns the start checks and pins, the advance inside the request,
the trace except for the operation attempts recorded by `module:effects`, and the run's answer
(A12, A13 rule 1, A15). `module:run_graph` derives from the trace, writing
nothing, the order of execution, guards, maps, failures, waits and the status
(A13 rules 2–10). Only this facade calls the four planning modules. It passes
the pinned instance address and facts between them. `module:run_conclusions`
returns element and node conclusions and available outputs. `module:run_delivery`
returns edge and port states, sources and propagation drafts.
`module:run_readiness` returns positions, ready work with input sources or
a length violation draft. `module:run_summary` returns the status, surviving
waits, work suppression and output results. Only the resulting plan crosses
back to `module:runs`. No planning call sends, writes or owns a spool.
For delivery after selection, `module:run_values` builds, writes and checks every value a
run derives for delivery (A13 rules 3 and 6; decision 32). `module:flows`
answers the active version and its graph. `module:functions` answers the
current activation and an implementation's code and bounds. `module:sandbox`
executes each function element, the runner inside it being
`module:sandbox_runner`'s. `module:effects` reaches each operation element and records each
attempt, even for `read`; for `read` it writes no EffectAttempt and
asks no authority (A10 rule 6). `module:bindings` checks the binding is current
before the send. `module:service_invoker` builds and sends the one request.
`module:canonical_values` fits values and computes identities and classes.

`module:installation` gives the token list, the manifest source, the selected
instance and the credential; `module:clock` the deadlines and the records'
times; `module:store` the run's records, value bytes and spool.

Crossing models: the run's input values enter `module:runs` and become
StoredValues M21 of their port's class; Run M19 pins FlowVersion M13 and one
Implementation M05 per function node; per function element the code, inputs
and ResourceBounds M04 cross into `module:sandbox` and an outcome with outputs
comes back; per operation element `module:runs` passes to `module:effects` the
run id, the pinned version, that the run has not ended, and the element's
inputs; ManifestOperation M10 crosses from `module:bindings` to
`module:service_invoker`; the response's value outputs come back as
StoredValues and its file outputs as SpooledFiles M22, each of the binding's
declared class; NodeExecution M23 records and WaitingPoint M20
records are the trace and the rest state.

### Steps

1. **Start.** `capability:runs.start_run` checks in A12 rule 1 order and
   refuses the start without creating a run on the first failure: the flow
   has an active version (`capability:flows.active_flow_version`); the request
   supplies exactly the flow's input ports; each value, in port name order,
   fits with `capability:canonical_values.fit_port_value` and is within
   `stored_value_bytes_max`; every function node's contract version has a
   current activation (`capability:functions.current_activation`), inside its
   flow nodes too (A26 rule 9). It reads the pinned graph and every version a
   flow node names through `capability:flows.read_flow_version`, writes the
   Run `running` with its pins — a function node inside a flow node pinned by
   its node path — and its `started_position` (`module:store`), starter and start time
   (`capability:clock.kernel_now`), and the input values with their
   identities (`capability:canonical_values.content_identity`), their port's
   stored schema, from `capability:canonical_values.array_schema` for a `many` port (M21), and their port's
   class.
2. **Plan before acting.** For every advance, `module:runs` reads the trace
   through `capability:store.read_records` and asks `capability:run_graph.plan_run`
   with the run, its context, pinned version and all transitively named versions,
   the function and operation port declarations, that trace and one
   `capability:clock.kernel_now` reading shared by all drafts in this call.
   The following decisions use that same history throughout the call.

   - **Resolve inputs.** The facade starts with run inputs and constants.
     For each receiving port it obtains the facts of all its sources, even
     when a predecessor is declared later. It calls
     `capability:run_delivery.derive_run_delivery` with those facts and the
     incoming wiring. Only a successful source permits a guard read, from
     that source's guard port. The result distinguishes delivered, still
     possible and closed inputs. A failed predecessor overrides guard closure.
     The facade passes availability through unmapped flow boundaries port by
     port, retaining the source variant, original reference and any list
     position when a receiving name changes (decision 82). With the facts
     of a receiving node it passes that node's conclusion from its
     whole-node records, which needs no positions. Delivery reads from the
     provider table whether that conclusion settles the node (decision 85).
   - **Find positions.** For a node that needs all its inputs together,
     the facade asks `capability:run_readiness.choose_run_node` for positions
     and input sources only when **every** input port has a value, including
     ordinary ports (A13 rule 2). Until then the node cannot be selected.
     If a predecessor failed, only upstream failure applies. Otherwise a
     port closed by guards gives only a skip. With an input still pending
     and neither condition, there is no draft. In all three cases lengths
     of lists on other ports cannot cause a refusal (A13 rules 4, 5 and 10).
     Unmapped flow wiring still resolves each port independently.
     With all inputs present, equal positive lengths pair the same position
     of every mapped input. All empty lists give a whole-node candidate
     without an index and with the original list sources. Unequal lengths
     give a candidate for refusal at selection, with no executable element.
     This first use of readiness supplies no refusal draft. The facade
     keeps every returned set of positions and removes none by history.
   - **Establish conclusions.** The facade asks
     `capability:run_conclusions.conclude_run_node` about recorded evidence
     for the node, including a whole-node record even when there are no
     positions. The conclusion owner uses the latest function attempt and
     asks `capability:effects.operation_element_conclusion` for operation
     elements under the supplied context (A11 rule 3). A whole-node skip,
     upstream failure or length violation settles the node. A completed
     empty case supplies its recorded outputs and cannot be selected again.
     A function or operation node with positions has exactly one element
     state per position, not reached where nothing is recorded.
     No inner graph runs for empty or unequal lists.
   - **Resolve nesting.** The facade repeats these decisions for each
     actual position of a mapped flow, using its indexed enclosing path
     and that position's inputs. For an unmapped flow it follows the named
     graph once as wiring. Flow ports come from the named version. Only
     function and operation port lookup omits enclosing indexes (decisions
     74 and 83). The facade returns member conclusions and available flow
     outputs to the conclusion owner. Each mapped flow element needs every
     flow output to succeed. For successful nonempty groups the conclusion
     owner asks `capability:run_values.assemble_mapped_lists` once for all
     outputs taken by edges, with references in position order. A ceiling
     failure withholds every list and fails the node without a new record.
     These results feed downstream ports in this call. The proven acyclic
     graph and finite positions bound the dependencies.
   - **Propagate or select.** The facade gives the delivery owner the
     receiving node's conclusion and port states. Only unsettled nodes
     can receive a skip or upstream failure draft. A node is settled when
     the provider table of settling conclusions says so for its
     conclusion; an absent or waiting conclusion does not settle
     (decision 85). If any such drafts
     exist, pass them to the summary and omit selection in this plan. Drafts never count
     as recorded evidence in this call.
     Otherwise the facade gives the readiness owner every set of
     positions it obtained, of every node kind, with all conclusions and
     inner choices. The readiness owner alone applies the history: it
     excludes settled nodes and offers only elements not reached. Compare eligible siblings by node path, including
     an unequal-length candidate at its own path (A13 rules 2 and 10).
     Inside a selected mapped flow take the first position with work
     before comparing inner paths there (A26 rule 8). Waiting or failed
     positions cannot block a later one. Apply this order also to a
     selection that would refuse a node. Only the overall winner can
     produce a selection result. If it has unequal lists the readiness
     owner returns one whole-node `contract_violation` draft with canonical
     port lengths and no next node. Otherwise it returns the next node
     with its eligible elements in list order and sources in port-name
     order. Thus a ready sibling a precedes a length refusal at z. Once
     recorded, the refusal settles z on every later plan (decision 76).
   - **Summarize.** The facade calls `capability:run_summary.summarize_run`
     with refusal evidence, conclusions, waits, draft and work availability
     and output port states. Owner refusal suppresses drafts and work.
     Otherwise any draft or ready work keeps the run running. At rest waiting reasons decide
     before node conclusions. An ended run keeps no waits (decision 43).
     Return produced outputs and a reason for each missing one. The facade
     returns the plan with root edges in declared order, outputs by name,
     and element states, drafts and waits by node path then indexes.
     Reporting order does not select work.

   **Act on the plan.** If drafts exist, go directly to step 4. With neither
   drafts nor work go to step 5. Otherwise `module:runs` takes the selected
   elements in order. For each it hands each source to
   `capability:run_values.deliver_input`, which writes
   what is not yet written — a list element, a mapped node's list — and then
   checks it against the target port with
   `capability:canonical_values.fit_port_value` — a list on a `map_over` port
   as a list, each element against that port. On a misfit `module:runs`
   records `contract_violation` without invoking the target and continues
   with the next selected element (A13 rule 3). With fitting inputs a mapped node over an
   empty list executes nothing: the empty list fits as a list, the node's
   other inputs are delivered and checked as always, and its outputs come
   from `capability:run_values.empty_list_outputs` (A13 rule 6). `module:runs`
   writes the sole record for the empty case, including a mapped flow,
   and goes to step 4. A remaining read operation goes to step 3. For a remaining
   function element `module:runs` reads the pinned implementation's code
   and bounds through `capability:functions.read_implementation`, the inputs'
   bytes through `capability:store.read_value_bytes`, and calls
   `capability:sandbox.execute_function`, which sets its wall deadline from a
   `capability:clock.monotonic_ns` reading. On success each output fits its
   source port, a failure concluding this node `contract_violation` (A13 rule
   3); a value above `stored_value_bytes_max` concludes
   `contract_violation` with `value_too_large` (A15 rule 4). Output classes are
   the highest class received
   (`capability:canonical_values.highest_disclosure_class`, A07 rule 3); files
   go to the run's spool through `capability:store.spool_file`. `module:runs` writes the element's NodeExecution and
   the outputs. A mapped node runs its elements in list order (A13 rule 2, 6).
3. **Read operation element.** `capability:effects.reach_operation_element`
   runs the A09 rule 6 pre-send checks in their order:
   `capability:bindings.check_binding_current` returns the current
   ManifestOperation — read at `capability:installation.manifest_source`,
   with the instance `capability:installation.selected_instance_name` names —
   or `binding_stale`; `capability:service_invoker.prepare_request` judges the
   instance, resolves the credential through
   `capability:installation.resolve_service_credential` and places the inputs,
   JSON values as `capability:canonical_values.canonical_bytes`, naming the
   first failure. The request's description is written with
   `capability:canonical_values.canonical_value_bytes`; a body without a file
   input is the `capability:canonical_values.canonical_value_bytes` of the
   mapping from the name of each input not used in the path to the port's
   canonical JSON; a body with a file
   input is the multipart body of A09 rule 2, whose value parts carry the
   ports' canonical JSON. A failure concludes `operation_failed` with nothing sent.
   Otherwise `capability:service_invoker.send_prepared_request` sends once,
   within the transport deadline set from a
   `capability:clock.monotonic_ns` reading — no redirect, proxy or retry — and names the outcome from the `read` column of
   the A09 rule 5 table; a 2xx answer with value output ports whose body, measured
   as a whole before it is parsed with `capability:canonical_values.json_depth`,
   is deeper than `json_depth_max` is `contract_violation` (A20 rule 1).
   `module:effects` writes one NodeExecution for the attempt. A
   `service_unreachable` record has no outputs and leaves the element
   waiting (A13 rule 5). It settles only that attempt. On replanning the
   operation conclusion is waiting, so neither the element nor a dependant
   needing its output can run. Other ready work continues. Only an explicit
   resume reaches this waiting element again (A14 rule 2). On success
   `module:effects` records the outputs with the binding's class, a returned
   file going to the run's spool.
4. **Propagate.** When the plan returned drafts, `module:runs` writes all
   of them in one store change in node path then index order (A15 rule 1),
   without executing any candidate from that plan. Otherwise each selected
   element has its own change as above. After the draft batch or the last
   selected element, return to step 2 with the new trace. A derived failure
   can propagate another step only after its record is present.
5. **Rest or end.** `module:runs` asks
   `capability:run_values.record_flow_output` to record each produced output
   and writes the final status, waits and output references. When nothing executes and nothing waits, the run ends
   `succeeded` or `failed` (A13 rule 7) and the spool of a `succeeded` run is
   emptied (A14 rule 4). An element `service_unreachable` waits and the run
   rests `pending` after every other ready node has run (A13 rule 8;
   continued by `flow:wait_resume_resolve_cancel`). `capability:runs.read_run`
   returns the recorded status and produced outputs. Once ended it obtains
   missing-output reasons from the same read-only plan in step 2 without
   acting on it, including after cancellation (decision 30).
   `module:surface` returns it, masked under A07 for an agent.

### Outcomes

- A run of the active version with its answer: `succeeded`, `failed`, or
  resting `pending`. Produced by `module:runs` from the trace.
- One NodeExecution per recorded attempt, including an unreachable read.
  `module:effects` records the operations it reaches. `module:runs` records
  function elements, receiving misfits before invocation, whole-node empty
  cases and length refusals, skips and upstream failures.
- No EffectAttempt, no approval and nothing a service keeps: every operation
  is `read` (acceptance case 2, "releasing nothing").

### Errors

- Start refusals of A12 rule 1, no run created: `module:runs`. Actor and schema
  refusals: `module:surface`.
- Function outcomes `timeout`, `resource_exhausted`, `sandbox_violation`,
  `crashed`, `contract_violation`: produced by `module:sandbox`, recorded by
  `module:runs`; port violations on delivery: found by `module:run_values`,
  recorded by `module:runs`; `value_too_large`: produced and recorded by
  `module:runs`; a mapped list over `stored_value_bytes_max` or nested deeper
  than `json_depth_max`: measured by
  `module:run_values`, its node failed by `module:run_conclusions` with no record.
- Pre-send failures: `binding_stale` by `module:bindings`, instance, credential
  and input placement by `module:service_invoker`; both concluded
  `operation_failed` by `module:effects`. Send outcomes `operation_refused`,
  `operation_failed` (3xx), `contract_violation`: named by
  `module:service_invoker`, recorded by `module:effects` — except a returned
  file over the run's spool ceiling, which `module:effects` names
  `contract_violation` itself when it spools the file, since
  `module:service_invoker` never sees the spool (State 3).
  `service_unreachable` is a wait, not a failure (A13 rule 5).
- A failed node stops only its dependants (`upstream_failed`); independent
  branches finish (K-09).
- Cleanup duty: `module:sandbox` confirms cleanup of each execution or
  reports it `crashed` with `cleanup_failed` (A03 rule 7). `module:runs` then
  writes that element's NodeExecution, advances nothing further and writes no
  run status; `module:surface` answers with an internal error and ends the
  process (State 3, "Unconfirmed cleanup"). The run, left `running`, is
  advanced at the next start (`flow:start_and_recover_kernel`) with that
  element concluded failed; if the store refused that NodeExecution, the
  element has no concluded record and the next start executes it again (K-09,
  A03 rule 7). A `failed` run keeps its spool until it is
  released (`flow:capture_failure_and_repair_slot`).

## `flow:run_effect_with_approval`

### Trigger

The owner or an agent runs a flow whose active version the owner activated and
which holds operation nodes above `read` — acceptance case 1: an invoice photo
taken into custody through the owning service's declared operations. The owner
approves or refuses each effect that needs approval — not a `draft-write`
send, whose authority is the version's FlowActivation, except a resend after
`not_applied` (A10 rule 1) — and may grant or revoke a standing approval
for a node of the active version.

### Boundary

`module:surface` checks the request's token against
`capability:installation.current_token_list` (A16 rules 1–2) and admits the request: anyone who may run starts it; only the
owner approves, refuses, grants and revokes (A16 rule 3). `module:runs` owns
the run, as in `flow:run_read_only_flow`, and checks first whether the run has
ended. `module:effects` owns the element's reach in A11 rule 1 order:
pre-send checks, authority, the in-flight EffectAttempt, the send, the outcome
record; approvals, grants and their coverage by `request_digest` (A10, A11).
`module:bindings` checks the binding is current. `module:service_invoker`
builds the request, its description and `request_digest`, and sends it once.
`module:flows` answers the active version and its nodes for a grant.
`module:canonical_values` computes the request digest and the idempotency key.

`module:installation` gives the token list, the manifest source, the selected
instance and the credential; `module:clock` the transport deadline;
`module:store` value bytes and the spool.

Crossing models: from `module:runs` to `module:effects` the run id, pinned
version, that the run has not ended, and the element's inputs; ManifestOperation
M10 from `module:bindings` to `module:service_invoker`; the request description
and `request_digest` back to `module:effects`; EffectApproval M24 with its
preview, StandingGrant M25 and EffectAttempt M26 written by `module:effects`;
the concluding NodeExecution M23 written by `module:effects` in its outcome
call; the run's status and WaitingPoints M20 written by `module:runs`.

### Steps

1. **Start and reach.** `capability:runs.start_run` starts the run as in
   `flow:run_read_only_flow`. On each advance, including after the owner's
   decision, `module:runs` asks `module:run_graph` through
   `capability:run_graph.plan_run` as in step 2 of that flow. A refusal
   suppresses further work and drafts. Function nodes and `read` nodes execute as
   there. At an operation element above `read`, `module:runs` calls
   `capability:effects.reach_operation_element`. Pre-send checks come first:
   `capability:bindings.check_binding_current`, then
   `capability:service_invoker.prepare_request`, which also returns the
   request's description and its `request_digest`
   (`capability:canonical_values.content_identity` of the bytes
   `capability:canonical_values.canonical_value_bytes` gives for A10 rule 7's
   description). As in `flow:run_read_only_flow` step 3, the operation is read
   at `capability:installation.manifest_source` for the instance
   `capability:installation.selected_instance_name` names, the credential
   comes from `capability:installation.resolve_service_credential`, JSON values
   are placed as `capability:canonical_values.canonical_bytes`, and file inputs
   are read through `capability:store.read_value_bytes`. A failure concludes
   `operation_failed`; no EffectAttempt is written (A09 rule 6).
2. **Authority.** `module:effects` checks A10 rule 1 as it stands now: a
   `draft-write` node needs nothing at run time — its authority is the version's
   FlowActivation — except a resend after `not_applied`; any other class needs
   an approved, unused approval of this element whose `request_digest` equals
   the one just built, or an active grant for this node of the run's pinned
   version, when the node is not `destructive` and this is not a resend after
   `not_applied`. When both exist the approval is used. Without authority it
   writes one approval `requested` — none when one is already requested — with
   the exact inputs and preview (A10 rule 2), and the element waits with reason
   `owner_approval`. `module:runs` keeps executing every other ready node and
   rests the run `awaiting_approval`; `capability:runs.read_run` gives the
   answer. Next decision: the owner's.
3. **Send.** With authority, one store call writes the EffectAttempt
   `in_flight` naming its approval, grant or FlowActivation, with the
   `idempotency_key` computed from the key fields' values with
   `capability:canonical_values.content_identity` (A08 rule 4) and the attempt
   number the store assigns inside that call
   (State 3, "Attempt numbers"). `capability:service_invoker.send_prepared_request`
   sends once, within the transport deadline set from a
   `capability:clock.monotonic_ns` reading, the key fields travelling as the
   inputs themselves; a file the service returns goes to the run's spool
   through `capability:store.spool_file`; a 2xx answer with value output ports
   whose body, measured as a whole before it is parsed with
   `capability:canonical_values.json_depth`, is deeper than `json_depth_max` is
   `contract_violation` (A20 rule 1). A second
   store call writes the outcome: the attempt's conclusion from the non-`read`
   column of A09 rule 5, the next NodeExecution, the output values — a `many`
   port's stored schema from `capability:canonical_values.array_schema` (M21) —, and the
   approval `used` — unless the attempt ended `not_sent`.
4. **Approve.** The owner's approval enters through
   `capability:runs.continue_after_approval`: `module:runs` refuses if the run
   has ended; `capability:effects.decide_effect_approval` refuses an approval
   that is not `requested`, else records it `approved`; `module:runs` then
   reaches the element again through
   `capability:effects.reach_operation_element`, and the A11 rule 1 order starts
   again, so a pre-send check may still fail and leave the approval unused. The
   request is sent at once, in the owner's request (A10 rule 3), and the run
   advances as far as it can.
5. **Refuse.** The owner's refusal enters the same way;
   `capability:effects.decide_effect_approval` writes the NodeExecution
   `refused_by_owner`, and `module:runs` derives the run `refused` in its next
   call: nothing further is sent, other waiting elements stop waiting without
   records, waiting points are removed and the spool is emptied (A10 rule 3,
   A14 rule 4).
6. **Grant and revoke.** `capability:effects.grant_standing_approval`, owner
   only, grants a node of the flow's active version
   (`capability:flows.active_flow_version`, the node read through
   `capability:flows.read_flow_version`) whose class is not `destructive`; a
   node already granted returns the active grant. A later send of that node in a
   run pinned to that version uses the grant as its authority only where step 2
   lets it: a `state-transition` or `external-effect` send with no matching
   unused approval, not a resend after `not_applied`; a grant for a `read` or
   `draft-write` node is never used (M25, A10 rule 6).
   `capability:effects.revoke_standing_approval` ends an active grant for every
   later send; an element already waiting keeps waiting for an approval. Grants
   move no run.

### Outcomes

- The effect sent once, on the exact request the owner was shown, under the
  owner's grant, or — for a `draft-write` node — under the version's
  FlowActivation, with the declared idempotency key; its EffectAttempt `applied`,
  `not_applied`, `not_sent` or `unknown`, and the authority it used. Produced by
  `module:effects`.
- The run resting `awaiting_approval` or `pending`, or ended `succeeded`,
  `failed` or `refused`. Produced by `module:runs`.
- A standing grant, or its revocation. Produced by `module:effects`.

### Errors

- An agent approving, refusing, granting or revoking: refused by
  `module:surface` (A16 rule 3).
- Deciding on an ended run: refused by `module:runs`; deciding an approval that
  is not `requested`: refused by `module:effects` (A10 rule 3). A grant for a
  `destructive` node or for a node of a version that is not active, and a
  revocation with no active grant: refused by `module:effects`.
- Pre-send failures conclude `operation_failed` with the check named, no
  attempt, the approval left unused: `module:bindings` names `binding_stale`,
  `module:service_invoker` the instance, credential or input placement; a
  changed request digest is not a failure — the approval is no authority and the
  element asks again (A10 rule 1).
- Send outcomes: `operation_refused` (attempt `not_applied`) and
  `contract_violation` (attempt `applied`) fail the element; `not_sent` waits
  `service_unreachable`; a possibly-sent request, 3xx or 5xx waits
  `outcome_unknown`. Named by `module:service_invoker`, recorded by
  `module:effects`; both waits are continued by
  `flow:wait_resume_resolve_cancel`.
- Cleanup duty: a crash between the `in_flight` record and the outcome record
  leaves the attempt `in_flight`, turned `unknown` at the next start
  (`flow:start_and_recover_kernel`); the kernel never sends it again on its
  own. The spool is emptied when the run ends other than `failed`.

## `flow:wait_resume_resolve_cancel`

### Trigger

A run rests `pending` or `awaiting_approval`. The owner or an agent resumes
elements waiting on an unreachable service; the owner resolves an unknown
outcome; the owner cancels a run that has not ended.

### Boundary

`module:surface` checks the request's token against
`capability:installation.current_token_list` (A16 rules 1–2) and admits the request: resume by the owner or any agent;
resolve and cancel by the owner only (A16 rule 3). `module:runs` owns the run's
status, its waiting points, resume and cancel, and checks first that the run
has not ended (A13 rule 1, A14). `module:effects` owns the EffectAttempt and
its resolution, and reaches each resumed element in A11 rule 1 order.

`module:installation` gives the token list; `module:store` the run's waiting
points and records.

Crossing models: WaitingPoint M20 records name the elements and reasons;
from `module:runs` to `module:effects` the run id, pinned version, that the run
has not ended, and the element; EffectAttempt M26 is changed by
`module:effects`; the run's status, waiting points and the answer by
`module:runs`.

### Steps

1. **Rest.** A run rests with one waiting point per waiting element, reason
   `owner_approval`, `service_unreachable` or `outcome_unknown`; no time limit
   moves it (A14 rule 1). Waiting points and records are read through
   `capability:store.read_records`. `capability:runs.read_run` gives the answer with the
   outputs produced so far.
2. **Resume.** `capability:runs.resume_run` refuses a run with no element
   waiting on `service_unreachable`. Otherwise it reaches every such element
   again in the resend order of A14 rule 2, visiting each mapped flow
   position before the next regardless of inner names, through
   `capability:effects.reach_operation_element`, authority checked as it
   stands at the resume (A14 rule 2): none for a `read` element (A10 rule 6);
   for a `draft-write` element that is not
   a resend after `not_applied`, the flow activation under which the run
   started; otherwise the unused approval first, then a grant still active;
   an element whose grant was revoked waits for approval instead.
   Only after all resends does `module:runs` advance the run through
   `module:run_graph` by `capability:run_graph.plan_run`, as in
   `flow:run_read_only_flow` step 2 (A13). Elements waiting on
   approval or an unknown outcome are not touched.
3. **Resolve.** The owner's resolution enters through
   `capability:runs.continue_after_resolution`: `module:runs` refuses if the
   run has ended; `capability:effects.resolve_unknown_outcome` refuses an
   attempt that is not `unknown`, else sets it `applied` or `not_applied` with
   `resolved_by` — the only record of the resolution; no NodeExecution is
   written (A11 rule 3). `module:runs` asks for the same plan with the
   resolution now visible to the operation conclusion owner: applied
   without output ports — succeeded; applied with output ports — failed,
   `applied_outputs_unknown`; not applied — waits `owner_approval` for a fresh
   approval, even under a grant, and the resend is the next attempt
   (`flow:run_effect_with_approval` step 4): the element is not reached any
   more, so the run's advance reaches it again through
   `capability:effects.reach_operation_element`, which runs the pre-send checks
   and, finding no authority, requests the fresh approval for the request as
   built now (A11 rule 3). Either way `module:runs` only advances the run.
4. **Cancel.** `capability:runs.cancel_run` refuses an ended run; otherwise it
   ends the run `cancelled`: nothing further is sent, concluded records stay,
   waiting points are removed, undecided approvals can no longer be decided,
   an `unknown` attempt stays `unknown` (A11 rule 5), and the spool is emptied
   (A14 rule 3).

### Outcomes

- A resumed run advanced as far as it can, resting again or ended. Produced by
  `module:runs`, each resend's outcome by `module:effects`.
- A resolved attempt, `applied` or `not_applied`, with the owner as
  `resolved_by`. Produced by `module:effects`; the run's consequence by
  `module:runs`.
- A cancelled run with its trace intact and no spool. Produced by
  `module:runs`.

### Errors

- An agent resolving or cancelling: refused by `module:surface`.
- Resume with no unreachable wait, resolve or cancel on an ended run: refused
  by `module:runs`. Resolve of an attempt that is not `unknown`: refused by
  `module:effects`.
- A resend may fail its pre-send checks or end with any outcome of
  `flow:run_effect_with_approval` step 3; each is recorded there.
- Cleanup duty: cancel empties the spool; the kernel never claims an outcome
  for an `unknown` attempt, cancelled or not.

## `flow:capture_failure_and_repair_slot`

### Trigger

A function element of a run failed. The owner or an agent with the author
right captures the failed execution into its contract version's corpus; an
agent repairs the slot; the owner or an agent releases the failed run; the
owner or an agent with the author right may roll the slot back.

### Boundary

`module:surface` checks the request's token against
`capability:installation.current_token_list` (A16 rules 1–2) and admits the request — capture and rollback by the owner or an
agent with the author right; release by the owner or any agent (A16 rule 3) —
and assembles the repair view (A15 rule 6, K-12). `module:runs` owns the
conditions of capture — the record, the run and its spool — and the release;
`module:functions` copies the spooled inputs, after its own checks (A14 rule
4, A15 rule 5). `module:functions` owns adding the case, admission and
rollback (A04). `module:store` holds the content-addressed area, the spool and
paging. `module:canonical_values` fits the captured values and computes the
case's identity.

`module:installation` gives the token list.

Crossing models: NodeExecution M23 of the failed element and Run M19 are read
by `module:runs`; the spooled input files cross into the content-addressed
area through `module:store` and become digests; from `module:runs` to
`module:functions` the record's executed implementation, the contract version
named, the record's inputs and those digests; TrialCase M06 and its StoredValues M21 written by `module:functions`;
for the repair view, the slot's contract versions and implementations and a
page of NodeExecutions cross into `module:surface`.

### Steps

1. **Capture.** `capability:runs.capture_failed_execution` reads the record
   through `capability:store.read_records` and checks, in this
   order, the record — a function element that ran in the sandbox and did not
   succeed (M06) — then the run and its spool: not ended, or ended `failed` and
   not released (A15 rule 5). It calls `capability:functions.add_captured_trial_case`
   with the record's executed implementation, the contract version named and
   the record's inputs as references, spooled files as their SpooledFiles.
   `module:functions` reads that implementation's own record and checks that
   its contract version is the one named. It then refuses a FileFactsRef
   anywhere in the input tuple, even with no files, naming FileFactsRef and
   the smallest offending port by Unicode code-point order, before any input
   value or spooled-file lookup or input-byte read. With no facts-only ref,
   it fits each value with `capability:canonical_values.fit_port_value` and each file by its facts
   against `trial_fixture_bytes_max` (A04 rule 1), and only then copies each
   spooled file into the content-addressed area — read through
   `capability:store.read_value_bytes`, stored through
   `capability:store.put_value_bytes` —; it computes
   `trial_case_id` with `capability:canonical_values.content_identity` and
   writes the file-carriage StoredValues, each with the class its contract
   input port declares and its port's stored schema, from
   `capability:canonical_values.array_schema` for a `many` port (M21), and the TrialCase; an equal case is
   that case, keeps its place and writes nothing, so the corpus and its digest
   stay as they were. A new case changes the corpus digest; the serving
   implementation keeps serving and visibly lacks a verdict over the current
   corpus (A04 rule 7).
2. **Repair view.** `module:surface` takes the slot's contract versions and
   implementations from `capability:functions.read_slot` and pages, through
   `capability:store.page_records`, the NodeExecutions whose executed
   implementation is in that set, newest first, at most `page_size_max`
   (A15 rule 6), the continuation token written by `module:store` with
   `capability:canonical_values.canonical_value_bytes`; it masks under A07.
3. **Repair.** The agent submits a new implementation through
   `capability:functions.submit_implementation`; admission runs over the grown
   corpus and activates it when admitted (`flow:author_and_admit_function`
   steps 4–5). Re-submitting an earlier implementation re-runs admission the
   same way (A04 rule 5).
4. **Release.** `capability:runs.release_run` refuses a run that is not
   `failed` or was already released; otherwise it records who and when, and
   `capability:store.remove_run_spool` removes the run's files (A14 rule 4).
   Captured fixtures remain.
5. **Roll back.** `capability:functions.roll_back_slot` activates an earlier
   implementation of the slot's current contract version that holds an
   `admitted` verdict over the current corpus; naming the current one returns
   its activation and records nothing; it runs no admission (A04 rule 5).

### Outcomes

- A trial case every later implementation of the contract version must pass.
  Produced by `module:functions` once `module:runs` has checked the capture.
- The repair view of one slot. Assembled by `module:surface` from the owning
  modules' reads.
- A repaired slot: a new verdict and activation. Produced by
  `module:functions`.
- A released run with no spool. Produced by `module:runs`.
- A rolled-back slot. Produced by `module:functions`.

### Errors

- Actor refusals: `module:surface`.
- Capture refusals — a succeeded or skipped element, an operation element, a
  run released or ended other than `failed` (files gone), a foreign contract
  version, a value or fixture that does not fit or is too large: `module:runs`
  for the record and the run, `module:functions` for the contract version and
  the fit, the first failing check named.
- Release of a run that is not `failed` or already released: `module:runs`.
  Rollback to an implementation without an `admitted` verdict over the current
  corpus: `module:functions`.
- Cleanup duty: capture copies files before the run's spool can go, and only
  once every check has passed, so a refused capture copies nothing (State 3,
  "Nothing copied for a refused capture"); release
  is the only removal of a failed run's spool, and the content-addressed copy
  of a captured file is the only file that outlives its run (K-10).

## `flow:start_and_recover_kernel`

### Trigger

The host starts the kernel process — first start, a restart, or after the
kernel stopped itself on unconfirmed sandbox cleanup (A03 rule 7).

### Boundary

`module:surface` owns the start order and opens the entrance only at its end
(A16, A18). `module:installation` loads and checks the configuration (A17);
`module:canonical_values` measures its depth.
`module:bindings` checks the installed instances against the manifest (A09 rule
1). `module:store` takes the lock, checks the data directory and removes
temporary files and the spools it is told to (A18). `module:sandbox` probes
the sandbox (A03 rule 8). `module:effects` turns `in_flight` attempts into
`unknown` (A11 rule 4). `module:runs` decides which ended runs' spools go and
advances the runs left `running` (A14 rules 4, 5).

`module:clock` gives the recovery time.

Crossing models: the configuration file into `module:installation`, which
yields tokens, selected instances, credential headers and the manifest source
(M28); those instances and the manifest records into `module:bindings`; the
list of ended runs without a kept spool from `module:runs` to `module:store`;
EffectAttempt M26 and the concluding NodeExecution M23 written by
`module:effects`; NodeExecutions and run statuses written by `module:runs`.

### Steps

1. `capability:surface.serve_kernel`, its command line holding exactly one
   argument or the start stopping, calls, in this order, every step
   required and stopping the start with its reason on the first failure — a
   run spool that cannot be removed in step 7 is not a failure: it stays until
   a later start removes it (A18 rule 4):
2. `capability:installation.load_installation`: the configuration file's
   path, that argument, is absolute; the file is a regular private
   file of the kernel's user, its depth, measured before it is parsed with
   `capability:canonical_values.json_depth` of `module:canonical_values`,
   within `json_depth_max` (A20 rule 1), one JSON object of the installation's fields; no
   service twice among the selected instances or the credentials; every
   credential header name an HTTP field-name token and every secret file
   reference an absolute path; tokens at least 43 characters and pairwise
   distinct; agent names pairwise distinct — in that order, the first failing
   one named (A16 rule 1, A17 rule 1, M28).
3. `capability:bindings.check_installed_instances`: no credential header has,
   case-insensitively, the name of a required header of its instance or of a
   header the kernel sets itself, `host` included (A09 rule    1). The services checked are those the installation holds a credential for, in
   `service_id` order; for one it also selects an instance for, a manifest
   record that cannot be read or fails a check of the record itself (A08 rule
   5) stops the start naming it; a selected instance
   the record does not list fails nothing here
   (it is not invocable at send, A09 rule 6). It reads only the installation —
   `capability:installation.selected_instance_name` and
   `capability:installation.manifest_source` — and the manifest, never the
   store.
4. `capability:store.open_store`: the exclusive lock, private directory, no
   symbolic link, removal of temporary files and of value bytes no record
   names (A18 rules 1, 2, 4).
5. `capability:sandbox.probe_sandbox`: `bubblewrap` is present, it and the
   sandbox interpreter have the release's versions, and one probe execution
   succeeds (A03 rule 8).
6. `capability:effects.recover_in_flight_attempts`: every `in_flight` attempt
   becomes `unknown`, and when its attempt has no NodeExecution yet the
   `outcome_unknown` record is written with the attempt's number, its start
   time and the recovery time from `capability:clock.kernel_now` as end (A11 rule 4), and the approval the attempt
   named, if any, is marked `used` (A11 rule 1). The service is not asked.
7. `capability:runs.recover_running_runs`: first names to
   `capability:store.remove_run_spool` every ended run that does not keep its
   spool (A14 rule 4, A18 rule 4); then derives every run that has not ended — `running`, `awaiting_approval`
   or `pending` — from its records, oldest first. For each, `module:runs`
   asks `module:run_graph` through `capability:run_graph.plan_run` as in
   `flow:run_read_only_flow` step 2. Within that plan `module:run_conclusions`
   asks `capability:effects.operation_element_conclusion` (decision 32).
   No execution occurs during this derivation. A wait that
   still holds stands with its present reason — an approved element whose
   `in_flight` attempt step 6 turned `unknown` now waits `outcome_unknown`
   (A11 rule 4); an element whose approval the owner approved — a refused one wrote a
   `refused_by_owner` record, which ends the run `refused` — or whose attempt the
   owner resolved `not_applied`, is not reached and so is ready, which leaves
   its run `running`, and the advance below reaches it through
   `capability:effects.reach_operation_element`, after `not_applied` for a
   fresh approval (A11 rule 3); a conclusion — an attempt resolved `applied` included —
   is taken as it is (A14 rule 5). A run derived still waiting has only its
   lagging status and waiting points rewritten. Then, as the kernel actor, it advances every run that derivation
   leaves `running`, oldest first: a function element without a concluded
   record is executed again; a `read` element without one is sent again; an
   operation element of another class with neither a concluded record nor an
   EffectAttempt is reached as for the first time, an unused approval covering
   it only while the rebuilt request has its `request_digest` (A14 rule 5); an
   element that waits is not reached. Each run is then derived — a
   `refused_by_owner` record ends it `refused` before any element is reached —
   and its waiting points and status written as derived.
8. Only then does `module:surface` accept the first request.

### Outcomes

- A running kernel with a working sandbox, no `in_flight` attempt and no run
  left `running`; every run rests or has ended truthfully. Produced by the
  modules named in each step.
- Spools of ended runs that keep none are removed, except one that cannot be
  removed, which stays until a later start removes it; spools of `failed`
  unreleased runs stay.

### Errors

- Each start check failing stops the start and names why: a command line
  without exactly one argument (`module:surface`); a relative configuration
  path, configuration file
  mode, owner or token rules (`module:installation`); a credential header
  colliding with a required header or a kernel-set header (`module:bindings`); lock held, directory
  not private, a symbolic link (`module:store`); sandbox missing or probe
  failing (`module:sandbox`). The surface never opens; there is no partial
  start.
- "No partial start" means only that the surface never opens: on any failing
  step — a start check, a recovery step or a stopped start —
  `capability:surface.serve_kernel` ends the process with a non-zero status,
  and the lock taken in step 4 ends with the process, so a restart is never
  blocked by it (A18 rule 1). Nothing written before the failure is undone:
  every recovery change is its own store call and transaction (A18 rule 3), so
  removed files and spools, attempts made `unknown` and runs advanced stay as
  committed, and the next start runs the whole sequence again from them.
- During run recovery, an element fails or waits exactly as in a request;
  nothing is decided by time.
- Cleanup duty: if a re-executed function's cleanup cannot be confirmed,
  `module:runs` writes its NodeExecution `crashed` with `cleanup_failed`,
  advances nothing further, and `module:surface` stops the start (State 3,
  "Unconfirmed cleanup"). When that NodeExecution is stored, the next start
  finds the element concluded and does not execute it again: its dependants
  conclude `upstream_failed`, so a cleanup failure stops the kernel at most once
  per element. When the store refused it, the next start executes the element
  again (K-09, A03 rule 7), and the kernel stops on each start for as long as
  the store refuses its records.

## `flow:compose_activate_read_process`

### Trigger

An agent with the author right composes a process version; the owner
activates it; the owner or an agent finds processes and their versions, reads
which version is active, and asks where a subject stands in it.

### Boundary

`module:surface` checks the request's token against
`capability:installation.current_token_list` (A16 rules 1–2) and its actor
(A16 rule 3): composing is an agent's with the author right, activating the
owner's, finding and reading a process and reading the state the owner's or any
agent's. `module:processes` owns composition, activation, which version is
active, and the state read (A24). `module:flows` answers
whether a flow exists, a flow version's ports, the active version and its
highest effect class; `module:runs` answers every run of a flow;
`module:store` the classes of a digest. `module:canonical_values` computes the
version's identity and the highest class; `module:clock` the activation's
time.

`module:installation` gives the token list.

Crossing models: ProcessVersion M30 with its ProcessSteps M31 enters
`module:processes` and is written; ProcessActivation M32 is written by it;
Run M19 facts — executed version, status, store positions, port digests,
WaitingPoints M20 — cross up from `module:runs` by read; ProcessState M33
leaves as the answer and is not stored.

### Steps

1. **Compose.** `capability:processes.compose_process_version` checks in A24
   rule 1 order — purpose, no step, an empty or repeated `step_id`, a step
   without a flow, an `after` naming no step of the version, a flow
   `capability:flows.read_flow` does not find, a cycle — and records nothing
   on the first failure. Otherwise it computes `process_version_id` with
   `capability:canonical_values.content_identity`; an equal version is
   returned unchanged (A01), a new one written.
2. **Find.** `module:surface` lists processes and process versions, a version
   never activated included, through `capability:store.page_records`, and
   `capability:processes.read_process` answers one process with its active
   version and activation, or that none is active (A24 rule 9). Nothing is
   written. Next decision: the owner's — activate a version, or none.
3. **Activate.** `capability:processes.activate_process_version` returns the
   active activation unchanged when the version is active, and otherwise
   writes a ProcessActivation that replaces the previous one, stamped by
   `capability:clock.kernel_now` (A24 rule 2).
4. **Read the state.** `capability:processes.read_process_state` refuses an
   unknown process, one without an active version, and a digest for which
   `capability:store.classes_of_digest` returns nothing (A24 rule 3). It
   takes the subject's class as the highest of those classes
   (`capability:canonical_values.highest_disclosure_class`). It reads every run
   of the flows of the version's steps in one call to
   `capability:runs.runs_of_flows`, in the store order of their Run records,
   and each executed version's flow and ports through
   `capability:flows.read_flow_version`; it qualifies and counts runs (A24
   rules 4–5), comparing `started_position` and `ended_position`, and gives each step its one state
   in A24 rule 6's order, a `ready` step with each of its flows whose active
   version (`capability:flows.active_flow_version`) has both the step's ports,
   that version and its highest effect class
   (`capability:flows.flow_effect_class`). It writes nothing. Next decision:
   the caller's — run a `ready` step's flow (`flow:run_read_only_flow`,
   `flow:run_effect_with_approval`), or wait.

### Outcomes

- A process version, kept and returned with its identity. Produced by
  `module:processes`.
- The process's active version and its ProcessActivation naming the owner.
  Produced by `module:processes`.
- The processes and versions there are, and one process with its active
  version or none. Produced by `module:surface` and `module:processes`, not
  stored.
- The subject's state: per step `done` with its runs, `not_reached`,
  `waiting` with why, or `ready` with its flows. Produced by
  `module:processes`, not stored.

### Errors

- Actor and schema refusals: `module:surface` (A16 rules 1, 3, 4); an agent's
  activation is refused there and nothing is kept (A24 rule 2).
- Composition refusals, the state read's refusals and an unknown process
  read: `module:processes`, recording nothing.
- No cleanup duty: composition and activation are single store calls; a
  state read writes nothing.

## `flow:label_and_list_targets`

### Trigger

The owner or an agent with the author right sets the labels of a flow or a
slot; the owner or any agent lists flows or slots by a label.

### Boundary

`module:surface` checks the request's token against
`capability:installation.current_token_list` and the actor (A16 rules 1–3)
and the page size and continuation token (A16 rule 6). `module:catalogue` owns labels and
the listing (A25). `module:flows` and `module:functions` own the listed
targets, page them and answer their facts; `module:clock` stamps a LabelSet;
`module:canonical_values` writes the page's continuation token
(`capability:canonical_values.canonical_value_bytes`, called by the owners' page).

`module:installation` gives the token list.

Crossing models: the target and the whole set enter `module:catalogue`, and
LabelSet M34 is written by it; flows M12 and slots M02 with their facts cross
up by read; the listing page leaves as the answer.

### Steps

1. **Set labels.** `capability:catalogue.set_labels` refuses, in A25 rule 1
   order, a target `capability:flows.read_flow` or
   `capability:functions.read_slot` does not find, an empty label and a
   repeated one. A set equal to the current one records nothing; otherwise
   it writes a LabelSet stamped by `capability:clock.kernel_now`.
2. **List.** `capability:catalogue.list_flows` or
   `capability:catalogue.list_slots` takes, with a label, the set of targets
   of that kind whose current LabelSet holds it, and asks
   `capability:flows.page_flows` or `capability:functions.page_slots` for the
   page, restricted to that set — an empty set gives an empty page. Each item
   is completed with its labels and its facts: for a flow its active version
   (`capability:flows.active_flow_version`) or that none is active, its ports
   from that version or its last (`capability:flows.read_flow_version`) and
   its highest effect class (`capability:flows.flow_effect_class`); for a slot
   its current contract version and activation
   (`capability:functions.read_slot`).

### Outcomes

- The target's current labels. Produced by `module:catalogue`.
- A page of targets with labels and facts and its continuation token.
  Produced by `module:catalogue` over the owners' pages.

### Errors

- Actor, schema and page-size refusals and a malformed continuation token:
  `module:surface` (A16 rules 1, 3, 4, 6); a well-formed token naming no
  record of the listed type: `capability:store.page_records`, through the
  owner's page (State 3, A16 rule 6).
- Label refusals: `module:catalogue`, recording nothing.
- No cleanup duty: setting labels is one store call; listing writes nothing.

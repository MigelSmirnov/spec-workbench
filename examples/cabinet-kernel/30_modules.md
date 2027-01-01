# State 3 — Cabinet Kernel module responsibilities

Draft of 2026-10-01. Derived from the accepted State 2 decisions A01–A23;
A24–A26 (K-18 to K-21) were added on 2026-12-09 with the modules `catalogue`
and `processes`. A module
owns one hidden mechanism and has one reason to change; its public surface is
smaller than what it hides. Each accepted decision has one primary owner, the
module that holds the decision's central mechanism, and consumers. Ownership is
by rule, not by decision: a consumer owns exactly the rules and parts of the
decision its own section below names, and the primary owner owns every rule of
the decision that no other section names, except a rule this text places
outside the running kernel (A20 rule 3, A21), which no module owns. The table
is the one mapping;
`30_trace.json` records the same:

| decision | primary owner | consumers |
|---|---|---|
| A01 | `canonical_values` | `store`, `functions`, `flows`, `runs`, `run_values`, `store_persistence`, `data_provider` |
| A02 | `functions` | `canonical_values`, `data_provider` |
| A03 | `sandbox` | `sandbox_runner`, `functions`, `runs`, `surface`, `data_provider` |
| A04 | `functions` | `store`, `sandbox`, `canonical_values` |
| A05 | `flows` | `canonical_values`, `bindings` |
| A06 | `flows` | `surface` |
| A07 | `surface` | `canonical_values`, `flows`, `runs`, `run_values`, `functions`, `effects`, `data_provider` |
| A08 | `bindings` | `installation`, `service_invoker`, `effects`, `data_provider`, `canonical_values` |
| A09 | `service_invoker` | `bindings`, `effects`, `installation`, `data_provider`, `surface` |
| A10 | `effects` | `service_invoker`, `runs`, `surface` |
| A11 | `effects` | `runs`, `run_graph`, `store`, `data_provider`, `run_conclusions` |
| A12 | `runs` | `functions`, `flows`, `canonical_values` |
| A13 | `run_graph` | `runs`, `run_values`, `sandbox`, `effects`, `canonical_values`, `data_provider`, `run_conclusions`, `run_delivery`, `run_readiness`, `run_summary` |
| A14 | `runs` | `run_graph`, `effects`, `store`, `surface`, `data_provider`, `run_summary` |
| A15 | `runs` | `run_graph`, `run_values`, `store`, `functions`, `effects`, `surface`, `store_spool`, `run_conclusions`, `run_delivery`, `run_readiness` |
| A16 | `surface` | `installation`, `store`, `data_provider` |
| A17 | `installation` | `service_invoker`, `sandbox` |
| A18 | `store` | `runs`, `surface`, `store_persistence`, `store_spool` |
| A19 | `clock` | `sandbox`, `service_invoker`, `functions`, `effects`, `runs`, `bindings`, `flows` |
| A20 | `data_provider` | `canonical_values`, `functions`, `sandbox`, `sandbox_runner`, `service_invoker`, `store`, `runs`, `run_values`, `surface`, `installation`, `bindings`, `store_spool`, `flows` |
| A22 | `surface` | — |
| A23 | `sandbox` | `store`, `surface`, `data_provider` |
| A24 | `processes` | `store`, `canonical_values`, `clock`, `flows`, `runs`, `surface` |
| A25 | `catalogue` | `store`, `canonical_values`, `clock`, `functions`, `flows`, `surface` |
| A26 | `flows` | `run_graph`, `runs`, `effects`, `store`, `data_provider`, `run_conclusions`, `run_delivery`, `run_readiness` |

The kernel is one process with one writer (K-17), so modules are not services:
they are the parts of one program, and only the store module — `store` and its
two companions below — touches the database and the data directory, except the
data directory's exchange area, whose content is `sandbox`'s alone (A23): `store`
fixes the area's place in the data directory, makes the area when it opens the
directory and checks the area itself as it checks every entry there (A18 rule 2),
and names its path when it opens the store; the store module never opens, checks
or removes anything inside it. `store` holds the connection and the transaction and decides
which record goes into which row; the row statements themselves are executed by
`store_persistence`, its companion, which only `store` calls, over that
connection (below). The run spool's files are written, read and removed by
`store_spool`, its second companion, which only `store` calls; "the store
module" of A18 is `store` with both companions. The dependency direction is fixed,
from the bottom up:

```text
models
data_provider
canonical_values, clock, store_persistence, store_spool, sandbox_runner
store, installation
sandbox, service_invoker, run_values
functions, bindings
flows
effects, catalogue
run_conclusions, run_delivery, run_readiness, run_summary
run_graph
runs
processes
surface
```

The list runs from the bottom of the stack up: a module may know only modules
on earlier lines of the list, never one on a later line, and modules on one
line do not know each other.

A module's `Knows` section bounds which modules it may know, by the order
above; it declares no dependency edge and no symbol. The edges and the
symbols on each are `imports.module_internal`, the one authoritative source of
a consumer's internal imports by SPEC_STANDARD §7, which also says which types
are imported structurally besides; `65_imports.json` is only the workbench file
it is projected from, not a second source.

The four planning companions are internal to `run_graph`. Their capabilities
are callable only by that facade, including for inspection and recovery.
References below to planning by `run_graph` include its companions.

A21, the State 0–2 security review, has no runtime owner: it is an evidence
record checked by `design_lint --state 2`, recorded as such in `30_trace.json`.

## Facts several modules touch, and their one owner

- **Class orders.** The disclosure classes (A07 rule 1) and the effect
  classes (M10) are enumerations of `models`, the one home of their members.
  The effect classes are ordered by their declared order (State 1). The
  disclosure classes are ordered by the rank of each in `data_provider`'s
  `DISCLOSURE_CLASS_RANKS`, the one home of that order, since standard v2 has
  no ordered enumeration (SPEC_STANDARD 15.3.1); no other constant repeats
  either order (SPEC_STANDARD 15.4). A member is compared only by its position
  in its order, never as text. Every comparison of disclosure classes goes
  through `canonical_values.highest_disclosure_class`; the highest effect class
  is computed only by `flows` (A05 rule 5). `effects` asks which classes stop
  for approval, take a grant or are `draft-write` (A10), by member;
  `service_invoker` asks only whether a class is `read`, to choose the column of
  the A09 rule 5 table; `bindings` checks that a manifest's `effect_class` is
  a member of the enumeration (A08 rule 5). `catalogue` and `processes` pass on
  the class `flows` gives them, as it is, and never compare it. No other module
  looks at effect classes. The class of an execution for masking (A07
  rule 5) is computed by `surface` from the records it returns.
- **Writing records.** Every record is written through `store`, which owns
  its persistence and the invariants of A18. Most record types have one writing
  module, named in its section. Three have several, on purpose: StoredValue M21
  and value bytes are written by whichever module produces or receives the
  value — `flows` for constants, `functions` for trial values, `runs` for flow
  inputs and function outputs, `run_values` for the values a run derives for
  delivery (below, "Delivering a value"), `effects` for service outputs — always
  through `store.put_value_bytes`, which stores equal bytes once (A18 rule 4);
  SpooledFile M22 and its bytes are written by the module that receives the
  file — `runs` for a function's file output, `effects` for a service's —
  the bytes through `store.spool_file` and the record in that module's change
  that concludes the element;
  NodeExecution M23 is written by `effects` for the record that concludes an
  operation element by a send, a pre-send failure or the owner's refusal,
  because it must share `effects`' outcome transaction (A11 rule 1), and by
  `runs` for every other record — an operation element concluded
  `contract_violation` on a misfit input before `effects` is called included
  (A13 rule 3), and the skips and upstream failures `run_graph` derives as
  drafts.
- **Reading records.** A module reads what a module it may know owns through
  that module's capability, and never decides from another module's raw
  records. The one exception is `surface` returning records as they are for
  inspection and traces, which it reads through `store` (below), so no module
  grows a read capability for display alone. Otherwise: `flows` reads contract
  versions through `functions.read_contract_version` and bindings through
  `bindings.read_binding`; `effects` reads bindings the same way and a flow
  version's nodes through `flows.read_flow_version`; `runs` reads the pinned
  graph through `flows.read_flow_version` and the pinned code and bounds through
  `functions.read_implementation`, reads every node's ports — a function
  node's from its pinned contract version, an operation node's through
  `bindings.read_binding` — and passes the graph, those ports and the run's
  trace to `run_graph`, which reads no port declaration itself and whose
  `run_conclusions` reads an operation element's conclusion (A11 rule 3)
  through `effects.operation_element_conclusion`. No module reads
  the records of a module above it.
- **Facts passed down.** When a lower module needs a fact a module above owns,
  the caller passes it in the call; the lower module never looks it up. `runs`
  passes to `effects` the run's id, its pinned flow version and that the run has
  not ended, with every call about one of its elements — which is how a grant
  is checked against the pinned version (A10 rule 1) — and passes to
  `functions.add_captured_trial_case` the executed implementation and the
  inputs of the record it captures, spooled files as their SpooledFiles, with
  the contract version the caller named;
  `functions` copies those files' bytes after its checks and writes the
  file-carriage StoredValues for them (M21) and the TrialCase that names them.
- **Processes and labels.** ProcessVersion M30 and ProcessActivation M32 are
  written by `processes`, LabelSet M34 by `catalogue`, each through `store`.
  A process state (A24) is derived by `processes` and written nowhere. Runs are
  `runs`' records, so `runs.runs_of_flows` gives every run of the given flows,
  all of them, unpaged, in one store order of their Run records — each with its `run_id`, its executed flow version, its status, its
  `started_position` and `ended_position`, the digest of its input value on
  every flow input port and of its output value on every produced flow output
  port, and its WaitingPoints —; `processes` asks it once with every flow of
  the version's steps; a run's flow is its executed version's. Flow versions, their ports and active versions with
  their highest effect class come from `flows`. StoredValues are `store`'s
  records, so `store.classes_of_digest` gives the classes of every StoredValue
  of one digest, empty when none is held — the subject's class is their
  highest through `canonical_values.highest_disclosure_class`, and an empty
  answer is A24 rule 3's refusal.
  Listing (A25) is paged by the owners of the listed records: `flows.page_flows`
  and `functions.page_slots` page their targets as A16 rule 6 says, through
  `store.page_records`, optionally restricted to a set of ids — an empty set
  gives an empty page, never every target, so a label no target holds lists
  nothing; no set means no restriction —; `catalogue`
  reads its own LabelSets for the set of targets whose current labels hold
  the label, passes that set, and completes each item with its labels and the
  facts `flows` and `functions.read_slot` give; the highest effect class of a
  listed flow, with or without an active version (M12), is computed by `flows`
  alone (above, "Class orders"). `surface` checks the page size and the
  continuation token's form; the token is the position the owner's page
  returns.
- **Store positions.** `store` gives every change its position (K-17) and
  writes a run's `started_position` and `ended_position` (M19) in the change
  that starts and the one that ends it; no caller passes a position.
- **Node paths.** A node path and its element indexes (State 1) are formed by
  `run_graph` for a run — which expands a flow node's graph and orders by node
  path (A26 rules 7–8) — and by `flows` for a version: the proof's failure path
  and a grant's target (A26 rules 2, 10). Every module that writes or reads a
  record naming a node takes the address it is given and compares it whole.
- **Inspection, traces and the repair view.** `surface`, which may know every
  module, assembles every read the State 0 inspect and read-a-trace actions
  list, and the repair view of one slot (A15 rule 6, K-12), from the owning
  modules' read capabilities and `store.page_records`. `store.page_records`
  pages one record type in reverse store order under a filter the caller
  gives — a field equal to a value or in a set of values; the exact filter
  forms are State 5's. Which records belong to a list is the caller's filter,
  not `store`'s knowledge. A NodeExecution names the implementation it executed
  (A15 rule 2), not a contract version; so for the repair view `surface` takes
  the slot's contract versions and their implementations from
  `functions.read_slot` and pages the NodeExecutions whose executed
  implementation is in that set, at most `page_size_max`. Runs are listed from
  their records, and each run's answer comes from `runs.read_run`. The
  class used for masking is computed by `surface` itself under A07 rule 5: that
  rule is about what a reader may see, which is `surface`'s. It reads raw records
  only to return them; a value a rule computes — a run's answer, an element's
  conclusion, a slot's current activation — comes from the owning module's
  capability, never from `surface` re-deriving it. It gives the "unknown
  reference" refusal and masks under A07, computing an execution's class from
  the records it returns only (A07 rule 5), and the class of an operation
  execution's `failure_detail` from that class and the output classes
  `bindings.read_binding` declares (A09 rule 7). A run is read through `runs.read_run` (below).
- **Run answers.** The run's status, its WaitingPoints and its produced
  outputs are derived from the trace by `run_graph.plan_run` and written by
  `runs` in its store calls (M19, M20); the reason per flow output not
  produced, `skipped_by_guard` or `not_produced` (A13 rule 7), is derived by
  `run_graph` from the trace when asked and is not stored. `runs.read_run` and every `runs` capability that moves a run
  return that answer. A run that rests
  carries only the outputs produced so far; the reasons appear once it has
  ended (A13 rule 7).
- **Capture.** Capturing a failed execution enters through
  `runs.capture_failed_execution`, which checks first, in this order, the
  record — a function element that ran in the sandbox and did not succeed
  (M06) — and then the run and its spool (A15 rule 5); it then calls
  `functions.add_captured_trial_case` with the record's inputs as references,
  spooled files as their SpooledFiles, and its executed implementation.
  `functions` reads that implementation's own record, checks that its
  contract version is the one named, then checks the complete input tuple and
  refuses any FileFactsRef, even an empty one, before looking up any input
  value or spooled file or reading input bytes. That refusal names FileFactsRef
  and the smallest offending port by Unicode code-point order. Only readable
  references continue to the case's existing fit and size checks on values and
  file facts; only then does it copy each spooled file's
  bytes into the content-addressed area through `store` and adds the case to
  the corpus (A04 rule 1, M06). A refused capture copies nothing.
- **NodeExecution records.** The record's shape is M23 in `models`. The record
  that concludes an operation element — a send, a pre-send failure, a refusal by
  the owner — is built and written by `effects` inside its outcome call (A11
  rule 1), its status being the outcome name of A09 rule 5 or rule 6, or
  `refused_by_owner` for a refusal (A10 rule 3). Every
  other record — function elements, skips, upstream failures, a map over an
  empty list, a receiving element of either kind refused a misfit input (A13
  rule 3) — is built and written by `runs`.
- **Order of records written together.** A15 rule 1 orders the records of nodes
  that become non-executable together: skips and upstream failures, derived by
  `run_delivery` as drafts, ordered by `run_graph` and all written by `runs` in one call. An operation's concluding record is an executed record,
  not one of them; it is written first, in `effects`' own call, and the records
  it makes non-executable follow in `runs`' next call, in (node path, element
  indexes) order (A15 rule 1). `runs` then writes the run's status and waiting points and
  returns the run as it now rests or ended; `surface` answers only after that.
- **Attempt numbers.** `store` alone assigns `attempt_number`, inside the
  transaction that writes the record, as the ordinal of the element's
  NodeExecutions (A11 rule 1); no caller passes a number, `effects` included.
  The in-flight EffectAttempt is given the next ordinal when `store` writes it.
  A file spooled before its record is written — a function output, a `read`
  send's file — is named by the element's next ordinal, which the spooling
  module reads as the count of the element's NodeExecutions plus one; `store`
  writes the record under that ordinal only while it is still the next one,
  refusing the change otherwise, and passes no number of its own choosing.
  A requested EffectApproval is given the next ordinal too, without taking
  it: it names the attempt it was requested for (A11 rule 1).
  The outcome call names the EffectAttempt, and `store` gives the concluding
  NodeExecution that attempt's number after checking that it is still the
  element's next ordinal, refusing the call otherwise. Requests are handled one at a time (A18 rule 3), so nothing writes
  a record for that element in between; start-up recovery uses the
  EffectAttempt's number too (A11 rule 4).
- **Spool ceilings.** Both ceilings of A15 rule 3 are checked only when
  `store.spool_file` publishes through `store_spool`, which checks them — the file against `spool_file_bytes_max`, the run's spooled files
  plus this one against `spool_run_bytes_max` — and on a refusal keeps nothing
  of that file or of any file the same attempt spooled before it; files of
  earlier attempts stay. The module that spooled concludes the element:
  `runs` for a function output (`resource_exhausted`), `effects` for a service
  output (`contract_violation`, the attempt `applied`). `service_invoker`
  judges only the response ceiling and never sees the run's spool.
- **Idempotency key.** `effects` computes the EffectAttempt's
  `idempotency_key` from the key fields of the ManifestOperation that
  `bindings.check_binding_current` returns and the element's inputs, with
  `canonical_values` (A08 rule 4).
- **Classes of stored values and spooled files.** The module that writes a
  StoredValue M21 or a SpooledFile M22 sets its class, by one rule (A07 rule 3)
  computed with `canonical_values.highest_disclosure_class`: `flows` for
  constants (the class the composing agent declared, A07 rule 2), `runs` for
  flow inputs (the port's class) and for function outputs, values and files
  alike (the highest class received), `run_values` for the values it derives
  for delivery (a list element its list's class, a list the highest class of
  its elements, an empty list the highest class of the node's inputs, A13
  rule 6), `effects` for service outputs, values and
  files alike (the binding's declared class), `functions` for trial cases and
  trial outputs (a case input, authored or captured, the class its contract
  input port declares; an expected output and a trial output, the highest class
  of the case's inputs; M21).
- **Owner decisions on effects.** Whether the run has ended is checked first
  by `runs`, which owns the run's status; whether the approval is `requested` or
  the attempt `unknown` is then checked by `effects`, which owns those records
  (A10 rule 3, A11 rule 3). `effects` never reads a run's status. Approve, refuse and resolve enter through
  `runs.continue_after_approval` and `runs.continue_after_resolution`, because
  each moves the run (A13 rule 1); the decision records themselves are written
  by `effects.decide_effect_approval` and `effects.resolve_unknown_outcome`,
  which `runs` calls first; after an approval `runs` reaches the element again
  through `effects.reach_operation_element`, which sends at once in the same
  request (A10 rule 3). Grant and revoke move no run and go to `effects`
  directly: a grant is given only for a node of the active version (A10 rule
  5, through `flows.active_flow_version`), and a send uses a grant for the
  run's pinned version (A10 rule 1).
- **Run state after an element.** The element's records are the truth; the
  run's status and WaitingPoints M20 are derived from them and written by `runs`
  in its next store call. A crash between the two leaves a run `running`, which
  start-up recovery advances (A14 rule 5); nothing has to share the outcome
  transaction. A `refused_by_owner` record ends its run `refused` whenever
  `runs` next derives the run, so a crash before `runs` writes the status sends
  nothing more: recovery derives `refused` before reaching any element.
- **Instance facts.** The instance's `api_base_url`, `required_headers` and
  class come from the manifest, read by `bindings`; the instance name and the
  credential header come from `installation`. The start check that no
  credential header has the name of a required header or of a header the
  kernel sets itself, `host` included (A09 rule 1), is
  `bindings.check_installed_instances`, a required start step that `surface`
  calls right after `installation.load_installation` and before the store is
  opened; it reads only the installation and the manifest, never the store. At send `service_invoker` judges only the
  instance facts the ManifestOperation carries, and reads nothing from
  `installation` but the credential.
- **Stopping after an internal error.** `surface` owns it: every failure it
  answers `internal_error` — a store failure, an unconfirmed cleanup, any
  unexpected exception — is answered first, and then `surface.serve_kernel`
  ends the process with a non-zero status, so the next start derives every
  run (A14 rules 5 and 7). No other module ends the process.
- **Pre-send order.** `effects` runs A09 rule 6 in its order: first
  `bindings.check_binding_current`, which returns the current ManifestOperation
  M10 — method, path, key fields, effect class, and the `base_url`,
  `required_headers` and `instance_class` of the instance whose name
  `installation.selected_instance_name` gives (A08 rule 2), absent when none is
  selected — or `binding_stale`. `bindings` judges only the record itself (A08 rule 6) and
  passes the instance facts on as read, even when missing. Then
  `service_invoker.prepare_request` with that operation owns every instance
  failure in A09 rule 6's order — no selected instance, no `api_base_url`, a
  plain `http` target not allowed, a repeated required header, an invalid
  required header (A09 rules 1, 4 and 6, A08 rule 5) — resolves the
  credential through `installation` and places the inputs, in that order,
  naming the first failure.
- **`read` against other classes.** `service_invoker` applies the A09 rule 5
  table, choosing its column by the effect class in the ManifestOperation it is
  given; `effects` writes an EffectAttempt, asks authority and computes a key
  only for classes other than `read` (A08 rule 4, A10).
- **Pinned versions.** The pinned Python dependencies and sandbox runtime of A20
  rule 3 are a release artifact built and checked outside the running kernel;
  at run time only `sandbox.probe_sandbox` checks that a sandbox works. No
  module owns them: the release that builds the kernel selects, records and
  verifies them, and `data_provider` holds no pin.
- **Start.** `surface.serve_kernel` runs the start in this order:
  `installation.load_installation`; `bindings.check_installed_instances`;
  `store.open_store`, which takes the lock,
  checks links and removes temporary files, and names the exchange area's path;
  `sandbox.probe_sandbox`, handed that path, which first removes everything
  left in the exchange area (A23);
  `effects.recover_in_flight_attempts`; `runs.recover_running_runs`, which first
  names to `store.remove_run_spool` every ended run that no longer keeps its
  spool (A14 rule 4), then derives again every run not ended — `running`,
  `awaiting_approval` or `pending` — from its records (below, "Recovering a
  waiting point"), rewriting a stored status or waiting point that lags
  them, and advances every run that derivation leaves `running`; and only then
  the first request (A03 rule 8, A14 rule 5, A18 rule 4).
- **Unconfirmed cleanup.** A03 rule 7 records the execution `crashed` with
  `cleanup_failed` and then stops the kernel; the record comes first, so that
  start-up recovery finds the element concluded and does not execute it again.
  If that record cannot be stored, the element has no concluded record and
  recovery executes it again, which A14 rule 5 makes safe for a function
  element: it has no effect.
  `sandbox` reports that outcome with `SandboxResult.stop_required` true and stops nothing. The module that called
  `sandbox.execute_function` writes the execution's record in its usual store
  call — `runs` the NodeExecution, `functions` the TrialExecution — then does
  nothing more in that request: no further element, no further case, no
  verdict, no activation, no run status. It returns the stop to its caller, and
  `surface` ends the process: during a request after answering it as an
  internal error (A16 rule 7), during the start by stopping the start. The
  run is left `running`; the next start's recovery advances it from there with
  that element concluded failed (or, if the store refused its record, executes
  it again, K-09), so its dependants conclude `upstream_failed`
  and independent branches go on (A13 rule 5, A14 rule 5); an interrupted admission has no verdict, so the next
  submission of that implementation runs it again (A04 rule 2).
- **Nothing copied for a refused capture.** Only `functions`, after every
  check of the capture has passed (above, "Capture"), copies a spooled file
  into the content-addressed area, so a refused capture copies nothing and
  owner decision 9 holds: the only files kept beyond a run are trial-case
  fixtures. Only a store failure between the
  copy and the case's write can leave bytes no record names; they are never
  served and enter no case (A18 rule 4).
- **Delivering a value** (decision 32). `run_graph` names, for each element
  of the next ready node, where each input comes from: a record already
  written, the element of a list at a `map_index`, or a list a mapped node's
  elements produced, which `run_conclusions` asks
  `run_values.assemble_mapped_lists` to build and
  measure without writing — every delivered list of the node against
  `stored_value_bytes_max`, so a list over it fails the node with no record
  (A13 rule 6, A15 rule 4). `runs` hands each source with its receiving port
  to `run_values.deliver_input`, which writes what the source still needs
  written through `store.record_change` and only then checks it with
  `canonical_values.fit_port_value`, returning the written reference or the
  misfit. No module below `runs` reads a value that is not written, and no
  value reaches `sandbox` or `effects` unchecked. The empty list of a mapped
  node over an empty list is built by `run_values.empty_list_outputs` and
  written by `runs` with the node's one NodeExecution (A13 rule 6).
- **Recovering a waiting point** (decision 32). Recovery has no rule of its
  own about a waiting point. At start `runs` derives every run not ended with
  `run_graph`, whose `run_conclusions` asks
  `effects.operation_element_conclusion` for each
  operation element: a wait that still holds stands, with its present reason;
  an element whose approval the owner approved — a refused one ends the run
  `refused` through its `refused_by_owner` record — or whose attempt the owner resolved
  `not_applied`, is not reached and so is ready. A run derived `running` is
  advanced with `runs`' own advance, which reaches every ready element while
  other elements still wait (A13 rule 8) — after `not_applied` the reach
  requests a fresh approval (A11 rule 3) — and writes the status it ends at; a
  run derived still waiting is not advanced, only its lagging status and
  waiting points are rewritten (A11 rule 4, A14 rule 5).
- **The runner** (decision 32). `sandbox_runner` owns the program that runs
  inside the environment, its text, its command line and the reading of the
  report it sends to the parent; `sandbox` owns the environment's launch, the
  exchange directory and every judgement from outside. Every descriptor the
  runner writes to reaches it by inheritance (`pass_fds`) at the number the
  parent's own descriptor has, and the runner learns that number from its
  command line; nothing renumbers a descriptor.
- **Continuation tokens.** `surface` checks the token's form; whether it names
  a record of that type is answered by `store.page_records`, which refuses
  one that does not (A16 rule 6).

## `models`

### Owns

The State 1 records M01–M28 as plain typed data, with their closed status and
class enumerations. No behaviour.

### Knows

Nothing.

### Must not own

Validation, identity computation, persistence or any rule about when a record
may change.

### Depth assessment

- kind: deep
- hidden mechanism: type validity of the kernel's shared vocabulary; a rule
  placed here would have no single owner

## `data_provider`

### Owns

A20: the release constants generated code reads — one `RELEASE_CEILING_<NAME>`
per ceiling with the values of release v1; the closed lists of trapped
standard-library entry points of A03 rule 4 and the sandbox environment of A03
rule 1; the minimum token length of A16 rule 1; the instance classes that allow
plain `http` and the class an absent or unknown one counts as (A09 rule 4); the
headers the kernel sets itself and the one of them an instance may set instead
(A08 rule 5); the form of a `service_id` and the file name suffix of a service
record (A08 rule 1); the name of the exchange area inside the data directory
(A23); the keywords of the supported schema subset with the form each value must
have, and the type names a `type` may give (A02 rule 1), each with the kind of
JSON value it names and whether a path placeholder and a query parameter may be
of it (A09 rule 2); the magnitude up to which a
JSON number without a fraction or exponent is held as an integer rather than a
floating-point number, a bound on representation only: whether a spelling is
accepted at all is A01's round-trip rule, not this bound (A01); the ordered bounds and digit-count condition of
`NUMBER_NOTATION_RULES` for fixed number notation (A01 rule 1), keyed by
notation with no row for the exponent fallback, which applies when
no row holds; the JSON-RPC
version and the code of each JSON-RPC error kind the entrance answers (A16); the
bubblewrap namespace options, the exchange directory's mount point inside the
sandbox, the runner's file name, the bound on what the parent reads from the
runner's channel, the headroom of the runner's process limit and its exit status
when it cannot set a limit, the pause between two measures of an execution's memory
and how many measures confirm one or end the measuring, and the bubblewrap options
of its two reports on the environment's start and end (A03); which run statuses have ended (A14); the
attempt status each owner resolution gives (A11); and the rank of each disclosure
class, which orders them (A07 rule 1). Emitted as module constants (SPEC_STANDARD 15.3.1);
nothing overrides them. Closed sets that are a model's — classes, statuses,
HTTP methods — are `models` enumerations, and the field names of a manifest
record are the fields of its model, not constants. What code reads about the
members of such an enumeration — the conclusion each NodeExecution status gives
(A13 rules 5 and 7), what each node conclusion means for the run and for its
dependants (A13 rules 5 and 7), the status a run rests in for each wait reason
(A13 rule 8), whether an HTTP method carries a body (A09 rule 2) — is a
correspondence over that taxonomy (SPEC_STANDARD 15.2): a table here keyed by
the enumeration, total over its members, whose cells name members. So are the
record types the kernel's record listing operation lists and the filter fields
each may be listed by (A16 rule 6, the State 5 table of that operation): a table keyed by the record
type and total over its members, and a relation between record types and filter
fields. The rules that read these tables stay their owners': A13's are
`run_graph`'s, A09's `service_invoker`'s, the refusal of an unlisted type or
field `surface`'s; this module holds only the values.

### Knows

`models`: the row models of its tables and the enumerations their cells name.

### Must not own

A default for a value nobody chose that no rule fixes (the class an absent or
unknown instance class counts as is fixed by A09 rule 4, so it is owned above as
a constant), a value read from the environment or the configuration, or any check that uses a ceiling — each check belongs to the
module whose rule it is.

### Hides

The literal values: consumers import the symbols, and the values never enter a
generator's prompt (SPEC_STANDARD 15.9).

### Candidate public capabilities

```text
RELEASE_CEILING_<NAME> (one per A20 ceiling)
SANDBOX_TRAPPED_FUNCTIONS
SANDBOX_TRAPPED_WITHOUT_ARGUMENT
SANDBOX_TRAPPED_CLASS
SANDBOX_UNSEEDED_CONSTRUCTOR
SANDBOX_ENVIRONMENT
SANDBOX_CODE_FILE_NAME
ACCESS_TOKEN_LENGTH_MIN
PLAIN_HTTP_INSTANCE_CLASSES
DEFAULT_INSTANCE_CLASS
KERNEL_SET_HEADER_NAMES
INSTANCE_SETTABLE_HEADER_NAMES
SERVICE_ID_PATTERN
MANIFEST_RECORD_FILE_SUFFIX
EXECUTION_STATUS_CONCLUSIONS
NODE_CONCLUSION_EFFECTS
GROUP_CONCLUSION_RULES
NODE_CONCLUSION_SETTLES
EDGE_DELIVERY_RULES
WAIT_REASON_RESTING_STATUSES
WAIT_REASON_RANKS
MISSING_OUTPUT_REASONS
PORT_CLOSING_CONCLUSIONS
HTTP_METHOD_BODIES
LISTABLE_RECORD_TYPES
MCP_CATALOGUE_OPERATIONS
MCP_TOOL_INPUT_SCHEMAS
PAGE_FILTERS
SCHEMA_KEYWORD_FORMS
SCHEMA_TYPE_KINDS
NUMBER_NOTATION_RULES
STORE_EXCHANGE_AREA_DIRECTORY
```

### Depth assessment

- kind: deep
- hidden mechanism: one home of every policy value, compiled into typed
  constants, so no module defines a second default (A20 rule 1)

## `canonical_values`

### Owns

A01 rules 1 and 4: canonical JSON (RFC 8785), the one reading of a model,
an enumeration member, a tuple or a plain value as a JSON value, the one
measure of a JSON text's depth (A20 rule 1), and the SHA-256 identities of
content records and values computed from it, with order-free lists sorted as
A01 rule 1 says. The one stored schema of a JSON array whose elements share a
schema (M21), written as canonical JSON so that "the same schema" compares
equal wherever it is written (A05 rule 2). The supported `value_schema` subset — the one judgement
whether a schema is within it, asked when a contract version is issued (A02
rule 1) and when a binding is proposed (A08 rule 5) — and validation of a value
against a port: presence, carriage, schema, size, a `many` value as an array
of fitting elements, in that order (A04 rule 1, A12 rule 1, A13 rule 3). The
highest class of a set (A07 rule 3), compared by the disclosure-class order
(A07 rule 1): the rank of each class, read from `data_provider`'s
`DISCLOSURE_CLASS_RANKS`; it neither defines nor repeats that order.

### Knows

`models`, `data_provider`.

### Must not own

Where a value is stored, who may see it, or what a failed fit concludes for a
node, a run or a request — the caller decides that.

### Hides

JCS number and string encoding, refusal of values JCS cannot represent, how a
model's fields are walked, the sorting keys of each content record, the schema subset interpreter.

### Candidate public capabilities

```text
canonical_bytes
canonical_value_bytes
json_depth
array_schema
content_identity
schema_supported
fit_port_value
highest_disclosure_class
```

### Depth assessment

- kind: deep
- hidden mechanism: one canonical form from which every identity and every
  "same schema" comparison follows

## `clock`

### Owns

A19: the one source of kernel timestamps and of monotonic readings, from which
a bounded wait derives its deadline. Nothing else in the kernel reads a clock.

### Knows

Nothing.

### Must not own

Any decision based on time; no time limit decides anything (A14 rule 1).

### Hides

The wall and monotonic clocks, and their replacement by a fixed clock in tests.

### Candidate public capabilities

```text
kernel_now
monotonic_ns
```

### Depth assessment

- kind: deep
- hidden mechanism: the only reader of the host clocks, replaceable as a whole
  in tests (A19 rule 1)

## `store`

### Owns

A18: the data directory and the one SQLite database — the one connection, opened
at start, and the one transaction of every change — the exclusive start lock,
the content-addressed area of value bytes and file fixtures, the per-run spool
— its files through `store_spool` —, publishing a value file only complete and
digest-checked, refusal of symbolic links, start-time removal of temporary
files, and removal of the spools `runs` names. Before a file is spooled, that
no SpooledFile record names its position is `store`'s check.
`attempt_number` as the ordinal of an element's NodeExecutions, computed inside
the transaction that writes one (A11 rule 1). Every
change is one call and one transaction (K-17). The one store order of records:
activation identity by position (A01 rule 3), corpus order (A04 rule 1), list
paging positions (A16 rule 6). No record of A01 rule 6 is ever edited or
deleted.

### Knows

`models`, `canonical_values`, `data_provider`, `store_persistence`, `store_spool`.

### Must not own

Deciding which ended runs' spools are removed at start — that half of A18
rule 4 follows A14 rule 4 and belongs to `runs`; `store` removes what it is told. Who
may change what, when a run's spool is emptied or released (that is
`runs`), or any outcome of a node.

### Hides

The SQLite connection and its transactions, which record goes into which row
and in what order rows are read, the layout of the content-addressed area,
atomic rename, opening without following links; the spool's layout is hidden
one level lower, in `store_spool`.

### Candidate public capabilities

```text
open_store
put_value_bytes
read_value_bytes
spool_file
remove_run_spool
record_change
read_records
page_records
classes_of_digest
```

`record_change` stands for the closed set of one-transaction calls the other
modules make; State 5 names each one. `read_value_bytes` returns the bytes a
StoredValue M21 or a SpooledFile M22 names, from the content-addressed area or
the run's spool; the caller names the record, never a place (owner,
2026-10-03, raised by State 4 round 3). A spooled file whose run no longer
holds its spool is refused.

Every read and write of a row goes through one typed record port,
`StoreRepository`: an interface whose operations are the typed row operations
of the closed record types — load by the complete key, find by store position,
list by an equality filter in store order, insert, and, for the five records
whose lifecycle fields change (OperationBinding, Run, EffectApproval,
StandingGrant, EffectAttempt), update of the row in place, and, for a listed
record type, its rows in store order, all of them or those whose column for one
filter field equals a value — and nothing else.
It accepts no table name, SQL fragment, untyped payload or path. Its one
implementation is `SqliteStoreRepository`, owned by `store_persistence` and
lowered from `persistence_backend/v3` (`implementation_obligations`,
disposition `local`). `store` builds it over its own connection inside the
transaction it opened, and keeps everything a row operation does not say:
opening, committing and rolling back the transaction, the order of store
positions, attempt numbers and minted identities, which rows a relation reads,
which table a page reads for its record type and how a page is cut from its
rows, the files and their durability, and the lock. Which column a filter field
compares is the port's, lowered with it.

### Depth assessment

- kind: deep
- hidden mechanism: one writer whose every change is whole or absent, and one
  order of records nobody else can produce

## `store_persistence`

### Owns

Only the deterministic SQLite repository class and schema function lowered from
`persistence_backend/v3` for the store's closed tables: one table per record
type of `store.read_records` and one for the store-position counter. A row is
the store's envelope of one record: its store position, its record type, the
fields a lookup filters on, and the record itself, whole.

### Knows

`models`.

### Must not own

The connection or its transaction, store positions, attempt numbers, minted
identities, which rows a relation reads, which table a page reads and how it is
cut, any file, or any rule of another module — all of these are `store`'s. It is part of the store module of
A18: only `store` calls it, inside the transaction `store` opened, so no other
module touches the database through it.

### Hides

SQLite table creation, row codecs and the typed insert, load, list and update
statements, including which column each filter field of a page compares.

### Candidate public capabilities

```text
SqliteStoreRepository
create_store_schema
```

### Depth assessment

- kind: deep
- hidden mechanism: version-bound SQLite lowering from persistence_backend/v3

## `store_spool`

### Owns

Only the deterministic module emitted by `keyed_file_spool` for the run spool
(A15 rule 3, A18 rules 2–4): the name of a spooled file inside its run's spool
directory, made from its SpooledFileKey; publishing one file complete,
fsynced and digest-checked by a temporary and a rename, replacing a file at the
same position; the two spool ceilings of A20, checked on publishing, and
discarding every file of the refused attempt; reading a file back checked
against a digest and size; removing one run's spool; removing the temporaries
an interrupted publish left; refusing a symbolic link anywhere below the spool
area.

### Knows

`models`, `data_provider`.

### Must not own

Any record, the database, the data directory's other areas, attempt numbers,
which runs' spools are removed, or whether a SpooledFile record names a
position — all `store`'s or its callers'. It is part of the store module of
A18: only `store` calls it, so no other module touches the spool.

### Hides

The spool's on-disk layout below the spool area and the run directory, the
temporary names, the ceiling accounting and the attempt discard.

### Candidate public capabilities

```text
spool_entry_name
spool_attempt_prefix
publish_spool_entry
read_spool_entry
discard_spool_attempt
remove_spool_group
remove_spool_temporaries
```

### Depth assessment

- kind: deep
- hidden mechanism: an emitted, injective file layout with exact attempt
  prefixes and bounded names

## `sandbox_runner`

### Owns

The inside of an execution (decision 32): the program that runs in the
environment — it sets the environment variables, the `setrlimit` limits of
A03 rule 5 and the traps and audit hook of A03 rule 4 before it loads the
code, counts the code's tasks against `process_count`, loads the code, calls
`run` once as A03 rule 3 says, pre-counts the outputs and sends them —; the
text of that program, the command line it is started with, and the reading of
the report it sent to the parent: trap hits, resource hits, the exception that
escaped, the returned outputs.

### Knows

`models`, `data_provider` (the trap lists, the sandbox environment, the
runtime paths, the scratch ceiling).

### Must not own

Starting, watching or killing the environment, the wall deadline, the output
count that decides, the outcome order, cutting `failure_detail`, cleanup —
all `sandbox`'s; which code runs or what an outcome means for a run or a
verdict.

### Hides

The runner's source text, how each trap is installed (on the module or as a
method, by the object the path names before its last dot, decision 31), the
audit hook and its task count, how the runner reads its inputs and frames its
messages on the channel.

### Candidate public capabilities

```text
runner_source
runner_arguments
read_runner_report
```

### Depth assessment

- kind: deep
- hidden mechanism: everything that happens inside the environment, behind one
  text, one command line and one decoded report; `sandbox` never learns how a
  trap is installed or how a message is framed
- the runner is a string: it runs in another interpreter and is never imported
  by the kernel. The Factory's reflection gate
  (`code_invariant_gates.reflective_access_findings`) judges calls in a
  module's syntax tree, not the contents of a string, so the runner's
  `setattr` stays legal while the module's own code calls none

## `installation`

### Owns

A17: the configuration file and its start checks — a regular private file of
the kernel's user, tokens at least 43 characters and pairwise distinct; the
re-read of the token list on every request when the file's digest changes, and
the state "no valid list" after a failed re-read — including a file that
cannot be read, which counts as changed (A16 rule 2) — in which `current_token_list`
returns none and `surface` refuses every request, with
the four checks of A16 rule 2; the selected manifest instance per service; the
manifest location and revision fixed at start (M28); resolution of a service
credential only when a request to that service is built.

### Knows

`models`, `data_provider`, `canonical_values`.

### Must not own

Comparing a presented token with the list (that is `surface`), reading the
manifest (that is `bindings`), or building a request.

### Hides

The configuration format, the file-mode checks, the credential reference
resolution on the host.

### Candidate public capabilities

```text
load_installation
current_token_list
selected_instance_name
resolve_service_credential
manifest_source
```

### Depth assessment

- kind: deep
- hidden mechanism: what the kernel may reach and with which secret is decided
  on the host and cannot be changed from a request

## `sandbox`

### Owns

A03: every execution of agent code, trial and real alike, from outside — the
fresh `bubblewrap` environment and its launch, the exchange directory, every
descriptor passed by inheritance at its own number, the runner started with
the command line `sandbox_runner` gives; the wall deadline and the output
count kept from outside, the closed outcome order, the bounded
`failure_detail`, confirmed cleanup, reporting an execution whose cleanup
cannot be confirmed as `crashed` with `cleanup_failed` (above, "Unconfirmed
cleanup"), and the start probe. A23: the exchange area of the data directory,
where every exchange directory is made, and its emptying at start, before the
probe — every entry removed, a link as a link and never followed, nothing
outside the area touched — the start stopping, with the full path of the entry,
when one cannot be removed. What happens inside the environment is
`sandbox_runner`'s (above, "The runner").

### Knows

`models`, `data_provider`, `canonical_values` (output fit), `clock` (monotonic
readings for the wall deadline), `sandbox_runner`.

### Must not own

Which implementation runs, what its outputs mean for a run or a verdict, where
files go next, any retry, or stopping the process — it reports, and its caller
records before `surface` stops; the runner's text, traps or limits.

### Hides

Namespaces and mounts, the exchange area and its directories, descriptor inheritance, the
wall deadline and the kill through a pidfd, process reaping.

### Candidate public capabilities

```text
execute_function
probe_sandbox
```

### Depth assessment

- kind: deep
- hidden mechanism: untrusted code computes and does nothing else, and every way
  it ends has one name

## `run_values`

### Owns

A13 rule 3's delivery check and the values of rule 6 (decision 32): every
StoredValue M21 a run derives for delivery, which no record of the node
producing it names — the
element a mapped element receives from its list, and a mapped node's
non-empty value list, the canonical array of its elements' values —, measuring every
delivered value list of a mapped node against `stored_value_bytes_max` and
`json_depth_max` before any of them is written or delivered — a file list is
not, its files having been measured when spooled (A15 rule 3) — (A13 rule
6, A15 rule 4), writing each through
`store.record_change` before it is checked or passed on, and
`canonical_values.fit_port_value` against the receiving port — a list on a
`map_over` port as a list, each element against that port, so an empty list
fits (A13 rule 3); the reference
to a mapped node's file list; the empty lists of a mapped node over an empty
list, built for the node's own record; and the class of each of these values
(A07 rule 3, A13 rule 6).

### Knows

`models`, `data_provider`, `canonical_values`, `store`.

### Must not own

Which element receives a value next, which list is delivered, or what a misfit
or a list over the ceiling concludes for an element, a node or a run
(`run_graph`, `runs`); any NodeExecution; a function's or a service's outputs.

### Hides

Slicing a JSON array, the canonical array of the elements' values, the size
measure, the order write-then-check.

### Candidate public capabilities

```text
assemble_mapped_lists
deliver_input
record_flow_output
empty_list_outputs
```

### Depth assessment

- kind: deep
- hidden mechanism: a value reaches a node only once written and checked; the
  signature returns a written reference or a misfit, so no caller can pass on
  an unchecked value or read an unwritten one

## `service_invoker`

### Owns

A09: building one HTTP request from a binding, the selected instance and the
node's inputs — URL, query and body encoding, headers, the credential — and
sending it once with no redirect, proxy or retry; the outcome table of A09 rule
5; the pre-send checks of the instance and the inputs (A09 rule 6). Withholding
any body that echoes the credential before it becomes an output or `failure_detail`
(A09 rule 7), since only it holds the credential at the answer. The request
description and its `request_digest` (A10 rule 7), since only the builder knows
what will be sent. The shape rules a binding's ports must satisfy to be
invocable (A09 rules 2 and 3), offered to `bindings`.

### Knows

`models`, `data_provider`, `canonical_values`, `installation`, `clock`.

### Must not own

Whether a send is authorised, any EffectAttempt or approval record, or whether
a binding is stale.

### Hides

HTTP transport, percent-encoding, multipart construction, TLS policy by
instance class, response size counting and decoding.

### Candidate public capabilities

```text
check_request_shape
prepare_request
send_prepared_request
```

### Depth assessment

- kind: deep
- hidden mechanism: one request per attempt whose every ending has one name
  that says whether the effect may have happened

## `functions`

### Owns

A02 and A04: slots and contract versions with their ceilings check, the
purpose rule of A01 rule 5 for slots, implementations, trial cases and the
corpus, trying an implementation, admission and the kernel's activation of
what it admits, rollback, and adding a captured case to the corpus once
`runs` has checked the capture (A15 rule 5).

### Knows

`models`, `data_provider`, `canonical_values`, `clock`, `store`, `sandbox`.

### Must not own

Execution itself (`sandbox`), which implementation a run uses after it started
(`runs` pins it), or who may author (`surface`).

### Hides

Case validation, corpus digest, the never-stop-early admission over the whole
corpus, verdict reuse for an unchanged corpus, the activation rule.

### Candidate public capabilities

```text
issue_contract_version
read_contract_version
read_slot
page_slots
read_implementation
submit_implementation
add_trial_case
try_implementation
roll_back_slot
add_captured_trial_case
current_activation
```

### Depth assessment

- kind: deep
- hidden mechanism: a growing regression corpus decides, with no human, which
  code serves a contract

## `bindings`

### Owns

A08: reading one service record at the configured revision, the operation's
`record_digest`, proposal checks in their fixed order, the owner's acceptance,
and the stale check before every send.

### Knows

`models`, `data_provider`, `canonical_values`, `clock`, `store`,
`installation`, `service_invoker` (request shape).

### Must not own

Sending, the request's encoding, authority, or writing the manifest.

### Hides

The manifest record format, the `exposed_as.http_api` and `idempotency_key`
parsing, the digest of one capability entry.

### Candidate public capabilities

```text
propose_binding
read_binding
check_installed_instances
accept_binding
check_binding_current
```

### Depth assessment

- kind: deep
- hidden mechanism: the kernel's picture of a service cannot drift from the
  manifest silently

## `flows`

### Owns

A05 and A06: composition of flow versions with its pre-proof refusals, the
purpose rule of A01 rule 5 for flows, the nine-phase proof with the first
failure, the highest effect class, and activation by the kernel or the owner.
The proof-time reach of disclosure classes (A07 rule 2). A26 rules 1–6 and 11:
a flow node's ports, its proof through the named version, the classes at its
boundary, mapping it, the expanded-node count against
`flow_expanded_nodes_max`, and the effect classes inside it; K-20's several
`map_over` ports in phase 5. The highest effect class of a listed flow (M12).

### Knows

`models`, `data_provider`, `canonical_values`, `clock`, `store`,
`functions` (contract versions), `bindings` (binding status and declared
classes).

### Must not own

Executing a flow, approvals or grants, or anything a run decides.

### Hides

Graph checks, the fixed phase and edge orders, the can-both-deliver rule of
guarded edges, cycle detection, class reach, the expanded-node count.

### Candidate public capabilities

```text
compose_flow_version
read_flow
read_flow_version
prove_flow_version
activate_flow_version
active_flow_version
flow_effect_class
page_flows
```

### Depth assessment

- kind: deep
- hidden mechanism: one deterministic answer to "why is this flow not proven"

## `effects`

### Owns

A10 and A11: reaching an operation element in the order of A11 rule 1 —
pre-send checks, authority, the in-flight record, the send, the outcome record
— approvals and their coverage by `request_digest`, standing grants and their
revocation — a grant naming one operation node by its node path in its flow
version, never a flow node (A26 rule 10) —, EffectAttempts — whose numbers
`store` assigns ("Attempt numbers") —, the owner's resolution of an
unknown outcome, and turning `in_flight` into `unknown` at start.

### Knows

`models`, `data_provider`, `canonical_values`, `clock`, `store`, `bindings`
(current check), `service_invoker` (prepare and send), `flows` (the active
version and its nodes, for a grant).

### Must not own

Which element is reached next or what a run's status is (`run_graph`), or the
trace of function nodes (`runs`).

### Hides

The approval, grant and attempt lifecycles and the two store calls around every
send, so that an effect is never sent twice without a fresh decision.

### Candidate public capabilities

```text
reach_operation_element
operation_element_conclusion
decide_effect_approval
resolve_unknown_outcome
grant_standing_approval
revoke_standing_approval
recover_in_flight_attempts
```

### Depth assessment

- kind: deep
- hidden mechanism: an effect leaves the kernel only on an input the owner
  covered, once, and an unknown outcome is never guessed
- one module, not three: the approval, the grant and the attempt change in the
  same two store calls around one send (A11 rule 1), so splitting them would
  split one transaction topology

## `run_conclusions`

### Owns

The conclusion of an element, node or mapped group (A13 rules 5–7 and 10,
A26 rule 8). For a function it interprets the latest recorded attempt. For an
operation it takes the answer of `effects.operation_element_conclusion` under
A11 rule 3, including the owner's resolution. A skip, upstream failure or
unequal-length refusal recorded for a whole node settles it without positions.

A delivered empty list has no positions. For a mapped flow over empty lists,
its one record without an index settles the node and supplies its outputs.
No inner graph or element state of the flow is needed to recognise that
record. The same history cannot leave the node eligible again.

For nonempty groups it interprets the member conclusions, including waits.
A mapped flow element also needs all its flow outputs to succeed. For a
successful group it asks `run_values.assemble_mapped_lists` for exactly the
outputs taken by edges, preserving the recorded references in position
order. A ceiling failure fails the node without changing a member's record
or releasing a partial output. The result names the node's conclusion and
available outputs separately from its element states.

The element states of a function or operation node are total over the
positions supplied: exactly one per position, in index order, and a position
with no recorded evidence is not reached (decision 85). Without positions
there are no element states, only whole-node records. A consumer therefore
never meets a position without a state.

### Knows

`models`, `data_provider` (execution and group conclusions), `effects`,
`run_values`.

### Must not own

Approval or resolution policy, list measurement, edge delivery, selection,
drafts, a run's resting status or any write.

### Hides

How recorded attempts, resolved effects, whole-node records, nested members
and assembly outcomes determine what a node has produced.

### Candidate public capabilities

```text
conclude_run_node
```

### Depth assessment

- kind: deep
- hidden mechanism: evidence for one node's conclusion across attempts and nesting

## `run_delivery`

### Owns

Whether each edge delivers (A13 rules 3–5 and 9), the resulting availability
and source at each receiving port, and the drafts for skips and upstream
failures (A15 rule 1). Read a guard only on success, from the guard port of
the source. Distinguish an undecided edge from a closed receiving port.
Failure of a predecessor takes precedence over guard closure. A draft is
based on the supplied history and cannot itself justify a further draft in
this plan. The facade supplies the receiving node's conclusion as known from
its whole-node records. A node whose conclusion settles it, by the provider
table of settling conclusions, receives no new draft. An absent or waiting
conclusion does not settle (decision 85).

Across the wiring of an unmapped flow (A26 rule 7), preserve each source's
variant, recorded reference or list and position when the receiving name
changes (decision 82). An output can be available independently of other
outputs. Report the closure of an unproduced output to the facade.

### Knows

`models`, `data_provider` (edge delivery, closing conclusions, conclusion
effects and settling conclusions), `store` (guard value bytes).

### Must not own

Writing or validating a value at its destination, interpreting an attempt,
selecting a ready node, declaring the run ended or reading a clock.

### Hides

How alternative edges, guards, upstream conclusions and wiring settle a port.

### Candidate public capabilities

```text
derive_run_delivery
```

### Depth assessment

- kind: deep
- hidden mechanism: the distinction between an open port and one that can never receive a value

## `run_readiness`

### Owns

The positions a node may take from its delivered inputs, the sources at
each position, and the choice among ready work (A13 rules 2, 3 and 10,
A26 rules 7–8). Undelivered lists have no positions yet. Equal nonzero
lengths pair inputs by position. Unequal lengths allow no work and yield
one violation draft with the canonical port lengths until its whole-node
record stands. All empty lists allow only the whole-node action, with the
original list sources, once the other inputs are available and only while
the node remains unsettled. This also applies to a mapped flow.

A node is settled only when its conclusion settles it by the provider table
of settling conclusions (decision 85). An absent or waiting conclusion does
not settle, so a waiting group still competes through its other positions.
Selection alone applies the history: the facade passes every node it found
positions for, of every kind.

Among siblings choose by node path. Within a selected mapped flow, choose
the first position with runnable work before comparing inner node paths in
that position. A wait or failure cannot block later positions. At a
function or operation node offer only an element whose state from the
conclusion owner is not reached; each of its positions has exactly one
state. A flow has no element states: the single action of an empty mapped
flow is offered while the node is unsettled. Supply the selected elements' input sources
in port-name order. A position keeps the list that delivered it.

### Knows

`models`, `data_provider` (settling conclusions), `store` (bytes of recorded
lists), `canonical_values` (canonical failure detail).

### Must not own

Expanding a pinned version, deciding whether an edge delivers, reinterpreting
a record, measuring output ceilings, ordering the trace or executing a node.

### Hides

How input cardinality and nested eligibility constrain the next action.

### Candidate public capabilities

```text
choose_run_node
```

### Depth assessment

- kind: deep
- hidden mechanism: selection across sibling paths and ordered positions

## `run_summary`

### Owns

The run-level decision from node conclusions, waits, available work and
flow-output availability (A13 rules 7–8, A14 rule 1). An owner's refusal
record rules out any next action or draft. Otherwise pending drafts or
ready work keep the run advancing. At rest use the waiting reasons and
their precedence, then node conclusions when nothing waits. Only a run
that has not ended retains waiting points (decision 43). Preserve produced
outputs and distinguish missing ones by the closure of their ports. The
result tells the facade whether to suppress work and which waits remain.

### Knows

`models`, `data_provider` (conclusion effects, waiting reason ranks and
resting statuses, ended statuses and missing-output reasons).

### Must not own

Resolving an attempt, applying a guard, choosing a node, assembling a list,
cancelling the run or writing its status.

### Hides

How refusal, runnable work, waits and terminal outcomes determine one
consistent answer including partial outputs.

### Candidate public capabilities

```text
summarize_run
```

### Depth assessment

- kind: deep
- hidden mechanism: consistency of the run's status, waiting points and outputs

## `run_graph`

### Owns

The one read-only plan of the pinned graph for `runs` (A13, A26 rules 7–8,
decision 32 and the owner's decision of 2026-12-13). Only this facade calls
the four planning companions. It owns graph expansion, the addresses of
nested instances, and the order in which facts become available. Every
source must be resolvable regardless of declaration order. Conclusions enable
delivery and delivered lists determine which positions can have conclusions
downstream. These dependencies recur within each named graph.

Use the supplied named versions for flow ports. Find function and operation
port declarations by node ids alone, retaining every index for element
identity (decisions 74 and 83). Expand only actual positions of a mapped
flow. Pass upstream facts across unmapped wiring per port. Keep a whole-node
record visible to the conclusion owner even when no inner graph exists.

The facade filters nothing by history (decision 85). It passes every set of
positions it obtained to selection, and a receiving node's conclusion from
its whole-node records to delivery. A propagation draft arises only for a
node whose inputs can no longer all arrive, so such a node has no positions
and whole-node records are all that can settle it. The companions read
settlement from the provider table; the facade does not decide it.

Each companion returns named facts in models owned by `models`: node and
element conclusions with output sources, edge and port states with derived
drafts, positions and ready work with their sources or a length violation,
and the run summary. The facade supplies those facts to their consumers.
It combines the answers into the existing plan, respecting the summary's
suppression of work, in root edge order for edges, output name order for
outputs, and node path then element index order for element states, drafts
and waits (A15 rule 1). That reporting order never selects the next position.

### Knows

`models`, `run_conclusions`, `run_delivery`, `run_readiness`, `run_summary`.
The time of every draft is the `now` supplied by `runs`.

### Must not own

Any write, execution, validation of a delivered value, a second interpretation
of the companions' decisions, or when to advance a run.

### Hides

The dependency order and identities of expanded graphs and their intermediate
facts. No caller of the facade sees an internal planning operation.

### Candidate public capabilities

```text
plan_run
```

### Depth assessment

- kind: deep
- hidden mechanism: composing one deterministic plan across pinned nested graphs

## `runs`

### Owns

A12, A14, A15 and A13 rule 1: starting a run and pinning; advancing it inside
the request that moves it, as the one loop that asks `run_graph` where the run
stands, has `run_values` deliver each input, executes a function element
through `sandbox` and reaches an operation element through `effects`, and
writes the run's progress; resume, cancel, the run's spool and its release,
which ended runs no longer keep a spool at start, start-up recovery of every
run not ended (above, "Recovering a waiting point"), the conditions of
capturing a failed execution (A15 rule 5), and the trace: every NodeExecution
other than the one `effects` writes to conclude an operation element by a
send, a pre-send failure or the owner's refusal — `run_graph`'s drafts
included —, and the class of function outputs and flow inputs (A07 rule 3).
A26 rule 9: the start check and the pins cover the function nodes inside flow
nodes, each by its node path; `runs` reads every named version of the pinned
graph through `flows.read_flow_version` and passes them to `run_graph`.

### Knows

`models`, `data_provider`, `canonical_values`, `clock`, `store`, `sandbox`,
`run_values`, `functions` (current activation, a function node's ports),
`bindings` (an operation node's ports, through `bindings.read_binding`), `flows`
(active version), `effects`, `run_graph`.

### Must not own

Readiness, guards, propagation or the run's derived status (`run_graph`), the
values derived for delivery and their check (`run_values`), approval coverage,
attempt numbers or the send (`effects`), the proof (`flows`), or who may start,
resume or cancel (`surface`).

### Hides

The order of one advance, the store calls that move a run, element execution,
the spool lifecycle.

### Candidate public capabilities

```text
start_run
continue_after_approval
continue_after_resolution
resume_run
cancel_run
release_run
recover_running_runs
read_run
capture_failed_execution
runs_of_flows
```

### Depth assessment

- kind: deep
- hidden mechanism: a run moves only inside a request, in one order of steps,
  and every step is recorded before the next one

## `catalogue`

### Owns

A25: setting the labels of a flow or a slot as a whole set, the no-change of
an equal set, the refusals of an empty or repeated label, comparing labels by
code point, and listing flows and slots by one label with the facts M02 and
M12 name for an item.

### Knows

`models`, `data_provider`, `canonical_values`, `clock`, `store`, `functions`
(slots and their current contract version and activation), `flows` (flows,
their versions, active versions and `flow_effect_class`).

### Must not own

Any meaning of a label, any fact of a flow or slot it lists (`flows`,
`functions`), or paging and actor checks (`surface`, `store`).

### Hides

The current set of a target as its last LabelSet, set comparison, the label
filter over listed targets.

### Candidate public capabilities

```text
set_labels
list_flows
list_slots
```

### Depth assessment

- kind: deep
- hidden mechanism: labels as plain text sets and one listing over flows and
  slots, so the kernel never decides what a word means; kept apart from
  `flows` and `functions` because it changes for a different reason and lists
  both

## `processes`

### Owns

A24: composing process versions with their refusals and the purpose rule of
A01 rule 5, activation by the owner, and the state read — which runs qualify
and count for a step, the order by store positions, the matching of
alternatives, the seven step states in their order, and the subject's class
(M33); and which version of a process is active (A24 rule 9).

### Knows

`models`, `data_provider`, `canonical_values`, `clock`, `store`, `flows`
(versions, ports, active versions, highest effect class), `runs`
(`runs_of_flows`).

### Must not own

Starting, scheduling or retrying a run, any record about a run, approvals, or
a run's own answer (`runs`, `run_graph`).

### Hides

Qualification and counting over the runs of a step's flows, the predecessor
order by store positions, the precedence of step states.

### Candidate public capabilities

```text
compose_process_version
activate_process_version
read_process
read_process_state
```

### Depth assessment

- kind: deep
- hidden mechanism: one answer to "where does this subject stand", the same
  from the same records, without the kernel ever running a step

## `surface`

### Owns

A16: the one MCP entrance — request size, token comparison in constant time
against the installation's current list, the depth of the message (A20), the operation schemas and their
bounds, the actor table of A16 rule 3, handling one request at a time to its
end, run advancement included (A18 rule 3), and one request on each accepted
connection, the connection ending with that request's answer, so no client holds
the entrance between two answered requests (A22), paging parameters, the reads of
inspection, traces and the repair view of a slot (A15 rule 6), the actions of
A24 and A25 in its actor table, and responses that
carry no secret, path or stack trace; ending the process when a module returns
the stop of an unconfirmed cleanup, after that module has written its record
(above, "Unconfirmed cleanup"). The single rule that an agent receives a
`personal_data` value or file only as digest and class, and a classified
`failure_detail` only as length and class (A07 rules 4 and 5). The order of
process start, every step required, as "Start" above lists it: installation,
the installed instances, store, the exchange area's emptying and the sandbox
probe, `in_flight` recovery, run recovery, and only then the first request
(A03 rule 8, A09 rule 1, A14 rule 5, A18, A23).

### Knows

Every module's public capabilities, except `store_persistence` and
`store_spool`, which only `store` calls.

### Must not own

Any operation's own checks or records; it decides only whether a request
reaches an operation and what of the answer a caller may see.

### Hides

The MCP protocol, request schemas, the masking of personal data, error
sanitising.

### Candidate public capabilities

```text
serve_kernel
```

### Depth assessment

- kind: deep
- hidden mechanism: one entrance and one list of who may do what, so nothing an
  agent sends becomes the owner's decision

## Carried from State 2

Two single-review topics of round 19 that change no rule of State 2; closed in
the state named, by the module named:

- State 5, `effects`: which of several approved, unused approvals with the same
  `request_digest` is used — possible after owner decision 18 when a restart
  changes a header and changes it back. Closed: State 5, closed question 2.
- State 6, `bindings` and `effects`: whether a send whose declared
  idempotency-key field is `null` is refused.
- State 5, `effects`: which FlowActivation M18 a `draft-write` send names as its
  authority (A10 rule 6) when the run's version was activated more than once.
  Closed: State 5, closed question 3.

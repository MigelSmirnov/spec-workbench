# State 1 — Cabinet Kernel models

## Status

Draft of 2026-09-29. Models are derived from the decisions K-01 to K-17 and the
primary actions of State 0. Every model and every fact names who reads it; a fact
nobody reads is not carried. This state names product meaning, identity, facts,
lifecycle and persistence; types, optionality and the complete field lists belong
to the State 6 model closure.

Groups: functions M01–M09, services M10–M11, flows M12–M18, runs M19–M23,
authority M24–M26, principals and installation M27–M28, processes and labels
M29–M34.

On 2026-12-09 State 0 added K-18 to K-21. They add the process models M29–M33
and the label record M34, a third node kind and a map over several ports to
FlowNode (M14), and two store positions to Run (M19). One rule addresses a node
for every record that names a node of a run or of a flow version — WaitingPoint
(M20), SpooledFile (M22, its producer), NodeExecution (M23), EffectApproval
(M24), StandingGrant (M25) and EffectAttempt (M26): a node inside a flow node
(K-21) is named by its node path, the node ids from the run's or grant's own
flow version down to it. A record of a run also names, for each mapped node on
that path, outermost first, the index of the element it belongs to; a record
that stands for a node mapped over an empty list names none for that node's
own level, as M21's record has no `map_index`. A StandingGrant is a record of
a flow version, not of a run, and names the node path alone, never an element
index. A node outside any flow node keeps its `node_id`, and in a record of a
run its one `map_index` when it has one, so records of flows without flow
nodes read as before. A standing grant names one operation
node, never a flow node, which does not execute: an operation inside a flow
node is granted by its node path in the grant's flow version (K-08, K-21). A
flow node is mapped as any node is
(K-21: connected as any node is); the designing agent chose this on 2026-12-09
because K-21 names no exception.

A store position is the place of one change in the store's order (K-17): the
store gives each change the next position when it is written, positions are
unique in one installation's store and only compare, and a record keeps the
position it was written with. Records order by positions alone, never by
clock instants (State 2, A19 rule 3).

Not carried over from `examples/cabinet-flow`, because State 0 removed their
reason: the semantic vocabulary (axes, terms, relations, revisions, proposals),
agent delegations and authentication throttling, store continuity, automatic
outcome reconciliation, binding drift history, copying and withdrawing trial
cases, disclosure ceilings and per-reader redaction.

Closed value sets named here (statuses, kinds, classes, reasons) are product
facts; each becomes one enumeration of `models` (SPEC_STANDARD 15.3.1). A set
named here as ordered — disclosure classes (M01), effect classes (M10) — is
ordered by the declared order of its enumeration, and its members are compared
only by that position, never as text (pre-contract data closure, 2026-10-03).

Every content-derived identity and digest in this kernel is the lowercase hex
SHA-256 of the canonical JSON of the model's meaning facts — never of who created
it or when. Canonical JSON is the JSON Canonicalization Scheme of RFC 8785 (JCS):
keys sorted, no insignificant whitespace, UTF-8, its number and string forms, no
non-finite numbers (State 2, A01). The
idempotency key of an effect (M26) uses the same rule.

## Model M01 — Port

### Meaning

One typed input or output position of a contract version, an operation binding
or a flow version. Read by the flow proof (K-06, K-07, K-14), by edge validation
at run time (K-07) and by the sandbox and the operation invoker to shape what
they pass.

Candidate fields:

- `name`: unique within its owner and direction;
- `direction`: `input` or `output`;
- `value_schema`: the schema a value on this port must satisfy, written in the
  subset of JSON Schema the kernel supports; an edge requires both ports to carry
  the same schema, the same carriage and, for files, the same media type (K-06);
- `carriage`: `value` or `file`;
- `media_type`: present exactly on a `file` port — the one media type it carries (K-06);
- `cardinality`: `one` or `many` — `many` is what a map runs over (K-07);
- `disclosure_class`: `open`, `business_confidential` or `personal_data`, ordered
  in that sequence from lowest to highest — on a node's input the highest class it
  accepts; on a flow input the exact class the kernel gives every value arriving
  there, since a caller declares none; on a binding output the class the service returns. A function
  output port carries no class and it is not part of the contract version's
  identity (K-14): the proof takes it as the highest class
  that can reach the function's inputs, and a run as the highest class the
  execution actually received; a function with no inputs yields `open`. A flow
  output port carries no class either: its value keeps the class it arrived
  with.

### Identity

value

### Identity evidence

Substitution: two ports with equal facts are interchangeable within the same
owner. Continuity: a port has no life apart from its immutable owner; a changed
port is a new version of the owner.

### Source of truth

The contract version, binding or flow version that declares it.

### Lifecycle candidate

None; immutable with its owner.

### Persistence candidate

Durable as part of its owner.

### Open questions

None.

## Model M02 — Slot

### Meaning

The named place a function occupies, which keeps its name while its contract
versions and implementations change. Read by the agent for repair (K-12: one slot,
its current implementation and its recent evidence) and by inspection. A slot's
current contract version is the one issued last; its current implementation is
that version's current activation.

Candidate fields:

- `slot_id`: a stable name the creating agent chooses; unique in the kernel, and a
  name already taken is refused;
- `purpose`: plain words for the owner and the agent, fixed when the slot is
  created — taken from the request that issues its first contract version,
  which is refused without one; a later contract version naming the slot with
  the same purpose, or with none, is accepted, and with a different one is
  refused (State 2, A01 rule 5);
- `created_by`, `created_at`: the `issued_by` and `issued_at` of the slot's
  first contract version, which creates it.

Its labels are not a fact of the slot: they are the current LabelSet (M34)
naming it, read by listing slots (K-19). A listed slot's ports are those of
its current contract version.

### Identity

entity

### Identity evidence

Substitution: two slots with the same purpose are still different places; flows
and repairs address one of them. Continuity: the slot stays the same while new
contract versions and implementations are issued for it.

### Source of truth

The kernel's store; created when an agent with the author right issues the first
contract version under a new slot name — there is no separate create action.

### Lifecycle candidate

Created; no retirement in this kernel.

### Persistence candidate

Durable.

### Open questions

None.

## Model M03 — ContractVersion

### Meaning

The immutable declaration of what one version of a slot's function takes and
returns. Pinned by flow nodes and activations (K-04); read by trial, admission,
the sandbox and the proof.

Candidate fields:

- `contract_version_id`: derived by the kernel from `slot_id`, `inputs`, `outputs`
  and `resource_bounds` (K-04);
- `slot_id`;
- `inputs`, `outputs`: Ports (M01);
- `resource_bounds`: ResourceBounds (M04);
- `issued_by`, `issued_at`.

### Identity

value

### Identity evidence

Substitution: equal content yields the same version. Continuity: none; a change is
another version, so a flow pinned to a version never changes meaning.

### Source of truth

Issued by the kernel on an agent's request.

### Lifecycle candidate

None; immutable after issue.

### Persistence candidate

Durable.

### Open questions

None.

## Model M04 — ResourceBounds

### Meaning

The limits one function execution runs under (K-05). Read by the sandbox.

Candidate fields:

- `wall_time_ms`, `memory_bytes`, `output_bytes`, `process_count`: each at most
  the release ceiling of the same name.

### Identity

value

### Identity evidence

Substitution: equal limits are interchangeable. Continuity: none.

### Source of truth

The contract version; a bound above the release ceiling is refused, never
clamped (State 2, A02).

### Lifecycle candidate

None.

### Persistence candidate

Durable as part of its contract version.

### Open questions

None.

## Model M05 — Implementation

### Meaning

Immutable Python code for one contract version (K-04, State 0 question 4). Read
by trial, admission and the sandbox; shown to the agent repairing its slot.

Candidate fields:

- `implementation_id`: derived from `contract_version_id` and `code`, so equal
  code for another contract version is another implementation;
- `contract_version_id`;
- `code`: the Python source;
- `submitted_by`, `submitted_at`.

### Identity

value

### Identity evidence

Substitution: equal code for the same contract version is the same
implementation. Continuity: none; changed code is another implementation.

### Source of truth

The kernel's store, from an agent's submission.

### Lifecycle candidate

None; implementations are never deleted, so rollback can select an earlier one.

### Persistence candidate

Durable, including the code.

### Open questions

None.

## Model M06 — TrialCase

### Meaning

One input set, with its expected output when one is known, that every
implementation of a contract version must pass (K-05). Read by trial and
admission.

Candidate fields:

- `trial_case_id`: derived from `contract_version_id`, `inputs` and
  `expected_outputs` — not from its origin or who added it; a case equal in those
  facts to an existing one is that case, and the existing origin stays;
- `contract_version_id`;
- `inputs`: StoredValues (M21) by input port; a `many` file port holds a list of
  file fixtures in its order, a repeated file kept as often as it occurs;
- `expected_outputs`: StoredValues by output port, a `many` file port as a list
  like `inputs`, absent when only the absence of failure is required — always
  absent for a captured case;
- `origin`: `authored` or `captured`;
- `captured_from`: the NodeExecution (M23) it was captured from, named by that
  record's `run_id`, `node_id`, `map_index` and `attempt_number` (its node and
  element by the node-addressing rule of Status), present exactly
  when `origin` is `captured` — only an execution of a function node pinned to the
  same contract version that was executed and did not succeed can be captured
  (K-05) — not a `skipped_by_guard` or `upstream_failed` record, and not one
  whose run was already released, since its spooled files are gone; its inputs,
  including files, become the case's inputs;
- `added_by`, `added_at`.

### Identity

value

### Identity evidence

Substitution: equal content is the same case. Continuity: none; the corpus only
grows.

### Source of truth

The kernel's store.

### Lifecycle candidate

None; never withdrawn in this kernel.

### Persistence candidate

Durable, with the values it names.

### Open questions

None.

## Model M07 — TrialExecution

### Meaning

The evidence of running one implementation on one trial case (K-05). Read by
admission and by the agent repairing the slot.

Candidate fields:

- `trial_execution_id`: minted at random by the kernel;
- `implementation_id`, `trial_case_id`;
- `outcome`: `passed`, `output_mismatch` (outputs valid but not equal to the
  case's expected outputs), `contract_violation`, `sandbox_violation`, `timeout`,
  `resource_exhausted` or `crashed`;
- `outputs`: only when the execution succeeded — passed or output mismatch —,
  none otherwise; by output port: a StoredValue for a `value` port; for
  a `file` port only its facts — digest, size and media type, no bytes and never a
  StoredValue — and for a `many` file port a list of such facts in output order,
  a repeated file kept as often as it occurs;
- `resources_used`;
- `detail_code`: the closed detail of State 5 when the outcome has one —
  `cleanup_failed` for a `crashed` execution whose cleanup was not confirmed
  (A03 rule 7), `value_too_large` (A15 rule 4) — none otherwise;
- `executed_at`;
- `executed_by` (K-15): the agent whose explicit try ran it, or `kernel` for
  admission.

### Identity

entity

### Identity evidence

Substitution: fails — an execution is an observation; two runs of the same pair
are two observations with equal facts possible, and both are kept, so the
record is told apart by its minted `trial_execution_id` (A01 rule 2), not by its
values. Continuity: trivial; it is issued once and never changed. Entity issued
once, not a value (SPEC_STANDARD 15.1.1: a value has no identifier of its own;
pre-contract data closure, 2026-10-03).

### Source of truth

The sandbox's observation, recorded by the kernel.

### Lifecycle candidate

None.

### Persistence candidate

Durable.

### Open questions

None.

## Model M08 — AdmissionVerdict

### Meaning

The one verdict on one implementation over the whole active corpus of its
contract version (K-05): recorded once and then reused, never computed again
(A04 rule 2). Read by activation, which requires an `admitted`
verdict over the current corpus.

Candidate fields:

- `implementation_id`;
- `corpus_digest`: the digest of the corpus the verdict covered;
- `trial_executions`: the TrialExecutions (M07) this admission ran — one per
  active case;
- `verdict`: `admitted` or `refused`;
- `reason`: for `refused`, `empty_corpus`, or the first failing case and its
  outcome;
- `decided_at`.

### Identity

value

### Identity evidence

Substitution: the verdict recorded for an implementation and a corpus digest is
the verdict for that pair. Continuity: none; a grown corpus needs a new verdict.

### Source of truth

Computed by the kernel when an implementation is submitted and no verdict for it and
the current corpus digest exists, from the TrialExecutions of that admission: every
active case of the corpus is run again for the implementation at admission time, and
the verdict covers exactly those executions.

### Lifecycle candidate

None.

### Persistence candidate

Durable.

### Open questions

None.

## Model M09 — Activation

### Meaning

The selection of one admitted implementation for one contract version (K-04):
by the kernel on an admitted verdict of a submission, new or reused, or as a rollback by the owner or an
agent with the author right choosing an earlier implementation admitted over the
current corpus.
Read when a run pins its function nodes. The current activation of a contract
version is the one recorded last; the store has one writer (K-17), so records have
one order.

Candidate fields:

- `contract_version_id`, `implementation_id`;
- `activated_by`, `activated_at`.

### Identity

entity

### Identity evidence

Substitution: fails — each activation is one issued selection; activating the
same implementation again is a new record with its own position in the store's
order (A01 rule 3), not the earlier one. Continuity: trivial; it is issued once
and never changed. Rollback is another activation. Entity issued once, not a
value (SPEC_STANDARD 15.1.1; pre-contract data closure, 2026-10-03).

### Source of truth

The kernel on an admitted verdict of a submission, new or reused; the owner or an agent with the author right
for a rollback to an earlier admitted implementation.

### Lifecycle candidate

None.

### Persistence candidate

Durable.

### Open questions

None.

## Model M10 — ManifestOperation

### Meaning

The kernel's reading of one operation of one microservice in the platform
manifest (K-03). Read when a binding is proposed or accepted and every time the
operation is invoked, to check that the manifest record still has the pinned
digest (A08 rules 5–7).

Candidate fields:

- `service_id`, `operation_name`;
- `record_digest`: the digest of the operation's own capability entry in the
  service's manifest record, not of the whole record (State 2, A08);
- `effect_class`: `read`, `draft-write`, `state-transition`, `external-effect`
  or `destructive`, ordered in that sequence from lowest to highest (K-08);
- `idempotency_key_fields`: the request fields the manifest names as the key;
- `http_method`, `path`: the declared exposure;
- `base_url`: the manifest's base URL of the one instance the installation
  selects for the service (K-16); the installation chooses the instance, the
  manifest gives its address.
- `required_headers`, `instance_class`: that instance's required headers and
  class as the manifest states them (State 2, A08 rule 2, A09 rules 1 and 4);
  each is absent when the installation selects no instance or that instance
  does not state it, and judging them is the invoker's (A09 rule 6), not the
  manifest reading's. Only an operation the service exposes over its own HTTP
  API is read into a ManifestOperation (A08 rule 3), so no channel is carried:
  every reading has the same one (checked State 1, 2026-10-03).

### Identity

value

### Identity evidence

Substitution: equal readings of the same record digest are the same. Continuity:
none; a changed record is another reading. This is an issued snapshot of an
external authority.

### Source of truth

The platform manifest; the kernel mirrors, never writes it.

### Lifecycle candidate

None.

### Persistence candidate

Read on demand; the pinned digest is kept in the binding.

### Open questions

None.

## Model M11 — OperationBinding

### Meaning

The owner-accepted typing of one manifest operation (K-03): its input and output
ports, pinned to one manifest record digest. Read by the flow proof and by the
operation invoker.

Candidate fields:

- `binding_id`: minted at random by the kernel when proposed; two proposals with
  equal content are two bindings;
- `service_id`, `operation_name`, `record_digest`: the pinned capability entry —
  the kernel reads the digest from the manifest when the binding is proposed; the
  proposer names only the service and operation;
- `effect_class`, `idempotency_key_fields`: copied from the manifest record, never
  supplied by the proposer;
- `inputs`, `outputs`: Ports (M01);
- `status`: `proposed` or `accepted`;
- `proposed_by`, `proposed_at`;
- `accepted_by`, `accepted_at`: the owner and the time of acceptance, present
  exactly when `accepted`.

### Identity

entity

### Identity evidence

Substitution: two proposals with the same ports are separate requests the owner
decides separately. Continuity: the same binding moves from proposed to accepted;
its ports and pin never change — a different typing is a new binding. A proposal
the owner does not accept stays proposed and is invocable by nobody.

### Source of truth

The kernel's store; accepted only by the owner.

### Lifecycle candidate

`proposed` → `accepted`, final.

### Persistence candidate

Durable.

### Open questions

None.

## Model M12 — Flow

### Meaning

The named place of a flow whose versions change (K-07). Read to find the flow's
active version when a run starts.

Candidate fields:

- `purpose` of a flow is fixed when the flow is created — taken from the
  request that composes its first version, which is refused without one; a
  later version naming the flow with the same purpose, or with none, is
  accepted, and with a different one is refused (State 2, A01 rule 5);
- `flow_id`: a stable name the creating agent chooses; the first flow version
  composed under a new name creates the flow — there is no separate create
  action;
- `purpose`;
- `created_by`, `created_at`: the `authored_by` and `authored_at` of the flow's
  first version, which creates it.

Its labels are not a fact of the flow: they are the current LabelSet (M34)
naming it, read by listing flows (K-19). A listed flow's ports and highest
effect class are those of its active version and its activation (M18); a flow
with no active version is listed as such, with the ports of its version
recorded last and the highest effect class of that version's operation nodes,
inside its flow nodes too, by the effect classes their bindings declare (M11),
an operation node whose binding the kernel does not hold counting as the
highest class, so a listing never understates; `read` when it has none.
A process step (M31) names a flow, not
a version (K-18).

### Identity

entity

### Identity evidence

Substitution: two flows with the same purpose are still different flows.
Continuity: the flow stays the same while versions are added.

### Source of truth

The kernel's store.

### Lifecycle candidate

Created; no retirement in this kernel.

### Persistence candidate

Durable.

### Open questions

None.

## Model M13 — FlowVersion

### Meaning

One immutable, acyclic graph of a flow (K-07). Read by the proof, by activation
and by every run of it.

Candidate fields:

- `flow_version_id`: derived from `flow_id`, `inputs`, `outputs`, `nodes`, `edges`
  and `constants`;
- `flow_id`;
- `inputs`, `outputs`: the flow's own Ports (M01), always `value` carriage (K-10);
- `nodes`: FlowNodes (M14);
- `edges`: FlowEdges (M15);
- `constants`: FlowConstants (M16);
- `authored_by`, `authored_at`.

### Identity

value

### Identity evidence

Substitution: equal content is the same version — composing it again returns the
existing version and its first author. Continuity: none; a change is another
version.

### Source of truth

The kernel's store, from an agent's composition.

### Lifecycle candidate

None.

### Persistence candidate

Durable.

### Open questions

None.

## Model M14 — FlowNode

### Meaning

One node of a flow version (K-02, K-07). Read by the proof and by the run.

Candidate fields:

- `node_id`: unique within the version;
- `kind`: `function`, `operation` or `flow` — a `flow` node stands for the graph
  of another flow's version (K-21) and never executes itself; function and
  operation nodes are the only ones that execute (K-02);
- `contract_version_id`: present exactly for a function node;
- `binding_id`: present exactly for an operation node — the proof refuses a
  binding that is not `accepted` (K-03);
- `flow_version_id`: present exactly for a flow node — the version it stands
  for, which need not be active; its ports are that version's flow inputs and
  outputs (K-21). It names a version the kernel already holds, and a version's
  id is derived from its content (M13), so a chain of flow nodes never returns
  to a version that contains it. A flow node writes no NodeExecution of its own
  but one, and nothing inside it is then recorded: mapped over an empty list,
  it writes the one NodeExecution M21 names, with the facts of the record a
  function node mapped over an empty list writes (M21, A13) — its node path, no
  element index for its own level as that record has no `map_index`, the
  node's inputs as delivered, its outputs the empty lists, status `succeeded`
  — except `executed`, absent as for a node not executed; mapped over lists of
  unequal length, it writes the one record State 2 gives such a node (A13
  rule 10), with the same facts but status `contract_violation`, no outputs
  and the lengths in its `failure_detail`;
- `map_over`: the set of input ports `many` edges map the node over, one or
  more, when mapped; their order and repetition carry no meaning. The node runs once per element in list order (a `many` value is a
  list), the n-th run taking the n-th element of every mapped port (K-20);
  every other input is given the same value for every element; each output
  collects one result per element in that order.

### Identity

value

### Identity evidence

Substitution and continuity follow the flow version that holds it.

### Source of truth

Its flow version.

### Lifecycle candidate

None.

### Persistence candidate

Durable within its flow version.

### Open questions

None.

## Model M15 — FlowEdge

### Meaning

One connection from an output port to an input port (K-06, K-07), optionally
enabled only when a declared closed output value is present. Read by the proof
and the run.

Candidate fields:

- `from_node`, `from_port`: a node's output port or a flow input;
- `to_node`, `to_port`: a node's input port or a flow output; a flow input or
  flow output endpoint has the empty string as its node (A05 rule 2), never the
  `flow_id`; the empty string is reserved for these endpoints, so no node has it
  as its `node_id` and composition refuses one that does;
- `guard`: present when the edge is guarded — an output port of the same source
  node whose value schema is a closed set of values, and the one member of that
  set that enables the edge when that port's value equals it; the proof refuses a
  guard on a port without a closed set or with a value outside it. A node one of whose input ports can no longer receive a value, because
  every edge into that port is disabled by its guard or comes from a skipped
  node, is not executed and is recorded `skipped_by_guard` (A13 rule 4, per
  input port) — a port fed by a constant receives it and is never skipped, and
  `upstream_failed` wins when both apply (A13); several enabled guarded edges each
  deliver independently, and the proof refuses two edges that can both deliver to
  one input port, whatever its cardinality (State 2, A05).

### Identity

value

### Identity evidence

Follows its flow version.

### Source of truth

Its flow version.

### Lifecycle candidate

None.

### Persistence candidate

Durable within its flow version.

### Open questions

None.

## Model M16 — FlowConstant

### Meaning

A typed literal pinned in a flow version and delivered to one input port like any
other value (K-04: a function has no configuration). Read by the run.

Candidate fields:

- `to_node`, `to_port`;
- `value`: the `value_id` of a StoredValue (M21) of `value` carriage — a
  constant is never a file — written when the version is composed, whose class
  the composing agent declares with the constant; a run delivers that
  StoredValue as it is.

### Identity

value

### Identity evidence

Follows its flow version.

### Source of truth

Its flow version.

### Lifecycle candidate

None.

### Persistence candidate

Durable within its flow version.

### Open questions

None.

## Model M17 — ProofResult

### Meaning

The answer of proving a flow version (K-07): proven, or the first failing edge or
node with the reason. Returned to the agent composing the flow and computed again
at activation; nothing else reads it.

Candidate fields:

- `flow_version_id`;
- `proven`: yes or no;
- `failure`: the first failing edge or node and why, when not proven;
- `highest_effect_class`: of the version's operation nodes, when proven, and
  `read` for a version without operation nodes.

### Identity

value

### Identity evidence

Substitution: proving the same version gives the same result. Continuity: none.

### Source of truth

Computed by the kernel.

### Lifecycle candidate

None.

### Persistence candidate

Not persisted; computed on demand.

### Open questions

None.

## Model M18 — FlowActivation

### Meaning

The selection of one proven flow version as the flow's active version (K-08:
the kernel for read-only versions, the owner otherwise). Read when a run starts
and when a standing grant is checked. A flow's active version is the one recorded
last (K-17); a new activation replaces the previous one at once, and runs already
started keep the version they pinned.

Candidate fields:

- `flow_version_id`;
- `highest_effect_class`: from the proof at activation;
- `activated_by`, `activated_at`.

### Identity

entity

### Identity evidence

Substitution: fails — each activation is one issued selection; activating again a
flow version that is not the active one is a new record with its own position in
the store's order (A01 rule 3), not the earlier one; asking for the active
version records nothing (A06 rule 4). Continuity: trivial; it is issued once
and never changed. Switching back is another activation. Entity issued once, not
a value (SPEC_STANDARD 15.1.1; pre-contract data closure, 2026-10-03).

### Source of truth

The kernel, after proof and, for effectful versions, the owner.

### Lifecycle candidate

None.

### Persistence candidate

Durable.

### Open questions

None.

## Model M19 — Run

### Meaning

One execution of one active flow version (K-09). Read by the executor as it
advances, by the owner and agents inspecting it, and by resume and cancel.

Candidate fields:

- `run_id`: minted at random by the kernel when the run starts;
- `flow_version_id`: pinned at start;
- `pinned_implementations`: for every function node, inside flow nodes too, the
  implementation of the contract version's current activation at start, by
  node path (Status); the elements of a mapped node share its pin;
- `inputs`: StoredValues (M21) by flow input port;
- `outputs`: StoredValues by flow output port, as produced;
- `status`: `running`, `awaiting_approval`, `pending`, `succeeded`, `failed`,
  `refused` or `cancelled` — the last four final;
- `cancelled_by`: the owner, present exactly when `cancelled`;
- `waiting`: WaitingPoints (M20) while the run waits; a run may wait at several
  nodes at once — its status is `awaiting_approval` when any of them waits for the
  owner's approval, otherwise `pending`;
- `started_by`, `started_at`, `ended_at`;
- `started_position`, `ended_position`: the store positions (K-17) of the change
  that started the run and of the change that ended it. For every run started
  since the kernel keeps them, both are recorded whether or not a process
  reads it, the second present exactly when the run has ended; a run started
  before has them only as the end of this item says; `started_at` and `ended_at` are clock instants and
  order nothing (State 2, A19 rule 3). A process state (M33) orders a step's
  success before a later step's start by these positions alone (K-18). A run
  started before the kernel kept these positions has no `started_position`,
  and none is made up; when it ends afterwards, the change that ends it
  records its `ended_position` as for any run. Such a run that ended before
  has neither: it is known only to have ended before every run whose
  `started_position` is recorded, and its order against another such run is
  not known (owner, 2026-12-09: the store is read as it is, not migrated);
- `resumptions`: each resume of the run — who resumed it and when (K-15);
- `released_by`, `released_at`: for a `failed` run, who released its spool and
  when; until then its spooled files stay (K-10).

### Identity

entity

### Identity evidence

Substitution: two runs of the same version with the same inputs are different
runs with their own traces and effects. Continuity: the run stays the same while
it advances, waits and ends.

### Source of truth

The kernel's store.

### Lifecycle candidate

While some nodes wait, independent branches keep running (K-09). The run is
`failed` when no node can run any more and some node failed, `succeeded` when every
node and output concluded successfully.
`running` ↔ `awaiting_approval` | `pending`; → `succeeded` | `failed` | `refused`
(the owner refused an effect) | `cancelled` (the owner cancelled). Resume
retries the nodes waiting on an unreachable service whatever else the run waits
for; a node waiting on an unknown outcome continues only on the owner's
resolution, and one waiting for approval only on the owner's decision (K-09).

### Persistence candidate

Durable.

### Open questions

None.

## Model M20 — WaitingPoint

### Meaning

Why a run is not advancing at one node (K-09). Read by the owner and agents
inspecting the run and by approve, resolve and resume.

Candidate fields:

- `node_id`, `map_index` — inside a flow node, the node path and one element index per mapped level outermost first, by the node-addressing rule of Status, and these together are the record's node and element;
- `reason`: `owner_approval`, `service_unreachable` or `outcome_unknown`.

### Identity

value

### Identity evidence

Substitution: equal facts are the same waiting point. Continuity: none; it exists
while the run waits there.

### Source of truth

The run.

### Lifecycle candidate

None.

### Persistence candidate

Durable within the run.

### Open questions

None.

## Model M21 — StoredValue

### Meaning

One validated value an edge carries, a run takes or returns, or a trial case
holds (K-10), stored by its content. Read by nodes as input, by trace readers and
by trial.

Candidate fields:

- `value_id`: derived from `value_digest`, `value_schema`, `carriage`,
  `media_type` and `disclosure_class`; every other model refers to a StoredValue
  by this id;
- `value_digest`: of the value's canonical bytes;
- `carriage`: `value`, or `file` only for a trial case's file fixture (K-10); a
  file moving during a run is a SpooledFile (M22), never a StoredValue;
- `media_type`: present exactly for a `file`;
- `value_schema`: the stored schema of the port the value is written for — the
  port's `value_schema` for a `one` port; for a `many` port, whose value is a
  JSON array, the array schema with the port's `value_schema` as `items`
  — whatever wrote it: a flow input, a function or binding
  output, a mapped node's list, a trial case's value. A constant keeps the
  schema its agent declares, which the proof requires to be that stored
  schema (A05). The same array under a `one` port whose own schema accepts it
  is another StoredValue;
- `disclosure_class` (K-14): for a function's output, the class the execution
  actually received; for a flow input, the class its flow input port declares, assigned by the
  kernel — a caller does not declare a class;
- `size_bytes`.

The bytes of equal digest are stored once; a StoredValue is the record of those
bytes with one schema and one class, so the same bytes under another schema or
class are another StoredValue.

A port's reference to values names exactly one StoredValue, a `many` value
being one JSON array. A mapped node's value list (A13 rule 6) is one
StoredValue: the JSON array of its elements' output values in element order,
with the array schema above and the class A13 rule 6 gives it. A non-empty
one is written when it is first delivered — to a node's input or to a flow output; a list
no edge takes is never written —, never in an element's own store change,
which for an operation element is `effects'`, and named, like any value, by
the records that receive it whole; an element of a mapped node that receives
one element of it names that element instead. No record of the mapped node names a non-empty
list: its elements' NodeExecutions M23 are the durable facts it is derived
from — its identity and its class, in element order — whenever it is
delivered, after a restart too, so every delivery derives the same
StoredValue and an equal one already written is named in its place. The empty list of a mapped node over an
empty list is named, with its class, by the one NodeExecution that node
writes (A15 rule 1).

### Identity

value

### Identity evidence

Substitution: equal content with equal schema and class is the same value.
Continuity: none.

### Source of truth

The kernel's store. The class of a value is set by exactly one rule: a flow
input's value takes its flow input port's class (the kernel assigns it); a flow
constant's value takes the class the composing agent declares with it; a
function's output takes the highest class its execution received; a binding's
output takes the class the binding declares (K-14); a trial case's input value,
authored or captured, takes the class its contract input port declares, and a
trial case's expected output the highest class among that case's inputs, as a
trial execution's output does (owner, 2026-10-03, raised by State 4 round 1).

### Lifecycle candidate

None.

### Persistence candidate

Durable, bytes stored once per digest.

### Open questions

None. Values are kept as long as traces; nothing expires (K-10).

## Model M22 — SpooledFile

### Meaning

One file a node produced during one run; its bytes are held until the run ends
(K-10), its record is kept with the trace. Read by the next node that receives
it, by the owner's approval preview, by the owner inspecting its bytes — part of
the State 0 inspect action, owner only whatever the class, while its run holds
its spool (A10 rule 2) — and by capture into
a trial corpus while its run holds its spool (A15 rule 5).

Candidate fields:

- `run_id`, `producer_node_id`, `map_index`, `attempt_number`, `producer_port`:
  the attempt that produced it, the producer named by the node-addressing rule
  of Status — inside a flow node its node path and every enclosing element
  index —, so files of two attempts are two SpooledFiles;
- `list_index`: its position in the list a `many` file port produced, from 0;
  absent for a `one` port — so two files of one `many` output are two
  SpooledFiles (A03 rule 3; raised by State 5 round 9);
- `content_digest`, `size_bytes`;
- `media_type`: its port's (K-06);
- `disclosure_class`: by the rule of StoredValue (M21) — a function's output the
  highest class its execution received, a binding's output the class the binding
  declares.

A file list a mapped node produces is its elements' SpooledFiles in element
order, each keeping its own record; the reference naming the list carries the
list's class (A13 rule 6) and is derived from the elements' records like a
value list (M21).

### Identity

value

### Identity evidence

Substitution: equal facts are the same spooled file. Continuity: none; its
bytes are removed when its run's spool is emptied, the record stays.

### Source of truth

The kernel's observation while receiving the bytes.

### Lifecycle candidate

None for the record. Its bytes are removed when its run ends, or, for a
`failed` run, when the run is released (K-10).

### Persistence candidate

The record is kept with the run's trace, like every record (A01 rule 6); its
bytes are temporary — for the life of its run, and for a `failed` run until it
is released (raised by State 5 round 11).

### Open questions

None.

## Model M23 — NodeExecution

### Meaning

The trace record of one concluded attempt at one node, or of a node that was not
executed because its guards disabled it or an upstream node failed (K-09). Read by the owner
and agents reading traces, by repair (K-12) and by capture into a trial corpus.

Candidate fields:

- `run_id`, `node_id`, `map_index`, `attempt_number` — inside a flow node, the node path and one element index per mapped level outermost first, by the node-addressing rule of Status, and these together are the record's node and element;
- `executed`: the implementation or the binding, absent for `skipped_by_guard`
  and `upstream_failed`, which record a node that was not executed;
- `inputs`, `outputs`: references to StoredValues by `value_id` and to
  SpooledFiles by their facts, by port — the record holds no payload;
- `status`: `succeeded`, `contract_violation`, `sandbox_violation`, `timeout`,
  `resource_exhausted`, `crashed`, `refused_by_owner`, `operation_refused` (the
  service refused), `operation_failed`,
  `service_unreachable`, `outcome_unknown`, `skipped_by_guard` or
  `upstream_failed` — `succeeded` only after output validation;
- `failure_detail`: bounded, without secrets, when not succeeded;
- `resources_used`: for a function node;
- `started_at`, `ended_at`.

### Identity

value

### Identity evidence

Substitution: an attempt's record is issued once. Continuity: none; a further
attempt is a further record.

### Source of truth

The kernel's observation.

### Lifecycle candidate

None; immutable.

### Persistence candidate

Durable.

### Open questions

None.

## Model M24 — EffectApproval

### Meaning

The owner's decision on one effect at one node of one run, on the exact input the
owner was shown (K-08). Read by the operation invoker before the effect and by
the owner deciding.

Candidate fields:

- `approval_id`: minted at random by the kernel when the approval is requested;
- `run_id`, `node_id`, `map_index`, `binding_id` — inside a flow node, the node path and one element index per mapped level outermost first, by the node-addressing rule of Status, and these together are the record's node and element;
- `attempt_number`: the number of the attempt it was requested for — the
  element's next NodeExecution number when it was requested — so an approval
  requested after an attempt resolved `not_applied` is told apart from one
  requested before it (State 2, A10 rule 1, A11 rule 1);
- `input_digests`: the exact inputs shown;
- `request_digest`: the digest of the fully built request shown; the approval
  covers that request only (owner decision 18);
- `preview`: what the owner saw — operation, target service, the built request
  and the input values;
  agents may read approvals, and an agent receives personal-data values only as
  digest and class (K-14);
- `status`: `requested`, `approved`, `refused` or `used`;
- `requested_at`;
- `decided_by`, `decided_at`: the owner and the time of the decision, present
  exactly when the approval is no longer `requested`.

### Identity

entity

### Identity evidence

Substitution: two requests for equal inputs at different nodes or runs are
different decisions. Continuity: the same approval moves from requested to
decided to used.

### Source of truth

The owner's decision, recorded by the kernel.

### Lifecycle candidate

`requested` → `approved` | `refused`; `approved` → `used` when the effect is sent.
An approval is used at most once. It is requested when a send of its element has
no authority, and only when no approval of that element is `requested` already,
so an element has at most one `requested` approval at a time (State 2, A10 rule
2). An approved effect that was never sent, because
the service was unreachable, keeps its approval for the same input when the run is
resumed. When its run ends, an approval that is still `requested` or unused can no
longer be decided or used. No other transition exists: neither the end of a run
nor a changed request changes a status. An approved, unused approval whose
`request_digest` no longer matches the request about to be sent stays `approved`
and unused and is simply no authority for that send; the kernel then sends
under an active grant when one applies, otherwise requests a new approval
(State 2, A10 rules 1, 2 and 4).

### Persistence candidate

Durable.

### Open questions

None.

## Model M25 — StandingGrant

### Meaning

The owner's standing approval for one node of one flow version (K-08). Read by the
operation invoker instead of asking.

Candidate fields:

- `grant_id`: minted at random by the kernel when granted; at most one active
  grant exists for one node of one flow version;
- `flow_version_id`, `node_id` — inside a flow node, the operation's node path
  in that version, never an element index (Status);
- `status`: `active` or `revoked`;
- `granted_by`, `granted_at`;
- `revoked_by`, `revoked_at`: present exactly when `revoked`.

### Identity

entity

### Identity evidence

Substitution: a grant is one owner decision. Continuity: the same grant moves
from active to revoked.

### Source of truth

The owner's decision.

### Lifecycle candidate

`active` → `revoked`. A grant is given only for a node of the flow's active version
and belongs to that exact version: when another version becomes active, the grant
keeps covering the runs pinned to its version and covers no run of another
version. A grant never covers a `destructive` node. A grant for a `read` or
`draft-write` node is given like any other and is never used: those classes ask
no approval (K-08), and a resend after `not_applied` needs a fresh approval
whatever grant exists. A grant stays active when its
version becomes active again. A grant moves no run: an element already waiting for
approval keeps waiting for the owner's decision on its requested approval, and the
grant covers the sends after it (State 2, A10 rule 5, A13 rule 1). The owner may
revoke any active grant, whether or not
its version is still the active one; runs of that version then ask again. Revoking
where no grant is active is refused.

### Persistence candidate

Durable.

### Open questions

None.

## Model M26 — EffectAttempt

### Meaning

The record written before an effect is sent, so that a crash or an unclear answer
leaves a known unknown instead of a silent one (K-08). Read by the run's recovery
after restart and by the owner resolving an unknown outcome. Written for every send of
an operation whose effect class is not `read`, `draft-write` included; a `read`
send writes none, since nothing leaves the service changed (State 2, A08 rule 4,
A10 rule 6).

Candidate fields:

- `run_id`, `node_id`, `map_index`, `attempt_number` — `node_id` and
  `map_index` by the node-addressing rule of Status inside a flow node —: the attempt number counts
  every attempt at that node and element, `not_sent` ones included, so a resend is
  always a new attempt;
- `binding_id`;
- `inputs`: the element's inputs the request was built from, by reference
  as a NodeExecution names them (M23), never their payload, so a recovered
  attempt's NodeExecution names them too (State 2, A11 rule 4);
- `idempotency_key`: built from the fields the manifest names;
- `authority`: the approval or the grant it used, or for a `draft-write` send
  the flow activation under which the run started (State 2, A10 rule 6; State
  5) — except a resend after `not_applied`, which, whatever its class, records
  the fresh approval it needed. The authority is named by its identity: an
  approval or a grant by its minted id, a flow activation by its position in
  the store's order (M18), so a version activated again never makes the
  reference ambiguous;
- `status`: `in_flight`, `applied`, `not_applied`, `not_sent` or `unknown` —
  `not_sent` when the service could not be reached before anything was sent;
- `recorded_at`;
- `concluded_at`: when the attempt left `in_flight`, present exactly from then;
  the owner's later resolution of an `unknown` attempt keeps it and records no
  time of its own;
- `resolved_by`: the owner, when an `unknown` was resolved.

### Identity

entity

### Identity evidence

Substitution: two attempts with equal inputs are two sends. Continuity: the same
attempt moves from in flight to its outcome.

### Source of truth

The kernel's store.

### Lifecycle candidate

`in_flight` → `applied` | `not_applied` | `not_sent` | `unknown`; `unknown` →
`applied` | `not_applied` by the owner. A `not_sent` attempt leaves its approval
unused (M24), so a resume sends a new attempt under it. Sending again after `not_applied` is a new attempt
under a fresh approval, never under a standing approval (K-08).

### Persistence candidate

Durable.

### Open questions

None.

## Model M27 — Actor

### Meaning

Who did something (K-15). Carried by every record that names a creator, decider
or starter; read to authorize owner-only actions and to tell the owner's actions
from an agent's.

Candidate fields:

- `kind`: `owner`, `agent` or `kernel` — `kernel` for what the kernel does on its
  own (admission, activation on conforming evidence, activation of a proven
  read-only flow);
- `agent_name`: for an agent, the name its token has in the installation; names
  are unique in an installation, and a configuration repeating one is refused at
  start.

A record holds an actor only in its by-fields (`created_by`, `issued_by`,
`started_by`, `decided_by` and the others its model names). Each is the actor
of the request that performed the action the field names, except where the
kernel acts on its own — admission and its trial executions, an activation
after admission, the activation of a proven read-only flow, start-up
recovery — where it is `kernel`; an agent's explicit try records the agent in
the TrialExecution's `executed_by`. A record with no by-field
(AdmissionVerdict, NodeExecution, EffectAttempt apart from its `resolved_by`,
an EffectApproval until decided, StoredValue, SpooledFile) is the kernel's own
work, which is how K-15 tells it apart; the request that caused it is told by
the record it hangs from — the run's `started_by` and resumptions, the
approval's `decided_by`, the implementation's `submitted_by`. No actor is
inferred from an effect's authority.

### Identity

value

### Identity evidence

Substitution: equal facts name the same actor. Continuity: none within the
kernel; the installation defines the owner and the agent tokens, and `kernel` is
one fixed actor of every installation that holds no token.

### Source of truth

The installation's protected configuration for the owner and the agents; the
`kernel` actor is fixed by the kernel itself.

### Lifecycle candidate

None.

### Persistence candidate

Durable as part of the records that name it.

### Open questions

None.

## Model M28 — Installation

### Meaning

What one installation of the kernel is configured with (K-15, K-16). Read at start
and by the parts that need its facts.

Candidate fields:

- `data_directory`: where the kernel's store lives, read by the store at start;
- `manifest_location`, `manifest_revision`: where the platform manifest is read
  and the repository revision it is read at — read by every manifest reading
  (M10), so a record changes for the kernel only when the owner changes the
  configured revision;
- `service_instances`: at most one selected instance per service, by its
  manifest instance name; a service with none selected is not invocable, and
  a binding for it is refused when proposed or accepted, its ManifestOperation
  then read without instance facts (A17 rule 4, A08 rules 5 and 7);
- `service_credentials`: references to secrets, never the secrets;
- `owner_token`, `agent_tokens`: each agent token with its name and whether it
  may author;
- `mcp_listen_address`: where the one `mcp` entrance listens for the host's
  reverse proxy, read at start by the surface (A17 rule 1; owner, 2026-10-03).

### Identity

value

### Identity evidence

Substitution: equal configuration is the same installation. Continuity: the
configuration is read at start; the token list is read again whenever it has
changed, so adding or revoking a token takes effect at the agent's next request
(K-15).

### Source of truth

The host's protected configuration file.

### Lifecycle candidate

None.

### Persistence candidate

Read at start; not stored by the kernel.

### Open questions

None.

## Model M29 — Process

### Meaning

The named place of a process whose versions change (K-18). Read to find the
process's active version when its state is asked.

Candidate fields:

- `process_id`: a stable name the creating agent chooses; the first process
  version composed under a new name creates the process — there is no separate
  create action;
- `purpose`: fixed when the process is created, taken from the request that
  composes its first version, as for a flow (M12);
- `created_by`, `created_at`: the `authored_by` and `authored_at` of the
  process's first version, which creates it.

### Identity

entity

### Identity evidence

Substitution: two processes with the same purpose are still different
processes. Continuity: the process stays the same while versions are added.

### Source of truth

The kernel's store, from an agent with the author right (K-18).

### Lifecycle candidate

Created; no retirement in this kernel.

### Persistence candidate

Durable.

### Open questions

None.

## Model M30 — ProcessVersion

### Meaning

One immutable, acyclic graph of a process's steps (K-18). Read by activation and
by every process-state read of it. Composing it is refused when a step names a
flow the kernel does not hold or the steps form a cycle (State 0, primary
actions); nothing is kept then.

Candidate fields:

- `process_version_id`: derived from `process_id` and `steps`;
- `process_id`;
- `steps`: ProcessSteps (M31), a set keyed by `step_id`; their order carries no
  meaning;
- `authored_by`, `authored_at`.

### Identity

value

### Identity evidence

Substitution: equal content is the same version — composing it again returns the
existing version and its first author, as for a flow version (M13); the same
steps given in another order are equal content. Continuity:
none; a change is another version.

### Source of truth

The kernel's store, from an agent's composition.

### Lifecycle candidate

None.

### Persistence candidate

Durable.

### Open questions

None.

## Model M31 — ProcessStep

### Meaning

One step of a process version (K-18): the flows that can do it and the ports by
which its subject comes in and goes on. Read by every process-state read.

Candidate fields:

- `step_id`: unique within the version;
- `flows`: a set of one or more `flow_id`s (M12) — a step names flows, not
  versions; a run of any of them can do the step (K-18);
- `subject_port`: the name of the flow input port that carries the subject in;
- `carrying_port`: the name of the flow output port that carries the subject on
  to the next steps;
- `after`: the set of `step_id`s of the steps it follows, empty for a first
  step; these are the graph's edges, and the version is acyclic over them.

The port names are names, not ports: a step does not pin a flow version, and a
version that lacks one of them is judged when the state is read (State 2).

### Identity

value

### Identity evidence

Follows its process version.

### Source of truth

Its process version.

### Lifecycle candidate

None.

### Persistence candidate

Durable within its process version.

### Open questions

None.

## Model M32 — ProcessActivation

### Meaning

The owner's selection of one process version as the process's active version
(K-18: the owner activates every process; an agent's request is refused and
nothing is kept). Read when a process's state is asked. A process's active
version is the one recorded last (K-17), as for a flow (M18).

Candidate fields:

- `process_version_id`;
- `activated_by`, `activated_at`.

### Identity

entity

### Identity evidence

Substitution: fails — each activation is one issued selection with its own
position in the store's order, as for FlowActivation (M18). Continuity:
trivial; it is issued once and never changed. Switching back is another
activation.

### Source of truth

The kernel's store, on the owner's request.

### Lifecycle candidate

None.

### Persistence candidate

Durable.

### Open questions

None.

## Model M33 — ProcessState

### Meaning

The answer to "where is this subject in this process" (K-18), derived from the
kernel's own records alone: the active process version, the flows with their
versions and activations, the stored values and the runs. The same records give
the same answer. Read by the owner and by agents; it grants nothing and starts
nothing.

The subject is identified by the digest of its content: the `value_digest` of a
StoredValue (M21), not its `value_id`, so equal content passed to two runs is
one subject whatever schema or class each run gave it (owner, 2026-12-09). The
request names the subject by that digest, since an agent holds a personal
value only as its digest and class (State 0, primary actions; State 2, A07
rule 4). The subject's class in the
answer is the highest class among all StoredValues of that digest the kernel
holds, as K-14 takes the highest class that reached a value; it does not
depend on which of them the request names.

Candidate fields:

- `process_version_id`: the active version the state was read on;
- `subject`: the value digest, and its class;
- `steps`: for each step of the version, one of
  - `done`, with the runs (M19) that did it;
  - `ready`, with each of its flows whose active version has both the step's
    ports, that version and its highest effect class from its activation
    (M18);
  - `waiting`, with why: a run of the step waits (its run and its WaitingPoints,
    M20); no flow of the step has an active version; every active version of
    its flows lacks its subject or carrying port; or the version a run
    executed lacks one of them — the last as the owner decided on 2026-12-09
    (State 0 round-25, T17);
  - `not_reached`: a step it follows is not done.

Which runs count, in which order, and which of these four a step takes are the
rules of State 2.

### Identity

value

### Identity evidence

Substitution: two answers with equal facts are the same answer, whatever
records changed between them; reading the same records gives the same answer.
Continuity: none.

### Source of truth

Computed by the kernel.

### Lifecycle candidate

None.

### Persistence candidate

Not persisted; computed on demand — the kernel stores nothing about a run for a
process (K-18).

### Open questions

None.

## Model M34 — LabelSet

### Meaning

The free labels of one flow or one function slot, set as a whole (K-19). Read
by listing flows and slots, which filters by one label. A label belongs to the
flow or the slot, not to a version; the kernel compares labels as text and
gives them no meaning.

Candidate fields:

- `target`: a flow (M12) by its `flow_id` or a slot (M02) by its `slot_id`,
  with which of the two it is — a flow and a slot may have the same name and
  are still two targets;
- `labels`: the whole set; an empty set removes every label;
- `set_by`, `set_at`: the owner or an agent with the author right.

The current labels of a target are those of its LabelSet recorded last
(K-17), and none before its first. A request whose set equals the current one
records nothing, so an empty set for a target without labels records nothing.
`set_by` is the principal (M27) who asked and `set_at` the instant it was
recorded.

### Identity

entity

### Identity evidence

Substitution: fails — each change of a target's labels is one issued record
with its own position in the store's order, as an activation is (M18).
Continuity: trivial; it is issued once and never changed.

### Source of truth

The kernel's store, on the request of the owner or of an agent with the author
right.

### Lifecycle candidate

None; a new set is a new record.

### Persistence candidate

Durable.

### Open questions

None.

## Open questions

None for State 1. Value retention was settled by the owner on 2026-09-29 (K-10).

### Carried to later states

Questions the reviews of State 1 raised that change no model fact, identity or
lifecycle; they belong to the state named and must be closed there:

- State 2: the order that makes "the first failing case" of an admission and "the
  first failure" of a proof deterministic — closed by A04 and A05.
- State 2: how several enabled edges delivering to one `many` input combine —
  closed by A05 (they are refused).
- State 2: what "manifest mismatch" is when a binding is proposed and invoked —
  closed by A08.
- State 2: what the trace records for a node whose unknown outcome the owner
  resolved, and how the run continues from it — closed by A11.
- State 2: whether bounds above the release ceilings are clamped or refused
  when a contract is authored — closed by A02 (refused).
- State 2: whether a flow version whose proof failed because a binding was not
  yet accepted can be proven again later — closed by A05 (yes).
- State 2: how NodeExecution and EffectAttempt attempt numbers relate for one
  operation node — closed by A11.
- State 2: the identity of an Activation record activated again; whether
  resubmitting an equal contract or implementation changes the current one —
  closed by A01 and A04.
- State 2: whether every flow output must be produced under every guard outcome
  — closed by A05 and A13 (no; it is reported `skipped_by_guard`).
- State 2: how transport outcomes (HTTP status, timeout, malformed response,
  validation failure) map to NodeExecution statuses — closed by A09.
- State 6: canonical bytes of a value for its digest; the supported JSON Schema
  subset; the path syntax, order and null handling of idempotency-key fields.

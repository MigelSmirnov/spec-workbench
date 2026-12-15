# State 2 — Cabinet Kernel flow proof, activation and disclosure rules

Draft of 2026-09-30. Rules for proving and activating flow versions and for
disclosure classes (K-06, K-07, K-08, K-14). Reuses cabinet-flow decisions 03, 04 and 11
where they still hold; semantic terms and relations are gone (K-06).

## Accepted decision A05 — a proof checks one fixed sequence and reports the first failure

Reuses cabinet-flow decision 04, narrowed to schema-proven edges and to the first failure
that M17 returns. Closes the State 1 questions of the proof order, of several
edges into one input, of flow outputs under guards, and of proving again later.

### Normative rules

1. A proof checks one flow version in this order of phases, and within a phase in
   the order named; the first check that fails is the result, with its phase, its
   node or edge and its reason:
   1. nodes, by `node_id`: a function node names an existing contract version; an
      operation node names a binding in status `accepted`; a flow node's named
      version is proven (A26 rule 2), and the version's executing nodes stay
      within `flow_expanded_nodes_max` (A26 rule 6);
   2. constants, by (`to_node`, `to_port`): the port exists and is an input port
      of a node — never a flow output — of `value` carriage, the constant's
      declared schema is the port's stored schema (M21) — its value already
      fits that declared schema, composition refused it otherwise (rule 7), so
      it then fits the port;
   3. edges, by (`to_node`, `to_port`, `from_node`, `from_port`): the source
      exists as an output of a node or an input of the flow, then the target as an
      input of a node or an output of the flow — a port of the other direction does
      not count; both carry the same schema, the same carriage and,
      for files, the same media type (K-06) — cardinality is phase 5's; a flow
      input or output is `value` carriage;
   4. guards, by the same edge order: the guard port is a `one` output of the
      edge's source node, which is not mapped, its schema is a closed set, the
      guard value is a member;
   5. cardinality and maps, by the edge order: a `one` output feeds a `one`
      input; a `many` output feeds a `many` input, or a `one` input that is one of its
      node's `map_over` ports; a `one` output never feeds a `many` input. Every
      output of a mapped node is `many` for its consumers. Every `map_over` port
      of a node is one of its `one` input ports and is fed that way, no other
      input is, and the node has no `many` output: a mapped list is never a list
      of lists (K-20; A26 rule 4 for a mapped flow node);
   6. fan-in, by (`to_node`, `to_port`): every input port of every node, and every
      flow output, has at least one source; a port with a constant has no other
      constant and no edge; and no two edges that can both deliver (rule 3) end at
      the same port, whatever its cardinality;
   7. cycles: the graph of nodes and every edge, guarded or not, is acyclic;
   8. disclosure, for every edge or constant ending at a node's input port,
      taken together by (`to_node`, `to_port`) — a port with a constant has no
      edge (phase 6) — and edges into one port by (`from_node`, `from_port`): the class that can reach the source (A07) does not exceed the
      class that input accepts. An edge ending at a flow output is not checked: a
      flow output carries no class and its value keeps the class it arrived with
      (M01);
   9. reach: at least one output of every function node reaches, through edges
      and nodes, a flow output or an operation node, so no function runs for
      nothing; its other outputs may go unused. An output used as the guard port
      of an edge reaches wherever that edge's target reaches.
2. All orders compare identifiers as strings by Unicode code point. A flow input
   or flow output endpoint has the empty string as its node, so it orders before
   every node. Within one item, the conditions are checked in the order the phase
   lists them, and the first that fails is the reason. A check that fails at
   several items names the first of them in that check's own order; a check
   whose items have no order of their own names the smallest identifier by
   code point — for cycles (phase 7) the smallest `node_id` on any cycle, for
   reach (phase 9) the smallest `node_id` of a function node none of whose
   outputs reaches, for repeated names at composition (rule 7) the smallest
   repeated name. "The same schema" means
   equal canonical JSON (State 1); two schemas that accept the same values but
   are written differently are different.
3. Two edges into one port can both deliver unless both are guarded on the same
   guard port of the same source node with different guard values. Several edges
   into one `many` input are therefore refused like any other: the kernel does not
   concatenate lists.
4. A flow output that a guard can leave unproduced is allowed. Such an output is
   reported by the run as `skipped_by_guard` instead of a value (A13).
5. `highest_effect_class` is the highest effect class among the version's
   operation nodes, those inside its flow nodes included (A26), in the order of
   M10, and `read` when it has none.
6. A proof is computed on demand and not stored (M17). The same flow version gives
   the same result as long as the bindings it names keep their status — the
   proof reads no manifest; a changed manifest entry stops a send (A08 rule 6),
   not a proof; a version whose
   proof failed because a binding was still `proposed` is proven again, with no
   new version, after the owner accepts that binding.
7. State 0's "kept either way" is about the proof: a version is kept whether or
   not it is proven. A malformed request is not a version. Composition refuses, before anything is kept, a flow version a node id of
   which is the empty string (reserved for the flow's own endpoints, rule 2),
   whose node ids repeat, whose flow input or output port names repeat within a direction, or
   which declares a flow input or output of `file` carriage (M13), a flow input
   without a class, or a flow output with one (M01), or a constant whose value
   does not fit the schema declared with it (M16), or a flow node naming a flow
   version the kernel does not hold (M14, A26 rule 2) — the first of these, in
   this order, is named; a kept constant is therefore always a validated
   StoredValue (M21);
   the proof never sees such a version. Every other structural fault is a proof
   failure (rule 1). Composition keeps any other flow version
   whether or not it is proven. Activation
   proves it again (A06); a run proves nothing, it runs only an active version.

### Formal invariants

```text
A05-1: proof = first_failure(phases[1..9], fixed_order) OR proven

A05-2: order(identifiers) = unicode_codepoint_order

A05-3: can_both_deliver(e1, e2) <-> NOT (guarded_same_port(e1, e2) AND e1.guard_value != e2.guard_value)

A05-4: for_all port: count(can_both_deliver edges into port) <= 1

A05-5: highest_effect_class = max(operation_nodes.effect_class) OR read

A05-6: proof(version) recomputed_on_demand   (not persisted)
```

### Required tests

1. A05-1: A flow with a cycle and an edge between different schemas fails in phase 3 at
   that edge, not at the cycle.
   [witness: verification:kernel_a05_first_failure_by_phase_order]
2. A05-1, A05-2: Two failing edges report the one first in edge order, every time.
   [witness: verification:kernel_a05_first_failure_in_edge_order]
3. A05-4: Two unguarded edges into one `many` input are refused in phase 6.
   [witness: verification:kernel_a05_fan_in_one_delivering_edge_per_port]
4. A05-3, A05-4: Two edges guarded on the same port with values `new` and `duplicate` into one
   input are proven.
   [witness: verification:kernel_a05_exclusive_guards_share_input_port]
5. A05-6: A version refused because its binding is `proposed` is proven after the owner
   accepts the binding, with the same `flow_version_id`.
   [witness: verification:kernel_a05_proof_recomputed_on_demand]
6. A function node whose output reaches nothing is refused in phase 9.
7. A constant whose value does not fit the schema declared with it is refused
   at composition and records nothing; one whose declared schema differs from
   its port's stored schema is kept and fails in phase 2.
8. A05-1, A05-2: An edge into node `Z` and an edge into node `a`, each between different
   schemas, fail in phase 3 at the edge into `Z`; with a third such edge into a
   flow output added, the proof fails at that edge instead.
   [witness: verification:kernel_a05_codepoint_identifier_order]
9. A05-5: A proven version with no operation node has `highest_effect_class` `read`;
   one with a `read` and a `draft-write` operation node has `draft-write`.
   [witness: verification:kernel_a05_highest_effect_class_max_or_read]
10. A05-3, A05-4: Two edges guarded on the same port with the same value into one input are
    refused in phase 6.
    [witness: verification:kernel_a05_same_guard_value_edges_refused]

### Consequence

The agent always gets the same single answer to "why is this flow not proven",
and fixes one thing at a time.

## Accepted decision A06 — the owner activates every flow that changes anything

Reuses cabinet-flow decision 11, without the generated owner statement: the owner's
approvals carry the exact input instead (K-08).

### Normative rules

1. Activating a flow version proves it again first; an unproven version is
   refused with its proof failure.
2. A proven version whose highest effect class is `read` is activated by the
   kernel as soon as the owner or an agent asks; the activation names the kernel
   as its actor (K-15).
3. Any other proven version is activated only when the owner asks. An agent asking
   to activate it is refused, and nothing is kept for the owner.
4. The checks run in this order: rule 1; an agent asking for a version above
   `read` is refused under rule 3, even when that version is already active
   (State 0); then activating the version that is already active returns the
   active activation and records nothing; then rules 2 and 3 record the
   activation. Activating any other version records a FlowActivation
   M18 that replaces the previous one at once; runs already started keep their
   pinned version (A12).
5. A new flow version inherits nothing: no activation, approval or standing grant
   of an earlier version, however small the difference.

### Formal invariants

```text
flow_activation -> proven(flow_version) at activation
highest_effect_class = read  -> activated_by = kernel
highest_effect_class > read  -> activated_by = owner
agent_asks(effectful) -> refused AND nothing_kept
new_flow_version -/> inherits(activation | grant | approval)
```

### Required tests

1. A proven read-only flow asked for by an agent is active at once and records the
   kernel as actor.
   [witness: verification:kernel_a06_read_only_flow_activated_by_kernel]
2. Adding one `draft-write` node produces a version an agent cannot activate —
   the refusal keeps nothing for the owner — and the owner can.
   [witness: verification:kernel_a06_effectful_flow_owner_only_activation]
3. Activating the active version again records nothing.
4. A run started before a new activation finishes on its pinned version.
5. Activating a version whose proof failed because its binding was `proposed`
   is refused with that proof failure; after the owner accepts the binding, the
   owner activating the same version succeeds with no new version.
   [witness: verification:kernel_a06_activation_proves_version_again]
6. A new version of an owner-activated flow with a `state-transition` node,
   differing only in one constant, is not active, and no approval or standing
   grant of the earlier version applies to it.
   [witness: verification:kernel_a06_new_version_inherits_nothing]

### Consequence

Reading and computing cost the owner nothing; the moment a flow can change
something, the owner has chosen to let it.

## Accepted decision A07 — a disclosure class only rises, and agents see personal data as digests

Reuses cabinet-flow decision 03, narrowed by K-14: one class for every agent instead of
per-agent ceilings.

### Normative rules

1. Classes are ordered `open < business_confidential < personal_data`.
2. At proof time the class that can reach a node's output is: for an operation
   node, the class its binding declares for that output; for a function node, the
   highest class that can reach any of its inputs, `open` when it has none; for a
   flow input, the class its port declares; for a constant, the class the
   composing agent declared with it.
3. At run time a value's class is set by the one rule of M21: a flow input takes
   its port's class, a constant its declared class, a function output the highest
   class its execution actually received, a binding output the class the binding
   declares, a trial case's input its contract input port's class and its
   expected output the highest class of the case's inputs. No function, edge or flow construct lowers a class.
   A binding output is not carried from the operation's inputs: it takes the
   class the binding declares, which the owner accepted with the binding (A08),
   whatever its inputs' classes, at proof time and at run time. A mapped
   operation over an empty list executes nothing, so its empty output lists
   take their class by A13 rule 6, not from the binding.
4. An agent never receives a `personal_data` value: wherever the surface would
   return one to an agent — run inputs and outputs, trial cases and executions,
   approval previews, trace records — it returns only the value's digest and class
   (K-14), and no `value_id`. The same holds for a `personal_data` file: an agent
   gets its digest and class, and not its size, media type or spool facts. An
   approval preview's built request carries input values inside its path,
   query, headers and body, so an agent gets no built request for a preview
   any of whose inputs is `personal_data` — only the request's digest. The
   owner receives every value.
5. The class of an execution is the highest class among the values and files its
   NodeExecution or TrialExecution names as inputs — a file list counting with
   the class its reference carries, even when empty (A13 rule 6) — and for an operation also
   among its outputs; it is computed from those records, not stored. A
   `failure_detail` whose class is above `open` — the execution's class, raised
   for an operation's detail by the classes its binding declares for its outputs
   (A09 rule 7) — is returned to an agent only as its length and that class.

### Formal invariants

```text
class(function_output) = max(class(received_inputs)) OR open
proof_edge_valid -> reach_class(source) <= accepts(target_input)
value_to_agent AND class = personal_data -> (digest, class) only
lowers_class(function | edge | flow construct) -> never
class(binding_output) = declared_class(binding)
```

### Required tests

1. A function that receives a `personal_data` value and returns an integer yields
   an output of class `personal_data`.
   [witness: verification:kernel_a07_function_output_takes_max_input_class]
2. A path from a personal-data read through two functions into an input accepting
   `business_confidential` is refused by the proof.
   [witness: verification:kernel_a07_proof_refuses_class_above_accepted]
3. An agent reading a run whose personal-data read reaches a flow output through
   two functions receives digests and classes for the personal-data values and
   content for the rest; the owner receives all content.
   [witness: verification:kernel_a07_agent_gets_personal_data_as_digest]
4. An agent reading the approval preview of such a node receives no personal-data
   value.
   [witness: verification:kernel_a07_preview_hides_personal_data_from_agent]
5. A function node with no inputs yields an output of class `open`, at proof
   time and at run time.
   [witness: verification:kernel_a07_inputless_function_output_open]

### Consequence

Client data cannot leave through a chain of innocent-looking functions, and no
agent ever holds it.

## Accepted decision A26 — a flow node is its version's graph in its place

New (K-21, 2026-12-09). A flow node names another flow's version and stands
for that version's graph: the parent is proven and run as if that graph were
written in the node's place. Function and operation nodes remain the only nodes
that execute (K-02).

### Normative rules

1. A flow node's input ports are the named version's flow inputs and its output
   ports that version's flow outputs, by name; edges and constants reach them as
   they reach any node's ports (A05 phases 2–6). The named version need not be
   active, and nothing recorded later — a new version or activation of its
   flow — changes the parent, which names it by `flow_version_id` (M13).
2. A flow node names a version the kernel already holds: composition refuses
   one naming any other (A05 rule 7), so no chain of flow nodes returns to a
   version that contains it (M14). The proof checks a flow node in phase 1:
   the named version is proven. When its own proof fails, the parent fails at
   that node with the inner failure, the node path to the failing node or edge
   prefixed by the flow node's `node_id` (M14). A proven version is proven
   again for the parent only as rules 3–6 say; its inside is not checked
   twice.
3. At a flow node's input port, the class that port accepts is the class the
   named version declares for that flow input (A05 phase 8). A value reaching
   it keeps the class it arrived with — the kernel assigns a flow input's
   class only to a value a caller gives a run (A12 rule 3) — so a version
   proven at its declared classes stays proven for every lower class that
   reaches it. A flow node's output carries the class its inner value arrived
   with (M01).
4. A flow node may be mapped (M14). The proof then refuses it in phase 5 when
   the named version has a `many` flow output or a flow output a guard can
   leave unproduced (A05 rule 4): each element yields one value on every
   output, and a mapped list is never a list of lists.
5. Reach (A05 phase 9) holds a flow node whose named version has no operation
   node, inside its flow nodes too, as it holds a function node: at least one
   of its outputs reaches a flow output or an operation node.
6. A version's executing nodes, counted through its flow nodes at every depth
   and once per occurrence, are at most `flow_expanded_nodes_max` (A20). Phase
   1 takes the nodes in `node_id` order, each node's own check first; it then
   adds the node's count — 1 for a function or operation node, the count of
   its proven version for a flow node — and fails at the first node, of any
   kind, after which the running count exceeds the ceiling. A proven version's
   own count is within the ceiling, so the count is finite and each version
   is counted once per occurrence, never expanded twice.
7. A run executes the graph a flow node stands for. Each node inside is a node
   of the run, named by its node path (State 1): it becomes ready, is selected,
   executes, waits, is skipped or fails as A13 says, its inputs coming from the
   flow node's inputs through the named version's edges and constants, and the
   flow node's outputs taking its version's flow outputs as they are produced.
   The next node (A13 rule 2) is the ready node with the smallest node path,
   compared node id by node id by code point, a shorter path before a longer
   one it begins. Only an unmapped flow node is open this way.
8. A mapped flow node runs its graph once per element, each element's nodes
   named by the node path and the element index for the flow node's level
   (State 1). Once selected, it takes its elements in list order as A13 rule 2
   takes a mapped node's, running each element's nodes, by node path, until
   none of them can run, before the next element. Its outputs exist only once every element concluded (A13 rule
   2): an element concluded when every node inside it concluded; it succeeded
   when every node inside succeeded or was `skipped_by_guard` and every flow
   output of the version was produced. Its lists, classes, ceilings and the
   empty and unequal cases are A13 rules 6 and 10's; over empty lists or over
   lists of unequal length it writes the one record M14 names and nothing
   inside it runs.
9. A run's start check that every function node's contract version has a
   current activation, and its pins (A12 rules 1–2), cover the function nodes
   inside its flow nodes, each by its node path.
10. Approvals, standing grants and effect attempts of an operation inside a
    flow node name its node path (State 1). A standing grant names one
    operation node by its path in the grant's flow version, never a flow node;
    a grant on a node of the named version itself does not cover that node
    inside a parent, which is another node of another version (A06 rule 5).
11. A version's `highest_effect_class` (A05 rule 5) counts the operations
    inside its flow nodes, so a parent with an effectful node inside is
    activated only by the owner (A06), whatever the named version's own
    activation.

### Formal invariants

```text
A26-1: compose(parent) refused <- flow_node names NOT held(version)
       proof(parent) fails_at flow_node <- NOT proven(version)

A26-2: accepted_class(flow_node.input p) = declared_class(version.flow_input p)
       AND class(value) unchanged at flow_node boundary

A26-3: mapped(flow_node) -> NOT has_many_output(version) AND NOT can_skip_output(version)

A26-4: executing_nodes(expand(version)) <= flow_expanded_nodes_max

A26-5: highest_effect_class(parent) >= highest_effect_class(version named by any flow node)

A26-6: next_node = min(node_path, ready_nodes)   (code point per node id, prefix first)

A26-7: grant.target IS operation_node AND grant.node_path IN grant.flow_version
```

### Required tests

1. A26-1: A parent naming a version whose proof fails at an edge fails at its
   flow node with that edge's failure under the flow node's path; after that
   version is replaced by a proven one under a new id and the parent composed
   again, the parent is proven. A parent naming a `flow_version_id` the kernel
   does not hold is refused at composition and nothing is kept.
   [witness: verification:kernel_a26_named_version_proven_or_parent_fails]
2. A26-2: A flow node whose version declares a `business_confidential` flow
   input refuses, in phase 8, an edge that can carry `personal_data`, and
   accepts one that carries `open`; the inner function's output in a run then
   has class `open`.
   [witness: verification:kernel_a26_boundary_class_is_declared_class]
3. A26-3: A mapped flow node whose version has a guarded flow output is
   refused in phase 5, and so is one whose version has a `many` flow output;
   with every output `one` and always produced it is proven, and a run over
   `[1,2,3]` yields three-element lists in element order.
   [witness: verification:kernel_a26_mapped_flow_node_one_value_per_output]
4. A26-4: A flat version of exactly `flow_expanded_nodes_max` function nodes
   is proven and one of one more fails in phase 1 at its last node by
   `node_id`; a version naming the same inner version of 2048 nodes at two
   flow nodes is proven, counting both occurrences, and adding one function
   node whose `node_id` orders after both fails at that node.
   [witness: verification:kernel_a26_expanded_nodes_within_ceiling]
5. A26-5, A26-7: A parent whose flow node's version holds a
   `state-transition` operation has `highest_effect_class`
   `state-transition`, cannot be activated by an agent, and after the owner grants that operation by its node path in
   the parent, a run sends without asking; a grant on the same node of the
   named version alone does not apply.
   [witness: verification:kernel_a26_inner_effect_and_grant_by_path]
6. A26-6: Two ready nodes inside a flow node `f` and a ready node `g` run as
   `f/a`, `f/b`, then `g`; a ready node `e` runs before `f/a`, and a ready
   node `fa` after `f/b`, a path running before a longer one it begins. The trace names the inner ones by their paths and pins
   their implementations by path. A flow node `m` mapped over `[x,y]` with
   inner nodes `a` and `b` runs `m/a` and `m/b` of element 0 before those of
   element 1, and two of its elements waiting on `service_unreachable` are
   sent again by a resume in element order (A14 rule 2).
   [witness: verification:kernel_a26_node_path_order]
7. A26-1: A new activation of the named version's flow, after the parent was
   activated, leaves the parent's runs executing the version it names.
   [witness: verification:kernel_a26_parent_keeps_named_version]
8. A26-1: An edge guarded on a flow node's output is refused in phase 4 at
   that edge, by the phase's first condition — with the named graph in the
   flow node's place, the guard port is not an output of the edge's source
   node — when the named version feeds the edge's data output and its guard
   output from two different nodes, or feeds the guard output through a
   guarded edge, which can leave it unproduced. When one node of the version
   feeds both, the guard output through an unguarded edge, the parent is
   proven, and a run delivers the edge exactly when that node's guard value
   equals the edge's, whether or not another edge leaves by the guard output.
   [witness: verification:kernel_a26_guard_on_flow_output_one_producer]

### Consequence

A flow composed once is reused as one node wherever it fits, and everything
the kernel guarantees about a flow — proof, classes, approvals, trace — holds
inside it as if it had been written out.

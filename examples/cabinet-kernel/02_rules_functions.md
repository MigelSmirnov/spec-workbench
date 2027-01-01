# State 2 — Cabinet Kernel function, sandbox and admission rules

Draft of 2026-09-30. Rules for slots, contracts, implementations, the sandbox,
trial corpora, admission and activation (K-02, K-04, K-05, K-12). Where a text of
`examples/cabinet-flow` State 2 still holds it is reused and named; everything
the kernel removed (vocabulary, delegations, withdrawal, copying of cases,
per-reader ceilings) is left out.

## Accepted decision A01 — identity is computed by the kernel; an equal submission changes nothing

Reuses cabinet-flow decision 05, narrowed to the records this kernel keeps.

### Normative rules

1. `contract_version_id` M03, `implementation_id` M05, `trial_case_id` M06,
   `flow_version_id` M13 and `value_id` M21 are computed by the kernel from the
   facts State 1 names for each, as the SHA-256 of their canonical JSON — RFC 8785
   (JCS), which fixes number formatting, string escaping and key order; a value
   JCS cannot represent (a non-finite number, a duplicate key), or nested deeper
   than `json_depth_max` (A20 rule 1), is refused where it enters, and no
   Unicode normalization is applied. Lists
   whose order carries no meaning are sorted before hashing — ports by
   (`direction`, `name`), nodes by `node_id`, edges in the edge order of A05,
   constants by (`to_node`, `to_port`) — so the same content in another order has
   the same identity; list values themselves keep their order. A request that
   supplies one of these identities is refused.
2. `trial_execution_id` M07, `binding_id` M11, `run_id` M19, `approval_id` M24 and
   `grant_id` M25 are minted at random by the kernel; one that already exists is
   minted again. A caller never supplies one
   to create a record; it supplies one only to name an existing record.
3. Activation M09 and FlowActivation M18 records are identified by their position
   in the store's one order of records (K-17); a later activation of the same
   implementation or flow version, after another was active, is a new record,
   never the old one again; asking for the one already active records nothing
   (A04 rules 4 and 5, A06 rule 4).
4. Submitting content whose computed identity already exists returns the existing
   record unchanged: its first author and time stay, nothing new is recorded for
   it, and it does not become "the one issued last". In particular an equal
   contract version does not become its slot's current contract version again.
   What an equal implementation submission still does is fixed by A04 rule 2.
5. The purpose of a slot or a flow is taken only from the request that creates it.
   A later request that names an existing slot or flow with a different purpose is
   refused; one with the same purpose, or none, is accepted. A request that
   would create a slot or a flow without a purpose is refused. This check comes
   first among the operation's own checks, after the checks every request
   passes (A16 rule 1: size, token, depth, schema, actor).
6. No issued contract version, implementation, trial case, flow version, value,
   verdict, activation or trace record is edited or deleted by any operation.

### Formal invariants

```text
identity(content_record) = sha256(canonical_json(meaning_facts(record)))
caller_supplied(content_identity) -> refused
exists(identity(submitted)) -> return existing AND record_nothing_for_it
activation_record_identity = store_order_position
purpose(slot | flow) fixed_at_creation
```

### Required tests

1. The same implementation code submitted by two agents at different times is one
   implementation with the first submitter recorded.
   [witness: verification:kernel_a01_equal_submission_returns_existing]
2. A request carrying its own `contract_version_id` is refused.
   [witness: verification:kernel_a01_caller_supplied_identity_refused]
3. Re-issuing an older, equal contract version returns it and leaves the slot's
   current contract version unchanged.
   [witness: verification:kernel_a01_equal_contract_not_made_current]
4. Two contract versions differing only in one resource bound have different
   identities.
   [witness: verification:kernel_a01_identity_covers_resource_bounds]
5. A request naming an existing slot with a different purpose is refused.
   [witness: verification:kernel_a01_slot_purpose_fixed_at_creation]
6. The same contract version submitted with its ports in another order has the
   same `contract_version_id`, and that identity equals the SHA-256 of the
   RFC 8785 canonical JSON of its facts.
   [witness: verification:kernel_a01_identity_is_sha256_of_jcs_sorted]
7. A request naming an existing flow with a different purpose is refused; one
   with the same purpose, or none, is accepted.
   [witness: verification:kernel_a01_flow_purpose_fixed_at_creation]
8. Submitting admitted implementations i1, then i2, of one contract version and
   then rolling back to i1 records three Activation records in store order, the
   third a new record, not the first again; rolling back to i1 once more records
   nothing.
   [witness: verification:kernel_a01_activation_identity_is_store_position]
9. Every JSON text the kernel canonicalises gives canonical bytes that
   canonicalise again to themselves, a number outside ±(2^53 − 1) written in
   exponent form (`1.801439850948199e+16`) included; an integer spelling that an
   IEEE double neither holds exactly nor writes as its shortest round-trip form
   (`18014398509481991`) is refused, and one it holds exactly
   (`1152921504606846976`) is still accepted.
   [witness: verification:kernel_a01_canonical_bytes_are_a_fixed_point]
10. For each nonzero IEEE double below one in magnitude, the RFC 8785
   canonical spelling parses back to the same double, preserving its sign
   and magnitude. All input spellings of that double give the same bytes,
   regardless of trailing fractional zeros or exponent notation. Either
   signed zero is written `0`. The spellings
   `0.980`, `9.8e-1` and `98e-2` all give `0.98`, which canonicalises again
   to itself and differs from `9.8`. The numbers `0.05`, `-0.05` and `0.001`
   keep their leading fractional zeros. At the RFC 8785 Appendix B boundary,
   `9.999999999999997e-07` gives `9.999999999999997e-7` and `1e-06` gives
   `0.000001`.
   [witness: verification:kernel_a01_canonical_numbers_below_one]

### Consequence

"Which code ran" and "which flow ran" each have one answer that no caller can
assert, and repeating a request is always safe.

## Accepted decision A02 — a contract version is valid only within the release ceilings

Closes the State 1 question whether bounds above the ceilings are clamped or
refused.

### Normative rules

1. A contract version is issued only when: every port name is unique within its
   direction; every input port declares a disclosure class and no output port
   declares one (M01); a `file` port declares exactly one media type and a `value`
   port none; every `value_schema` is within the supported schema subset (State 6),
   whose count bounds — `minItems`, `maxItems`, `minLength`, `maxLength` — are
   whole numbers, `1.0` being the same bound as `1` (owner, 2026-12-07);
   there is at least one output port; and every field of ResourceBounds M04 is a
   positive integer not above the release ceiling of the same name (A20). When
   several conditions fail, the first in this list is named.
2. A bound above its ceiling is refused, never clamped. The refusal names the
   field and the ceiling. A bound omitted by the author is refused as well: the
   kernel supplies no default, because a default is a value nobody chose.
3. The first contract version of a new slot name creates the slot (M02) and
   requires a purpose. Only an agent with the author right issues contract
   versions.

### Formal invariants

```text
issued(contract) -> for_all bound: 0 < bound <= ceiling(bound.name)
bound > ceiling -> refused   (never clamped)
bound absent -> refused
issued(contract) -> outputs != empty AND unique_port_names AND classes_on_inputs_only
```

### Required tests

1. Every bound exactly at its ceiling is accepted; one unit over is refused with
   the field named.
   [witness: verification:kernel_a02_bound_at_ceiling_ok_over_refused]
2. A contract without `memory_bytes` is refused.
   [witness: verification:kernel_a02_absent_bound_refused]
3. A contract whose output port declares a disclosure class is refused.
   [witness: verification:kernel_a02_output_disclosure_class_refused]
4. A `file` port without a media type, and a `value` port with one, are refused.
5. A contract with any bound set to 0 is refused.
   [witness: verification:kernel_a02_zero_bound_refused]
6. A contract with no output port is refused.
   [witness: verification:kernel_a02_no_output_port_refused]
7. A contract with two input ports of the same name is refused.
   [witness: verification:kernel_a02_port_names_unique_per_direction]
8. For each count bound — `minLength`, `maxLength`, `minItems` and `maxItems`
   — on an input port, a contract giving it as `1` and one giving it as `1.0`
   are issued and judge alike: a trial input at the bound is accepted and
   executes, one outside it is refused. Given as `1.5` the bound is refused
   and nothing is recorded.
   [witness: verification:kernel_a02_contract_schema_count_bound]
9. Contracts whose port schemas use the supported subset — nested `properties`,
   `items`, `enum`, `const` and the scalar bounds — are issued; a schema that is
   not a JSON object, uses a keyword outside the subset or gives a keyword a
   value of the wrong form is refused.
   [witness: verification:kernel_a02_contract_supported_schema_subset]
10. At a run's start an input that fits its port's supported schema is
    accepted, and one that does not fit it is refused.
    [witness: verification:kernel_a02_run_supported_schema_subset]

### Consequence

What a function may consume is stated by its author and checked once; the sandbox
never has to guess a limit or silently lower one.

## Accepted decision A03 — every function execution runs isolated, bounded and without a clock

Reuses cabinet-flow decisions 06 and 34, narrowed: one isolation mechanism, Python only,
and no detection promises the runtime cannot keep.

### Normative rules

1. Every function execution, in trial and in a run alike, runs in a fresh
   isolated environment created by the sandbox: Linux `bubblewrap` with new user,
   PID, IPC, UTS and network namespaces, no network interface but the namespace's own loopback — up, as bubblewrap leaves it in a new network namespace, and reaching nothing outside the execution, so K-02's "no network" holds; this is a property of how the kernel starts bubblewrap, which the kernel does not inspect or verify at run time — the start check (rule 8) asks only that a probe execution succeeds — an environment
   holding only `PYTHONHASHSEED=0` (rule 2), a read-only runtime, and one private exchange directory in which every file the code writes is
   bounded by `sandbox_scratch_bytes_max` (rule 5). No host directory is mounted except the read-only
   runtime and that exchange directory. There is no in-process or fast path.
   The environment runs in a session and a process group of its own, made inside
   its PID namespace, so a signal the code sends, to its own process group
   included, reaches no process outside the environment: neither the kernel
   process nor the bubblewrap process whose exit confirms the cleanup of rule 7
   (owner's review of the operator probes of 2026-12-15; 60_contracts.md decision 95).
2. The runtime is one Python interpreter with its standard library and nothing
   else, fixed by the kernel release (State 0 questions 4 and 17: photo processing
   is the agent's own work outside the kernel), started with a fixed
   hash seed (`PYTHONHASHSEED=0`) so that set and dict ordering repeats. Adding a
   library is a new kernel release.
3. An implementation is a Python module that defines a top-level function `run`
   taking one argument, a dict with one entry per input port, and returning a dict
   with exactly one entry per output port. It is loaded under the one fixed name
   `cabinet_sandbox_code`, which no module of the standard library has, and the
   runner enters it in `sys.modules` under that name before its body runs and does
   not remove it, so code that looks its own module up by name (`dataclasses` under
   postponed annotations, `typing.get_type_hints`) behaves as it does under an
   import; the runner calls `run` on the module object it loaded. A `value` port carries the JSON value
   decoded to Python (`dict`, `list`, `str`, `int`, `float`, `bool`, `None`); a
   `file` port carries `bytes`, and a `many` port a Python `list` of its element
   type — of `bytes` for a `many` file port, each element validated like a single
   one. A mapped node (M14) calls `run` once per element
   with that element in place of the mapped port's list.
4. Before loading the module, the in-sandbox runner replaces every clock and
   randomness entry point of the standard library (`time`, `datetime` current-time
   functions, `os.urandom`, `random` seeding, `secrets`) with one that raises, and
   installs an audit hook that raises on socket, subprocess, `ctypes` and on
   opening any path outside the exchange directory and the read-only runtime.
   The replaced entry points are exactly: `time.time`, `time.time_ns`,
   `time.monotonic`, `time.monotonic_ns`, `time.perf_counter`,
   `time.perf_counter_ns`, `time.process_time`, `time.process_time_ns`,
   `time.localtime`, `time.gmtime`, `time.ctime` and `time.asctime` when called
   without an argument or with `None`, `datetime.datetime.now`, `datetime.datetime.utcnow`,
   `datetime.datetime.today`, `datetime.date.today`, `os.urandom`,
   `os.getrandom`, `uuid.uuid1`, `uuid.uuid4`, every function of `secrets` (its
   `__all__` without the class `SystemRandom`, which is trapped as
   `random.SystemRandom`; for release v1: `choice`, `compare_digest`,
   `randbelow`, `randbits`, `token_bytes`, `token_hex`, `token_urlsafe`), and
   the module-level functions of `random` (`random.random`, `randint`, `choice`
   and every other function the module exports), any method of
   `random.SystemRandom`, and `random.Random` constructed without a seed or with
   `None`; `random.Random(seed)`
   with an explicit seed stays usable: it draws no entropy, so equal inputs
   still give equal outputs, which is what State 0's "no randomness" asks. The replaced entry points also are, since each
   answers the time: `time.clock_gettime`, `time.clock_gettime_ns`,
   `time.thread_time`, `time.thread_time_ns` and `os.times`. The list is closed for
   the release; an entry point found missing is added by a new release. "Every function the
   module exports" is the release interpreter's `random.__all__` without the
   classes `Random` and `SystemRandom`; for release v1 (CPython 3.12, A20 rule 3)
   it is, written out: `betavariate`, `binomialvariate`, `choice`, `choices`,
   `expovariate`, `gammavariate`, `gauss`, `getrandbits`, `getstate`,
   `lognormvariate`, `normalvariate`, `paretovariate`, `randbytes`, `randint`,
   `random`, `randrange`, `sample`, `seed`, `setstate`, `shuffle`, `triangular`,
   `uniform`, `vonmisesvariate`, `weibullvariate` (pre-contract data closure,
   2026-10-03). Each trap, before raising, writes its hit to the
   runner's channel to the parent, which user code cannot unsend; any recorded hit makes the
   execution `sandbox_violation` under the order of rule 5, even when the code
   catches it and returns a conforming output: `timeout` and `resource_exhausted`
   still come first. These traps classify ordinary attempts; the isolation of
   rule 1 is the security boundary, not the traps.
5. ResourceBounds M04 are enforced with `setrlimit` (address space of each
   process, each scratch file's size, processes), set inside the environment
   before the code loads and beyond the code's power to raise, and from outside
   with the wall deadline, the output count and the measure of memory; how is
   the sandbox's own (decisions 30 and 101). A limit that cannot be set means
   the code is not loaded and the execution is `crashed`.
   `memory_bytes` bounds the execution as a whole: what all its processes
   together keep in memory, memory files, the files of the environment's own
   in-memory file systems and the contents of pipes included, shared memory
   counted once; pages of files on disk do not count. It is measured from
   outside, again and again from the moment the environment runs the
   interpreter until the environment ends, and the environment is killed once a
   measure is over the bound, which is a memory limit hit. The bound is soft
   (owner, 2027-01-01): the code can pass it by what it fills between two
   measures, and an excess no measure saw is not a hit. The pause between two
   measures is a few milliseconds by intent and is no deadline: no clock is
   read for it, and a measure the host delays is taken late and is no failure.
   A measure cannot be taken only when the host refuses a read it needs or does
   not offer it while the environment lives; then the environment is killed,
   which ends the process abnormally, and the outcome is found in the order
   below, where that is `crashed` unless an earlier outcome holds.
   Every execution that was given an environment ran in the sandbox, one ended
   before the code was loaded included, and names the resources it used. The
   memory it names is the larger of the largest measure and the largest resident
   size the system accounts to one process of the execution, file pages
   included, which is known without any measure once the environment's end was
   reported; where that end was not reported, cleanup is unconfirmed (rule 7)
   and the memory named is zero.
   A memory or scratch limit that was hit is a hit also when the code caught
   the error and returned a conforming output; an error of the same type that
   no limit caused is none. The output count is the sum of the canonical JSON bytes of every
   `value` output — for an output that has none, the bytes of its JSON text as
   returned — and the bytes of every `file` output of the one call of `run` —
   for a `many` file output, the sum of its elements' bytes. Outcomes are closed and checked in this order, the first that holds
   deciding, unless cleanup is unconfirmed, which rule 7 concludes `crashed`
   with `cleanup_failed` whatever else holds: wall deadline passed — `timeout`; a limit hit (memory, process count,
   scratch, `output_bytes`) — `resource_exhausted`; a trap of rule 4 raised —
   `sandbox_violation`; the module failed to load, has no `run`, raised, or the
   process exited abnormally — `crashed`; the returned dict does not have exactly
   the output ports, or a value fails its port's schema, or a file output is not
   `bytes` — `contract_violation`; otherwise the execution succeeded. Output over
   the bound is a failure, never truncated.
6. Nothing the code prints or raises is interpreted by the kernel. The kernel keeps
   at most `failure_detail_bytes_max` of it as `failure_detail`, and only for the
   exception type and message, never stdout.
7. An execution completes only after every process of the environment is reaped
   and the exchange directory is removed. If that cannot be confirmed the output
   is discarded, the execution is recorded `crashed` with detail
   `cleanup_failed`, and the kernel process stops; runs it left `running` are
   recovered on the next start (A14 rule 5). If that record cannot be stored,
   the kernel process stops all the same, and recovery executes the element
   again, as it does every function element without a concluded record.
8. The kernel checks at start, before recovery and before the surface opens,
   that `bubblewrap` is present, that it and the sandbox interpreter have the
   versions the release pins (A20 rule 3), and that one probe execution
   succeeds; without all of these it does not start, and says why. A running kernel therefore always has
   a sandbox.

### Formal invariants

```text
A03-1: function_executed -> inside(fresh_bubblewrap_environment)
       environment = {python_stdlib_runtime, code, inputs, exchange_dir, own_proc}

A03-2: network(environment) = own_loopback_only AND env_vars(environment) = {PYTHONHASHSEED=0}

A03-3: trap_raised AND NOT (timeout OR resource_exhausted OR cleanup_unconfirmed)
         -> outcome = sandbox_violation   (even if output conforms)

A03-4: outcome = crashed(cleanup_failed)  IF cleanup_unconfirmed
                 ELSE first_of(timeout, resource_exhausted, sandbox_violation, crashed,
                               contract_violation, succeeded)

A03-5: cleanup_unconfirmed -> outcome = crashed AND detail = cleanup_failed
                              AND output_discarded AND kernel_process_stops
```

### Required tests

1. A03-3: Code that calls `time.time()`, `os.urandom`, opens a socket or reads `/etc`
   concludes `sandbox_violation`, also when it swallows the error and returns a
   conforming output.
   [witness: verification:kernel_a03_trap_hit_is_sandbox_violation]
2. A03-4: A busy loop ends `timeout`; an allocation loop and a fork loop end
   `resource_exhausted`; no process survives.
   [witness: verification:kernel_a03_deadline_and_limits_classified]
3. A03-4: An output one byte over `output_bytes` is `resource_exhausted`, not truncated.
   [witness: verification:kernel_a03_output_over_bound_not_truncated]
4. A03-4: A module without `run`, and one with a syntax error, are `crashed`; neither
   raises inside the kernel process. Submitting code never compiles, imports
   or parses it — the kernel process never interprets agent text (A16 rule 5)
   — so a module that cannot load is stored as an implementation like any
   other, its trial executions are `crashed` and admission refuses it (A04
   rule 3). State 0's "invalid … code refused" is the refusal of the request
   itself: code over its bound or a request off its schema (A16 rule 4).
   [witness: verification:kernel_a03_unloadable_module_is_crashed]
5. A03-4: A returned dict with an extra key is `contract_violation`.
   [witness: verification:kernel_a03_extra_output_key_contract_violation]
6. An implementation whose outputs depend only on its inputs yields the same output
   digest twice on the same input.
7. A03-1: With `bubblewrap` absent the kernel does not start and names the missing
   sandbox.
   [witness: verification:kernel_a03_kernel_refuses_start_without_sandbox]
8. A03-4: Code that calls `time.time()`, swallows the error and then busy-loops ends
   `timeout`, not `sandbox_violation`; code that hits a trap and returns a dict
   with an extra key ends `sandbox_violation`, not `contract_violation`; in
   both, cleanup is confirmed (rule 7 decides otherwise).
   [witness: verification:kernel_a03_outcome_precedence_order]
9. A03-2: An implementation whose `run` returns `dict(os.environ)` on a `value` output
   port succeeds with exactly `{"PYTHONHASHSEED": "0"}`.
   [witness: verification:kernel_a03_env_holds_only_hash_seed]
10. A03-1, A03-2: Inspected from outside it, each execution's environment has no network
    interface but its own loopback, mounts no host directory except the read-only runtime and its
    exchange directory, and has an exchange directory no other execution used.
    [witness: verification:kernel_a03_fresh_env_no_network_no_host_mounts]
11. A03-5: When removal of the exchange directory cannot be confirmed, the execution is
    recorded `crashed` with detail `cleanup_failed`, its output is discarded and
    the kernel process stops.
    [witness: verification:kernel_a03_unconfirmed_cleanup_stops_kernel]
12. A03-4: A module using `dataclasses` under `from __future__ import annotations`, and
    one reading its own entry in `sys.modules`, load and conclude `passed`.
    [witness: verification:kernel_a03_module_loaded_as_by_import]
13. A03-3: `datetime.datetime.now`, `datetime.date.today`, `time.clock_gettime`,
    `time.thread_time` and `os.times` each conclude `sandbox_violation`.
    [witness: verification:kernel_a03_clock_entry_points_trapped]
14. A03-1: Code that sends SIGKILL or SIGTERM to its parent process, to its own
     process group or, from a child it forked, to the child's process group, and
     then returns a conforming output, concludes `passed` for every such signal
     and target. The process that runs `run` is the first process of the
     environment's PID namespace, and the system lets no signal sent from inside
     end that process, so it goes on after each of them and returns; a child the
     signal ends changes no outcome. The signal is neither trapped nor a
     violation. Without rule 1's own session each of these targets is the kernel
     process's group, whose processes outside the environment are the kernel
     process, bubblewrap and whatever else the kernel started; so the evidence
     covers each kind: the kernel process is the same one afterwards, bubblewrap
     has exited normally, a further process of that group has not been signalled,
     and no process of the environment is left (owner, 2026-12-18).
     [witness: verification:kernel_a03_signal_stays_inside_environment]
15. A03-4: Code whose processes each stay under `memory_bytes` and together hold
     more than it, for far longer than the pause between two measures, ends
     `resource_exhausted`, and no process survives; the same code whose processes
     together stay under the bound, returning the expected output, concludes
     `passed`.
     [witness: verification:kernel_a03_memory_bounds_execution_as_whole]
16. A03-4: Code that catches the error of an allocation the memory limit refused
     and returns a conforming output ends `resource_exhausted`; code that raises
     and catches a `MemoryError` of its own, no limit being hit, concludes `passed`.
     [witness: verification:kernel_a03_caught_memory_limit_is_resource_exhausted]

### Consequence

Agent code stays untrusted forever at no cost: it can compute and do nothing
else, and every way it can end has one name.

## Accepted decision A23 — no exchange directory outlives a start

Source: A03 — An execution completes only after every process of the environment is reaped and the exchange directory is removed.

Accepted from proposal P-002; reviewer: owner.

### Normative rules

1. Every exchange directory of the sandbox is made in the exchange area of the
   data directory (A18 rule 2), never in a directory shared with other programs.
2. No process of an execution's environment is left running once the kernel
   process has ended, whether the execution's cleanup could not be confirmed and
   the kernel process stopped (A03 rule 7) or the kernel process ended in the
   middle of the execution. What can be left is the content of the exchange
   area, which may hold the inputs of functions.
3. The next start removes everything left in the exchange area, entries of any
   kind, before the start check of A03 rule 8, and this removal touches nothing
   outside that area: a symbolic link left there is removed as a link and never
   followed, so its target stays. A link in the exchange area does not stop the start, as a
   link elsewhere in the data directory does (A18 rule 2): what an execution made
   there is removed with the rest.
4. When an entry of the exchange area cannot be removed, the kernel does not
   start, and the reason of its failed start names that entry by its full path,
   so that the owner can find it on the host.

### Formal invariants

- INV-A23-1: No process of an environment outlives the kernel process; no entry
  left in the exchange area by an earlier kernel process survives a start that
  succeeds; and while the kernel accepts requests, every exchange directory it
  made in that area belongs to an execution in progress.

### Required tests

1. INV-A23-1: When the kernel process is killed during an execution, no process
   of that environment remains.
   [witness: verification:kernel_a23_kernel_death_leaves_no_environment_process]
2. INV-A23-1: A directory, a file, a named pipe, a Unix-domain socket and a
   symbolic link to a file outside the data directory, placed in the exchange
   area while the kernel is stopped, are gone once the kernel accepts requests; the link's target stays,
   and a file and a directory placed beside the area in the data directory are
   unchanged.
   [witness: verification:kernel_a23_start_removes_exchange_leftovers]
3. INV-A23-1: An entry of the exchange area that the kernel cannot remove makes
   the start fail with a reason naming it by its full path, and no request is
   accepted.
   [witness: verification:kernel_a23_unremovable_leftover_stops_start]
4. INV-A23-1: Once an execution has concluded with its cleanup confirmed — a
   `crashed` one whose environment could not be set up included (A03 rule 5) —
   its exchange directory no longer exists while the kernel goes on accepting
   requests, and while no execution is in progress the exchange area holds no
   exchange directory the kernel made; while one is in progress the area holds
   only that execution's exchange directory.
   [witness: verification:kernel_a23_concluded_execution_leaves_no_directory]

### Consequence

- module:sandbox owns it, beside the start check of A03 rule 8. It amends A18: the data directory holds the exchange area beside the database, the value area and the run spool (rule 2), and the removals at start (rule 4) include what is left in the exchange area, which, unlike a spool directory, stops the start when it cannot be removed, because they may hold function inputs of a personal class (A07). Decided by the owner on 2026-12-07 for State 5 round-188 T3.

## Accepted decision A04 — admission runs the whole corpus in one order; a submission activates what it admits

Reuses cabinet-flow decisions 07, 08 and 09, narrowed by K-05 (no withdrawal, no copying)
and K-17 (no compare-and-set: one writer). Closes the State 1 questions of the
admission order and of resubmitting an equal implementation.

### Normative rules

1. A trial case is authored only by an agent with the author right, and captured
   from a failed execution only by the owner or such an agent (State 0). Either
   way it is added only when its input values fit the contract version's input
   ports, its expected outputs, when present, fit the output ports, and every
   value is within `stored_value_bytes_max` and every file within
   `trial_fixture_bytes_max` — the first failing condition in this order is
   named, ports taken in name order and, for one port, presence, carriage,
   schema, then size. The corpus of a contract version is its
   cases in the order they were first added — the store's order (K-17). A case
   equal to an existing one is that case and keeps its place.
2. Submitting an implementation — new, or equal to an existing one — runs
   admission unless an AdmissionVerdict M08 for that implementation and the
   current corpus digest already exists, in which case that verdict is used. The
   corpus digest is the content identity (State 6, decision 14) of the list of
   its `trial_case_id`s in corpus order.
   Admission executes the implementation on every case of the corpus, in corpus
   order, each as one TrialExecution M07, and never stops early — save for an
   execution whose cleanup cannot be confirmed: it is recorded `crashed` with
   `cleanup_failed` and the kernel stops (A03 rule 7), with no verdict
   recorded; after the restart a submission runs admission afresh.
3. A case passes when the execution succeeded and, if the case states expected
   outputs, every output's digest equals the expected one — a file output is
   recorded in the TrialExecution by digest, size and media type, keeps no bytes,
   and is compared with the expected file fixture by digest; a `many` file output
   equals its expected list when both have the same length and the digests are
   equal position by position, so order and repetitions count; outputs that
   validate but differ are `output_mismatch`. The verdict is `admitted` exactly
   when the corpus is non-empty and every case passed; otherwise `refused` with
   reason `empty_corpus`, or with the first case in corpus order that did not
   pass and its outcome.
4. An `admitted` verdict is followed at once, in the same request, by an
   Activation M09 by the kernel — unless that implementation already is the
   current activation, in which case nothing is recorded. A `refused` verdict
   activates nothing and leaves the current activation serving.
5. Rollback activates an earlier implementation of the slot's current contract
   version that already holds an `admitted` verdict over the current corpus; it
   runs no admission. Naming the implementation that is already current returns
   the current activation and records nothing. An implementation without such a
   verdict is refused; to
   re-admit an earlier implementation over a grown corpus the agent submits it
   again under rule 2.
6. Trying an implementation (State 0 action), by any agent,
   executes an existing implementation on the cases of its contract version's
   corpus that the request names, all of them when it names none, in corpus
   order, records one TrialExecution per case and returns them. A request naming
   an unknown case, a case of another contract version, or one case twice is
   refused before anything executes, and so is a try on an empty corpus, as
   `empty_corpus`. It computes no
   verdict and activates nothing.
7. Capturing a failed execution (M06 rule, State 0 action) adds a case and so
   changes the corpus digest; the serving implementation keeps serving. It
   visibly lacks a verdict over the current corpus when the slot is inspected,
   and serves until another implementation is activated.
   The functions capability keeps the broad PortRef input contract. The
   following order is local to that callable, after the external request
   checks of A16 and the capture caller's execution and run checks of A15;
   it does not replace or reorder those boundary checks. The callable first
   resolves the executed implementation, then checks its contract version
   against the named version. An unknown implementation remains
   `unknown_reference`; a contract mismatch is refused before input checks.
   Next it checks the complete input tuple for facts-only file references,
   before looking up any input value or spooled file. Any FileFactsRef,
   including an empty file list, is refused: facts alone name no readable
   bytes and cannot become a fixture. The refusal names FileFactsRef and the
   first offending port in Unicode code-point name order. It reads no input
   bytes, publishes no bytes and records no change. StoredValuesRef and
   SpooledFilesRef continue through the existing fit, size and copy checks.
   Owner-confirmed R11 closure, 2026-10-23; it preserves A04's existing
   validation ownership and the prior unknown-reference precedence.
8. No actor records, edits or waives a verdict. Admission requires no human:
   a function has no effect for a human to weigh (K-02).

### Formal invariants

```text
A04-1: corpus_order = order_first_added

A04-2: admitted <-> corpus != empty AND for_all case IN corpus: passed(case)

A04-3: refused.reason = empty_corpus OR first_in_corpus_order(not passed)

A04-4: submit(impl) AND verdict(impl, current_corpus) = admitted
         AND current_activation != impl  -> new Activation(by kernel)

A04-5: rollback(impl) -> exists verdict(impl, current_corpus) = admitted

A04-6: verdict -> set_only_by_kernel

A04-7: capture(unknown_implementation, any_inputs) -> unknown_reference
       capture(contract_mismatch, any_inputs) -> refused_before_input_checks
       capture(matching_implementation, inputs_containing_FileFactsRef)
         -> refused AND no_input_lookup AND no_input_byte_read AND no_publication AND no_change
```

### Required tests

1. A04-2, A04-3: An implementation for a contract version with no cases is refused as
   `empty_corpus` and nothing is activated.
   [witness: verification:kernel_a04_empty_corpus_refused]
2. A04-1, A04-2, A04-3: With cases c1, c2, c3 added in that order and c2, c3 failing, the reason names
   c2; the verdict still records three executions.
   [witness: verification:kernel_a04_refusal_names_first_failing_case]
3. A04-2, A04-4: Submitting an admitted implementation activates it, the Activation recorded by
   the kernel; submitting it again changes nothing.
   [witness: verification:kernel_a04_admitted_submission_activates_once]
4. A04-2, A04-4: After a failed run is captured, submitting the earlier implementation again runs
   admission over the grown corpus; it is activated only when it passes.
   [witness: verification:kernel_a04_resubmission_readmits_grown_corpus]
5. A04-5: A rollback to an implementation with no verdict over the current corpus is
   refused.
   [witness: verification:kernel_a04_rollback_requires_current_verdict]
6. A04-6: No operation lets the owner or an agent set a verdict.
   [witness: verification:kernel_a04_verdict_set_only_by_kernel]
7. A04-1: Adding a case equal to c1 after c3 returns c1, keeps it first in the corpus,
   and leaves the corpus digest unchanged.
   [witness: verification:kernel_a04_corpus_order_is_first_added]
8. A04-2, A04-3: An implementation whose output for a case differs from the expected value,
   and is a value the store has never held, is refused `failing_case` with
   outcome `output_mismatch` naming that case — never answered as an unknown
   reference.
   [witness: verification:kernel_a04_mismatch_with_unstored_output_refused]

9. A04-7: Calling the capture capability with a matching implementation and any
   facts-only file reference, empty or non-empty, alone or among readable
   refs, refuses naming its port and FileFactsRef without looking up inputs,
   reading input bytes, publishing bytes or recording a change. An unknown
   implementation still raises unknown_reference, and a contract mismatch
   still wins before the input refusal. Several facts-only refs name the
   smallest port, independent of tuple order.
   [witness: verification:kernel_a04_capture_file_facts_refused]

### Consequence

A repaired slot stays repaired, the verdict always says which case failed first,
and changing or undoing behaviour is one request.

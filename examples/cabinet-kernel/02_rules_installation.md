# State 2 — Cabinet Kernel access, surface, store, release and security review

Draft of 2026-09-30. Rules for principals and the surface, secrets and service
instances, the store, time and the release, and the State 0–2 security review
(K-11, K-13, K-15, K-16, K-17). Reuses cabinet-flow decisions 21–26, 30 and 32 where they
still hold; delegations, throttling, store continuity and the kernel's own HTTP
surface are gone (K-11, K-15, State 0 exclusions).

## Accepted decision A16 — one owner token, named agent tokens, one fixed surface

Reuses cabinet-flow decisions 21 and 22, narrowed by K-11 and K-15.

### Normative rules

1. A request is handled in this order, the first failing check deciding: its
   size, counted as the bytes of the request message as received, is within
   `surface_request_bytes_max`; the configuration re-read of rule 2 passes and
   its token is known — both with the one token refusal; the request message
   nests no deeper than `json_depth_max`, measured before the message is
   parsed (A20 rule 1; the token travels in a header, so nothing before this
   walks the message), else `invalid_request`; it names a known
   operation and fits that operation's schema (rule 4), every JSON text it
   carries as a string one JCS can represent and within `json_depth_max` (A01
   rule 1, A20 rule 1) — the kernel then keeps its canonical form, the text
   itself need not be canonical —, else `invalid_request`; its actor may call that
   operation at all (rule 3), whose failure is `not_permitted` and is distinct
   from an operation's own `refused` result;
   then the operation's own checks, in the order its decision gives — a restriction
   that depends on the record named, such as A06's refusal of an agent asking for
   a version above `read`, is one of those. One convention covers every
   "first failing" of every decision: checks in the order the decision lists
   them; a check naming several conditions in one sentence takes them in the
   order written; a check that fails at several items names the first in its own
   order, or, when the items have none, the smallest identifier by code point
   (A05 rule 2); a list's elements in list order. A request naming a record
   that does not exist — a flow, a flow version, a run, a binding, any other —
   is refused as State 0's unknown reference before that record's own checks,
   never as a proof failure or a missing activation — a record the request names
   directly; a contract version or binding named inside a composed flow
   version's content is a phase 1 proof failure (A05), while a flow version a
   flow node names is refused at composition (A05 rule 7, A26 rule 2); refusal codes are State
   5's. Every request over `mcp` carries one token. The kernel compares it in constant
   time with the owner token and with each agent token of the installation (M28).
   A missing, unknown or revoked token gets one refusal that reveals nothing about
   any record. Abuse control against guessing is the reverse proxy's (State 0);
   the installation refuses to start with any token shorter than 43 characters
   (32 bytes in base64url), with two equal tokens or with two agent tokens of
   one name (M28 `agent_name`). That tokens are random is
   the installer's duty; the kernel cannot check it.
2. Before evaluating each request the kernel reads the configuration file and
   compares the SHA-256 of its bytes with that of the last read; when they differ,
   or the file cannot be read, it re-reads it (K-15) and takes from it only the
   token list. Exactly four checks apply to a re-read: the
   file can be read and parsed; every token is at least 43 characters; no two
   tokens are equal; no two agent tokens share a name (M28). When all four
   hold, the new list replaces the old one.
   When any fails, every request is refused, the owner's included, until a
   re-read passes, with the same one refusal as an unknown token (rule 1); the
   old list is not kept, since it may hold a revoked token.
   Every other field of the configuration, and every other start check, applies
   only at a restart.
3. Who may do what is exactly the State 0 table of primary actions:
   - owner only: accept a binding, approve or refuse an effect, grant or revoke,
     cancel a run, resolve an unknown outcome, activate a process (A24);
   - agent with the author right only: author a contract or an implementation,
     add a trial case, compose a process (A24);
   - owner or agent with the author right: capture a failed execution, roll a slot
     back, set the labels of a flow or a slot (A25);
   - any agent only: try an implementation, propose a binding, compose and prove a
     flow;
   - owner or any agent: inspect — listing flows and slots by a label included
     (A25) —, call activate on a flow, run, resume, release a failed run, read a
     trace, read a process's state (A24) — the activate call passes this actor table and A06
     then refuses an agent's version above `read` as the operation's own refusal — except that reading
     a spooled file's or a trial fixture's bytes is owner only (A10 rule 2).
   No request field names or changes the actor. The MCP discovery methods
   `initialize`, `ping` and `tools/list` are no action of this table: they name no
   operation and read no record, and any known token, the owner's or an agent's,
   gets their answer after the size, token and depth checks of rule 1.
4. The surface is one fixed set of typed operations (K-11). Every request is
   validated against its schema at the step rule 1 gives it — after its size and
   its token, before anything else; an unknown operation, an unknown field, or a
   field over its bound is refused. The bounds are: implementation code, at most
   `implementation_code_bytes_max`; a value of a trial case or constant, at most
   `stored_value_bytes_max`, and so is a run's input value (A12 rule 1) (a file
   fixture `trial_fixture_bytes_max`); every
   other string anywhere in the request, at most `bounded_text_bytes_max`, each
   counted as its UTF-8 bytes.
5. Text an agent supplies — purposes, code, names — is data. The kernel never
   evaluates, imports, formats or interprets it inside its own process; code runs
   only in the sandbox (A03).
6. Every list operation returns `page_size_default` items unless the caller asks
   for another size; a size above `page_size_max` or below 1 is refused, and so is
   a continuation token that is malformed or names no record of that type. Items come
   newest first, in reverse store order (K-17). The continuation token is the
   store position of the last item returned; the next page starts below it, so a
   record added meanwhile never shifts, repeats or hides an item. Each page
   applies the filter to the records below its position as they are at its own
   request: such a record whose filtered field (a status) changed since an
   earlier page leaves or enters the pages still to come, while a record above
   the position, already passed, is not shown again whatever it becomes; the
   token stays valid when the record it names no longer matches. Paging never changes what A07 lets the caller see.
7. No response carries a token, a service credential, a host path or a stack
   trace, including on an internal error — a credential meaning the value the
   kernel holds; a service's echo of it in another encoding is protected only
   by its class (A17 rule 2).

### Formal invariants

```text
request_evaluated -> token matches (owner | exactly one agent) in constant_time
unknown_token -> one_refusal (reveals nothing)
owner_only_action -> actor = owner
author_action -> actor = agent AND agent.may_author
request -> schema_valid AND size <= surface_request_bytes_max
agent_text -> data (never evaluated in kernel process)
page_size <= page_size_max
```

### Required tests

1. Each owner-only action attempted with an authoring agent token is refused.
   [witness: verification:kernel_a16_owner_only_actions_refuse_agents]
2. An unknown token asking for an existing and for a missing run gets the same
   refusal.
   [witness: verification:kernel_a16_unknown_token_uniform_refusal]
3. Removing an agent token from the configuration refuses that agent's next
   request without a restart.
   [witness: verification:kernel_a16_revoked_token_refused_without_restart]
4. A request with an unknown field is refused before any record is read.
   [witness: verification:kernel_a16_schema_checked_before_record_read]
5. A purpose containing template or SQL syntax is stored and returned verbatim.
   [witness: verification:kernel_a16_agent_text_stored_verbatim]
6. No response on an internal error contains a path or a stack trace.
7. An author action (author a contract or an implementation, add a trial case)
   is refused with the token of an agent without the author right and with the
   owner token.
   [witness: verification:kernel_a16_author_actions_need_author_right]
8. The installation refuses to start, and a configuration re-read refuses every
   request, when two tokens are equal or two agent tokens share a name.
   [witness: verification:kernel_a16_tokens_unique]
9. A request one byte over `surface_request_bytes_max` that carries an unknown
   token gets the size refusal, not the token refusal; a string field one byte
   over its bound is refused before any record is read.
   [witness: verification:kernel_a16_request_size_and_field_bounds]
10. A list request with a page size of `page_size_max` + 1 or of 0 is refused;
    one without a size returns at most `page_size_default` items.
    [witness: verification:kernel_a16_page_size_bounded]
11. Authoring an implementation whose code would write a marker file when
    imported or evaluated writes no marker.
    [witness: verification:kernel_a16_agent_code_not_run_in_kernel]
12. A token is compared in constant time with the owner token and with each
    agent token.
13. `tools/list` answers every catalogue operation's schema, those whose request
    holds a discriminated union included, and the kernel keeps serving.
    [witness: verification:kernel_a16_tools_list_serves_every_operation]
14. Listing flow versions filtered by one `flow_id`, over two pages with
    versions of another flow interleaved in the store, returns that flow's
    versions newest first, each exactly once, and the continuation token runs
    out after the last.
    [witness: verification:kernel_a16_flow_versions_filtered_across_pages]

### Consequence

There is one entrance and one list of who may do what; nothing an agent sends can
become the owner's decision.

## Accepted decision A17 — secrets and instances are the installation's

Reuses cabinet-flow decision 23, narrowed by K-16.

### Normative rules

1. The installation's configuration file holds the owner token; the agent tokens;
   the selected manifest instance name of each service it selects one for; at
   most one credential for each service it gives one: a header name — an HTTP
   field-name token, or the kernel refuses to start — and the reference that
   resolves to its value on the host: the absolute path of a secret file, or
   the kernel refuses to start (a service with none fails only its own
   requests, rule 2); and the
   address the kernel's one `mcp` entrance listens on, which the host's reverse
   proxy reaches (owner, 2026-10-03, raised by the pre-contract data closure).
   The kernel reads the file's path, an absolute one or the kernel refuses to
   start, from its one command-line argument — with none or more than one it
   refuses to start too — and reads
   no environment variable. The file
   must be a regular file, not a symbolic link, owned by the kernel's user, with
   no permission for group or others; the kernel refuses to start otherwise.
   Here and in rule 2 the path is opened component by component without
   following a symbolic link at any of them, each component with Linux's
   `O_NOFOLLOW`, whose presence no code tests (A20 rule 3) — the path as
   given, walked from the root directory; each directory on the way opened with
   `O_PATH` and `O_DIRECTORY`, so a directory the kernel's user may only
   search is passed, and the last component for reading with `O_NONBLOCK`
   as well, so a component that is no regular file is refused by the checks
   rather than waited on; every component the
   path names, `.` and `..` included, opened as named, and an empty one, from
   a repeated or trailing `/`, skipped; a path that names no component, empty
   or `/` alone, a file that cannot be read; a component that cannot be opened so,
   for whatever reason, making the file one that cannot be read —, and the checks and the read use
   that one opened file, so the file checked is the file read. No
   descriptor so opened is inherited by a process the kernel starts.
2. A credential is resolved only when a request to its service is built: its
   secret file is read then, without following a symbolic link, and must be a
   regular file owned by the kernel's user with no permission for group or
   others; its content decoded as UTF-8, without one trailing newline, is the
   value. A service the installation gives no credential, or whose secret file
   is missing, unreadable, not such a file, larger than
   `bounded_text_bytes_max` (A20; read no further), not UTF-8, or holds an
   empty value or a control character, fails
   that request's pre-send check `credential_unresolved` and stops nothing
   else. A resolved value is added as that header. The kernel never puts it
   into the store, a record, a trace, a preview, a failure detail, a log line,
   a process argument or a response. A service's own answer is not the
   kernel's text: a body that echoes the value verbatim, 2xx or not, is
   withheld and never used as an output (A09 rule 7); one that carries it in
   another encoding is not recognised, and is protected only by its class.
   This is State 0's promise as the owner scoped it: what the kernel puts
   anywhere itself, and a service's own answer recognised only verbatim
   (owner, 2026-10-06 and 2026-10-07).
3. A function never receives a credential: its environment holds only the hash
   seed (A03) and its
   inputs are values that crossed a proven edge.
4. The instance of every service is the one the installation selects (K-16); no
   request, flow or binding chooses another. A service with no selected instance
   is not invocable (A08).

### Formal invariants

```text
kernel_writes(verbatim(credential)) INTO {store, record, trace, preview, failure_detail, log, argv, response} -> never
verbatim(credential) IN response_body -> body withheld, not used (A09 rule 7)
credential_resolved -> at_request_build AND for_its_service_only
instance(service) = installation.selected(service)
config_file_mode -> owner_only_readable
```

### Required tests

1. A canary credential appears in no store record, trace, preview, failure
   detail, log line, process argument or response after a run that used it.
   [witness: verification:kernel_a17_canary_credential_never_written]
2. A configuration file readable by others stops the start.
   [witness: verification:kernel_a17_config_file_owner_only]
3. No request field can make an operation node reach another instance.
   [witness: verification:kernel_a17_instance_fixed_by_installation]
4. A service answer whose body echoes the canary credential verbatim, with a
   2xx status, is withheld and never used as an output.
   [witness: verification:kernel_a17_echoed_credential_body_withheld]
5. With service A given a canary credential and service B none: the kernel
   starts while A's secret file is missing; a request to B fails its pre-send
   check `credential_unresolved`; after A's secret file is written, the next
   request to A carries its value without a restart.
   [witness: verification:kernel_a17_credential_resolved_per_request]

### Consequence

What the kernel can reach, and with which secret, is decided on the host by the
person who installs it, and cannot be changed from a conversation.

## Accepted decision A18 — one process, one store, one writer

Reuses cabinet-flow decisions 30 and 32, narrowed by K-17: no store continuity, no
concurrent connections.

### Normative rules

1. The kernel is one process. At start it takes an exclusive lock in the data
   directory; a second process on the same directory refuses to start.
2. The data directory holds one SQLite database with every kernel record, a
   content-addressed area of value bytes and file fixtures named by digest,
   the run spool, one subdirectory per run, and the exchange area, where every
   exchange directory of the sandbox is made (A23). The directory and everything in it
   are private to the kernel's user; the kernel refuses to start otherwise —
   except for what is inside the exchange area, which the start removes whatever
   it is (A23 rule 3), the area itself being private like every other entry. Every
   file of the directory is opened without following symbolic links; a link
   found at start outside the exchange area stops the start, and one found later makes that store call
   fail with nothing written.
3. Only the store module opens the database. Every change is one call to the
   store module and one transaction inside it; callers never open, name or pass a
   transaction (K-17). A call that fails writes and changes no record; the only
   trace it can leave is a published file no record names, which nothing reads:
   a spooled file is replaced at its position, value bytes are reused by equal
   bytes until the next start removes them (rule 4). Surface requests are
   handled one at a time in the order they arrive: one request, including the run
   advancement it causes (A13), ends before the next begins, so an approval, a
   cancellation and a resume of one run never race.
4. Value bytes and spooled files are written to a temporary file, flushed, checked
   against their digest and size, and then renamed into place; a completed file a record names is
   never overwritten — a spooled file no record names, left by a change that
   failed, is replaced at its position. Equal bytes are stored once. On start, temporary files,
   value bytes no record names (left by a failed call, K-10; owner,
   2026-10-07) and
   the spool directories of runs that ended and do not keep their spool (A14) are
   removed, and so is everything left in the exchange area (A23);
   nothing else is. A spool directory that cannot be removed does not
   stop the start: it stays, never served, until a later start removes it. A
   leftover in the exchange area that cannot be removed stops the start (A23).
5. Backup and restore are an operational procedure outside the kernel (K-10); the
   kernel detects no restore and keeps no continuity counter.

### Formal invariants

```text
processes_on(data_directory) <= 1
store_change -> one_call AND one_transaction IN store_module
file_published -> complete AND digest_verified AND (named_by_a_record -> never_overwritten)
symlink_inside(data_directory) AND NOT inside(exchange_area) -> refused
```

### Required tests

1. A second kernel on the same data directory refuses to start.
   [witness: verification:kernel_a18_single_process_lock]
2. A crash during a value write leaves either no file or the complete file.
3. A failed store call leaves no partial record.
4. A symbolic link in the value area stops the start; one placed there after
   the start makes the store call that meets it fail with nothing written.
   [witness: verification:kernel_a18_symlink_in_data_dir_refused]
5. A value write whose bytes do not match their digest or size publishes no
   file; writing equal bytes again leaves the published file unchanged.
6. No module other than the store module opens the database or opens, names or
   passes a transaction.
   [witness: verification:kernel_a18_store_module_sole_transaction_owner]
7. A spooled file no record names, left by a function execution whose record
   the store refused, is replaced at its position when recovery executes that
   function element again and writes the same position; once a record names
   the file, a start leaves it unchanged while its run keeps its spool.
   [witness: verification:kernel_a18_unnamed_spool_file_replaced_named_kept]
8. Two owner requests decide the same pending approval together. One
   succeeds and one is refused. The service receives one request and the
   store shows one used approval and one applied attempt naming it.
   [witness: verification:kernel_a18_two_decisions_consume_one_approval]

### Consequence

There is one place where the kernel's truth lives and one writer of it, so no
record ever has two orders.

## Accepted decision A22 — an idle client never holds the entrance

Source: A18 — Surface requests are handled one at a time in the order they arrive: one request, including the run advancement it causes (A13), ends before the next begins, so an approval, a cancellation and a resume of one run never race.

Accepted from proposal P-001; reviewer: owner.

### Normative rules

1. When the owner's workplace and an agent use the one kernel at the same time and a client keeps its connection open after it received its answer, every client's request is read and answered in its turn: a connection carries one request and ends with that request's answer, and a client sends its next request on a new connection (owner, 2026-12-03), so the owner can approve a run while the agent keeps working with the kernel, and no later request is read from a connection whose answer was internal_error.

### Formal invariants

- INV-A22-1: Between two answered requests no client holds the entrance: the next request read may come from any client, and a connection left open and idle delays no other client's answer.

### Required tests

1. INV-A22-1: A first client sends a request, receives its answer and keeps its side of the connection open without sending anything; a second client then sends a request and receives its answer, and the first client finds its connection ended by the kernel after the one answer.
   [witness: verification:kernel_a22_idle_client_does_not_hold_entrance]

### Consequence

- module:surface owns it in serve_kernel; it keeps A18 rule 3 and K-17 (one request at a time, no concurrent connections) and makes them hold across clients, so the owner's workplace and an agent work with one kernel at the same time, each opening a new connection for each request.

## Accepted decision A19 — kernel time has one source

Reuses cabinet-flow decision 25, narrowed.

### Normative rules

1. Every timestamp the kernel records comes from one clock module; no other part
   of the kernel reads the wall clock. A request never supplies the current time.
2. Deadlines of one sandbox execution and one HTTP request are measured with the
   monotonic clock of the same module; a monotonic reading is never stored.
3. A timestamp received from a service is a value like any other: it never becomes
   a kernel timestamp and orders nothing in the kernel. The kernel orders its
   records only by the store's order (K-17).
4. A function's clock entry points raise (A03 rule 4, K-02).

### Formal invariants

```text
kernel_timestamp -> clock_module.now
request_field(current_time) -> refused
service_timestamp -/> kernel_timestamp
stored(monotonic_reading) -> never
```

### Required tests

1. With an injected fixed clock, the same test sequence writes the same
   timestamps.
   [witness: verification:kernel_a19_timestamps_from_injected_clock]
2. A service answer with a timestamp far in the future changes no kernel record's
   time or order.
   [witness: verification:kernel_a19_service_timestamp_not_kernel_time]
3. No operation schema has a field for the current time; a request adding one
   is refused as an unknown field.
   [witness: verification:kernel_a19_request_cannot_supply_time]
4. With the clock module's monotonic source fixed to a sentinel value, a run
   with a sandbox execution and an HTTP request leaves the sentinel in no
   stored record.
   [witness: verification:kernel_a19_monotonic_reading_never_stored]

### Consequence

Generated modules have no freedom to invent a clock, and time never decides
anything alone.

## Accepted decision A20 — one release fixes every ceiling and every dependency

Reuses cabinet-flow decision 26 and its release-ceiling values, narrowed to the ceilings this kernel
reads.

### Normative rules

1. Every global ceiling is one release constant `RELEASE_CEILING_<NAME>`, the
   name below in upper case, delivered to code as a data-provider constant
   (SPEC_STANDARD 15.3.1, 6.10: one exact entry is one scalar constant; owner,
   2026-10-03, raised by the pre-contract data closure). No
   request, flow, contract, manifest, configuration or environment variable raises
   one, and no module defines a second default. Release v1:

   | name | value |
   |---|---|
   | `wall_time_ms` | 30000 |
   | `memory_bytes` | 536870912 |
   | `output_bytes` | 67108864 |
   | `process_count` | 8 |
   | `sandbox_scratch_bytes_max` | 268435456 |
   | `implementation_code_bytes_max` | 1048576 |
   | `stored_value_bytes_max` | 1048576 |
   | `trial_fixture_bytes_max` | 67108864 |
   | `spool_file_bytes_max` | 134217728 |
   | `spool_run_bytes_max` | 536870912 |
   | `service_response_bytes_max` | 134217728 |
   | `transport_timeout_ms` | 60000 |
   | `surface_request_bytes_max` | 134217728 |
   | `bounded_text_bytes_max` | 16384 |
   | `failure_detail_bytes_max` | 4096 |
   | `page_size_default` | 50 |
   | `page_size_max` | 200 |
   | `json_depth_max` | 64 |
   | `flow_expanded_nodes_max` | 4096 |

   The first four are the ceilings of the ResourceBounds M04 fields of the same
   name. Bytes are exact integers; times are integer milliseconds. The depth of
   a JSON value is 0 for a scalar and, for an array or an object, one more than
   the deepest of its elements or member values — a member's name adds no
   level —, 1 when it has none. `json_depth_max` bounds each JSON text where
   it enters the kernel, measured on that text as a whole, without recursion, before
   anything else walks it: a request message as the surface receives it; each
   JSON text a request carries as a string — a value, a constant, a schema, a
   guard value —, measured on its own, so the message around it adds nothing;
   each value output of a function, as its own text; the body of a service's
   answer that A09 parses, the object whose members the output ports take —
   a body A09 does not parse is not measured —; a list the kernel assembles
   from mapped elements (A13); and the owner's documents the kernel reads, the
   installation's configuration file and each manifest service record. A record the store holds entered that way, so
   its values and schemas are never measured again. A deeper text is a value
   JCS cannot represent, refused where it enters as A01 rule 1 says: each place
   already concludes such a value — a request `invalid_request`, a function's
   output `contract_violation` (A03 rule 5, which counts an output without
   canonical bytes by the bytes of its text as returned), a service's answer
   `contract_violation` (A09), an assembled list as a list over
   `stored_value_bytes_max` (A13), the configuration as a file that does not
   parse — refused at start, a failed re-read at a request (A16 rule 2) —, a
   manifest record as one that is not valid JSON (A08 rule 5) — and the depth adds no outcome of its own (owner, 2026-10-21, after an
   authenticated request of 2301 bytes nested deeper than the interpreter's
   recursion stopped the kernel).
2. Over a ceiling is always a refusal or a failure, never a truncation — for
   code, values, files, requests, responses and outputs. The exceptions are
   diagnostic texts, not values: `failure_detail`, cut to
   `failure_detail_bytes_max`, and a refusal's reason, cut to
   `bounded_text_bytes_max`, each at a UTF-8 character boundary.
3. A release pins the exact versions of the kernel's Python dependencies and of
   the sandbox runtime (A03); the sandbox interpreter of release v1 is CPython
   3.12, whose `random` module gives A03 rule 4 its list. A vulnerable dependency is answered by a new
   release; a running kernel never updates one. A release runs on Linux and
   on no other host, no version named (owner, 2026-10-18). Another system, or
   a Linux or file system on which a call these rules rely on — opening with
   the flags they name, locking, renaming, flushing — does not act as Linux
   documents it, is unsupported: the kernel neither tests for it nor defines
   what it does there; the sandbox's facilities stay A03's,
   which the start probes.
4. A new release may change ceilings. They bind contract versions issued after
   it; a contract version issued earlier keeps its bounds and executes under them
   even when they exceed the new ceilings, and recorded executions are never
   reinterpreted. Two ceilings no release changes: `stored_value_bytes_max`
   and `json_depth_max` also decide a mapped list's failure, which no record
   states and every reader of the trace derives again (A13 rule 6, A15 rule 4), so a
   changed value would reread runs already ended. A release that must change
   one first decides how those runs are read; until then both keep their
   release v1 values.

### Formal invariants

```text
ceiling(name) = RELEASE_CEILING_<NAME>
override(ceiling) -> never
over_ceiling -> refusal_or_failure (never truncation)
json_depth(text) <= json_depth_max for each JSON text where it enters the kernel, measured whole, without recursion, before any other walk
stored record -> never measured again
stored_value_bytes_max, json_depth_max -> unchanged by every release (trace derivation, A13)
dependencies pinned_by_release
host = linux
```

### Required tests

1. Changing an environment variable does not change any ceiling.
   [witness: verification:kernel_a20_ceiling_not_overridable_by_env]
2. A request one byte over `surface_request_bytes_max` is refused.
   [witness: verification:kernel_a20_over_ceiling_refused_not_truncated]
3. Every ceiling the kernel reads is the release constant
   `RELEASE_CEILING_<NAME>` with the value of the release table, and no module
   defines a second default.
   [witness: verification:kernel_a20_ceilings_equal_release_constants]
4. The release pins an exact version of every Python dependency and of the
   sandbox runtime, and the sandbox interpreter is CPython 3.12.
   [witness: verification:kernel_a20_dependencies_pinned_by_release]
5. A request whose arguments nest deeper than `json_depth_max`, however deep,
   is refused `invalid_request` and the kernel answers the next request; a run
   input value nested exactly `json_depth_max` deep is accepted and one level
   deeper is refused.
   [witness: verification:kernel_a20_json_depth_over_ceiling_refused]

### Consequence

Every generated module sees one closed set of limits, chosen once, and none of
them is a local implementation choice.

## Accepted decision A21 — complete security review for States 0–2

### Normative rules

The review covers every actor and boundary accepted in State 0: the owner and the
agents on the one `mcp` channel behind the host's reverse proxy, agent-written
code, the microservices the kernel calls over their HTTP APIs, the platform
manifest, and the host that holds the installation. Each category below was
determined from those boundaries.

The record follows the Workbench's canonical security-review grammar, a design
fact of authoring that no generated code reads: a reference is an entry of a
record's `references` field and names a key of the case's design index; an accepted decision is an indexed item of kind `decision`;
`affected` is review evidence for the reader, and whether a referenced decision
answers its category is this review's judgement, not a gate's.

- The required categories are the closed set that canonical grammar defines;
  the record lists each exactly once, and a missing, repeated or unknown
  category fails the gate.
- The outcomes are the closed set `APPLICABLE` (references at least one accepted
  decision), `NOT_APPLICABLE` (a non-empty rationale) and `UNRESOLVED`
  (references an open question); an `UNRESOLVED` category fails the gate and
  blocks State 3.
- That every actor and boundary of State 0 is covered is this review's
  judgement, shown to the reader by the `affected` evidence of the categories;
  the gate checks the record, not that coverage.

### Formal invariants

```text
state2_security_gate_pass
<-> every_required_category_has_one_outcome
    AND every_reference_resolves_to_an_indexed_item
    AND every_APPLICABLE_references_an_accepted_decision_of_states_0_to_2
    AND no_UNRESOLVED
```

### Required tests

1. `design_lint --state 2` accepts exactly one complete review record, and
   rejects one with a required category missing, repeated or unknown, or with
   an `UNRESOLVED` category.
   [witness: workbench:state2_rules_decisions]
2. Every reference resolves to an indexed item, and every APPLICABLE category
   references at least one indexed accepted decision of States 0–2.
   [witness: workbench:state2_rules_decisions]

### Consequence

State 3 is blocked while the record fails the gate: when a referenced item is
removed from the index, or an APPLICABLE category is left without an accepted
decision of States 0–2 among its references.

### Security review

Security review: PERFORMED

- authentication_credential_abuse: APPLICABLE; references: A16, A17; affected: M27, M28, owner token, agent tokens, mcp channel, reverse proxy
- secrets: APPLICABLE; references: A03, A09, A15, A16, A17; affected: M21, M22, M23, M24, M28, service credentials, tokens, traces, previews, failure details
- authorization: APPLICABLE; references: A06, A08, A10, A16, A24, A25, A26; affected: M11, M18, M24, M25, M26, M27, M32, M34, owner-only and author actions, process activation, grants inside flow nodes
- injection_interpreted_input: APPLICABLE; references: A03, A05, A09, A16, A25; affected: M05, M13, submitted code, agent-supplied text, request paths and bodies built from node inputs
- external_callbacks_webhooks: APPLICABLE; references: A08, A09, A11; affected: M10, M11, M26, outbound service calls and untrusted service responses (no inbound callback exists)
- browser_boundary: NOT_APPLICABLE; rationale: the kernel has no HTTP surface of its own and no browser client (K-11), and its only surface is typed MCP operations whose text fields are returned as data to agent clients, which own their rendering
- files_artifacts: APPLICABLE; references: A03, A09, A15, A18; affected: M06, M21, M22, file fixtures, run spool, sandbox exchange directory, value area
- concurrency: APPLICABLE; references: A10, A11, A13, A18, A24; affected: M09, M18, M19, M24, M26, one process and one writer, approval used once, in-flight record before send
- dependencies: APPLICABLE; references: A03, A20; affected: kernel release, Python dependencies, sandbox runtime, bubblewrap on the host

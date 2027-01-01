# State 6 — Cabinet Kernel exact contracts

## Status

Draft of 2026-10-03. The exact signatures are `60_contracts.json`, the function
inventory `60_contract_plan.json`, the typed models `60_model_closure_domain.json`
(State 1 records M01–M28 under their State 1 field names, the closed
enumerations, the platform manifest record) and `60_model_closure_operations.json`
(the arguments and answers the signatures name), `60_model_closure_values.json`
(contract-only values), `60_model_closure_store.json` (the store's rows, its
counter and the `StoreRepository` port, contract-only), the exception symbols
`60_exception_taxonomy.json`, the State 5 exposure `50_exposure_plan.json`, and
the store's tables `70_persistence_closure.json` (decision 23), the store's
spool `70_keyed_file_spool_closure.json` (decision 57). The store's row
models, port contracts, table names and IR are expanded from one row table by
`experiments/cabinet-kernel/build_store_persistence.py`.
This text records the technical decisions those files rest on; the owner does
not review fields, classes or formats, so each is the agent's and says why.

## How the contracts are shaped

- **One function per State 5 operation**, named as the operation, owned by its
  module. Internal functions are declared only for a seam a module reuses
  (`inventory_rationale` of the plan); every other helper stays private to the
  generated module and is not a contract.
- **Module state is hidden in the module.** `store` holds the open database,
  the lock and the data directory after `open_store`; `installation` holds the
  loaded configuration, the last configuration digest and the current token
  list after `load_installation`. Their operations take no handle, as State 5
  gives them none ("Inputs: nothing").
- **Refusals are exceptions** (`60_exception_taxonomy.json`), one symbol per
  meaning, owned by the lowest module that raises it and that every module
  passing it on already knows (State 3 order). `UnknownReferenceError`,
  `RefusedError`, `InvalidRequestError` and `StoreInternalError` are owned by
  `store`, the lowest module every deciding module knows; a refusal of
  `functions`, `bindings`, `flows`, `effects` or `runs` raises the same
  symbol. Start-only refusals belong to their module (`InstallationRejectedError`,
  `SandboxUnavailableError`); `CredentialUnresolvedError` stays inside
  `service_invoker`, which turns it into the detail `credential_unresolved`;
  `NonCanonicalValueError` is `canonical_values`'. `NotPermittedError` is owned
  by `surface` and names only failure of its actor table, never an operation's
  own refusal. `StopRequiredError` is owned by `sandbox`; `SandboxResult` decides
  `stop_required`, and the module that wrote the execution's record raises it
  without reinterpreting the detail code (State 3, "Unconfirmed cleanup").
  `surface.translate_failure` maps every symbol to its State 5 code; any other
  exception is `internal_error` without detail (A16 rule 7). A checking
  operation answers, it raises nothing (State 5, "Checks answer").
- **No dict, Any or untagged union.** A choice between shapes is a
  `discriminated_union`; "or none" is `X | None`; an optional argument exists
  only where State 2 or 5 makes it optional (a purpose when new, expected
  outputs, a filter, a continuation token, an absent candidate).
- **Time** is `KernelInstant` (`epoch_us`, integer microseconds since the Unix
  epoch, UTC), the one representation of every recorded `*_at` field;
  `clock.kernel_now` returns it. `clock.monotonic_ns` returns one raw host
  monotonic reading in nanoseconds (`int`); a bounded wait derives its deadline
  from it and keeps it in memory only, never stored (A19 rule 2; decision 26).
- **Values in calls are bytes.** A `value` port's value travels as its RFC 8785
  canonical bytes, a file as its bytes (`PortPayload`); records refer to values
  by `value_id` and to spooled files by their identity (`PortRef`), and hold no
  payload (A15 rule 2). JSON a record holds as a fact — a `value_schema`, a
  guard value — is canonical JSON text, so "the same schema" is equal text
  (A05 rule 2). `module:surface` turns every JSON text of a request into
  canonical form before any module sees it (State 5, "Values enter canonical").
- **Store calls are typed per change and per relation.** `record_change` takes
  one `StoreChange`, a union with one variant per named change of State 5
  (its literal is the State 5 name), carrying the facts the caller decided
  and no field `store` assigns: no minted identity, store position or
  `attempt_number`, and no actor field — `store` fills `*_by` from the `actor`
  argument as the change names it. It returns a `RecordSet`, the written
  records with everything `store` assigned. `read_records` takes one
  `RecordQuery`, a union of reads by identity and of the closed relations of
  State 5, and answers a `RecordSet`. Notes name a change or a relation by its
  variant model (`StartRunChange`, `ExecutionsOfRun`), never by the bare State 5
  name, which is also an exported function and would become an import
  (SPEC_STANDARD 7).

## Decisions closed in State 6

1. **Canonical bytes** (A01 rule 1, carried by States 1 and 2): RFC 8785 as
   written. `canonical_bytes` parses JSON text, refuses a duplicate member name,
   a non-finite number and an integer outside ±(2^53 − 1) that an IEEE double
   cannot hold exactly, and emits the JCS form; an integer an IEEE double holds
   exactly is that double, so canonical bytes parse again to themselves
   (decision 30). The size of a JSON value is the
   length of its canonical bytes.
2. **Supported JSON Schema subset** (A02 rule 1, carried by States 1 and 2): a
   schema is a JSON object using only — each keyword optional, `type` included
   (decision 30) — `type` (one of `null`, `boolean`,
   `integer`, `number`, `string`, `array`, `object`, as one string), `enum`
   (a non-empty array of distinct scalars), `const` (one scalar), `properties`
   and `required` (for `object`), `additionalProperties` (`true` or `false`
   only), `items` (one schema, for `array`), `minItems`, `maxItems`,
   `minLength`, `maxLength` (each a non-negative whole number, `1.0` the same
   bound as `1`; owner, 2026-12-07), `minimum` and `maximum`. Any other keyword —
   `$ref`, `pattern`, `format`, `oneOf`, `anyOf`, `allOf`, `not` among them —
   or a count bound with a fraction is outside the subset. One judgement,
   `schema_supported`, decides it: A02 refuses such a schema in a contract
   version and A08 rule 5 in a binding proposal, and `fit_port_value` answers
   that no value fits it, so a flow port written outside the subset can never
   deliver. `integer` means a canonical
   number without a fraction. A closed set (A05 guards) is a schema with `enum`
   or `const`. A `file` port's `value_schema` is the empty schema `{}`; its fit
   is its media type (State 5, `fit_port_value`).
3. **Idempotency key fields** (A08 rule 4, carried by States 1 and 3): the
   manifest text is split on `+` and each part trimmed; an empty part, a repeated
   name, or a name that is not `[A-Za-z_][A-Za-z0-9_]*` is a manifest mismatch.
   `idempotency_key_fields` keeps the manifest's order; the key is the SHA-256
   of the canonical JSON object of those fields, keyed by name, so the order
   does not change it. A key field whose value is `null` is not refused for
   being a key field: the key covers `null`, and the service receives the
   field as A09 rule 2 places it (omitted from a query; a null path
   placeholder is `input_not_placeable`).
4. **Continuation tokens** (A16 rule 6, carried by State 2): `store` issues the
   base64url text, without padding, of the canonical JSON of the record type, the
   SHA-256 of the canonical filter, and the store position of the last item
   returned. A token that does not decode, or names another record type or
   filter, is `invalid_request`. The repair view's token is `surface`'s: the
   same encoding of the slot, the implementation set of its first page and the
   `store` token.
5. **Constants carry a declared schema.** A flow constant is a typed literal
   (M16): the composing agent declares its `value_schema` with its class, and its
   StoredValue takes both. Composition refuses a constant whose value does not
   fit its declared schema (A05 rule 7); phase 2 of the proof checks that the
   declared schema is the target port's stored schema (M21), so the value then
   fits the port (A05 rule 1); the constant's identity does not depend on
   resolving another record.
6. **The MCP entrance.** MCP over streamable HTTP at `mcp_listen_address`, one
   tool per operation of the State 5 catalogue, its input schema the request
   model of that operation; the token is the `Authorization: Bearer` header.
   A value in a request is JSON text in a string field and a file is base64
   text, so that `surface` sees the exact text it canonicalizes, duplicate
   member names included; an answer carries values as JSON text and file bytes
   as base64.
7. **Configuration file**: one JSON object whose members are the fields of
   Installation M28. A service credential is a header name and `secret_file`,
   the absolute path of a regular private file of the kernel's user whose
   content, without one trailing newline, is the value (A17 rules 1–2); the
   kernel reads no environment variable.
8. **The manifest at a revision**: `manifest_location` is a directory inside a
   git repository and `manifest_revision` a commit of it; `bindings` reads
   `<service_id>.json` of that directory at that commit as a git object, never
   from the working tree, so a record changes only with the configured revision
   (A08 rules 1 and 6). The manifest, like the installation file, is the
   owner's trusted input at a revision the owner chose: the release's closed
   list of ceilings (A20 rule 1) has none for it, and none for the headers or
   capabilities it declares. What reaches a service or an agent stays bounded
   where it is used — a request's input values by `stored_value_bytes_max`, a
   response by `service_response_bytes_max`, a refusal's reason by
   `bounded_text_bytes_max`; a record too large to read is one that cannot be
   read (State 5, closed question 8).
9. **The manifest record model** names the record's members (`service`,
   `capabilities`, `instances`, `name`, `exposed_as`, `effect_class`,
   `idempotency_key`, `api_base_url`, `required_headers`) with four
   deliberate differences: an instance's `class` is `instance_class`, a Python
   keyword being no field name; the instance's key in `instances` is
   `instance_name`; `exposed_as.http_api`, a string, a list or absent in the
   platform's records, is read as the tuple of its routes, so "exactly one
   route" is a length; and `record_digest` is the digest of the raw capability
   entry, computed while reading. `effect_class` stays text, so a value outside
   the five is representable and refused (A08 rule 5).
10. **An approval preview shown to an agent** withholds the request description
    when any input of the element is `personal_data`: its URL, query or body
    would carry the value (A07 rule 4); the agent still sees `request_digest`
    and every input as its digest and class.
11. **A NodeExecution and a TrialExecution carry `detail_code`** beside `failure_detail`: the closed
    detail of State 5 is a code, the excerpt is text, and the owner acts on the
    code.

## Decisions closed while writing State 7 (2026-10-03)

Authoring the notes asked for facts the texts did not fix. Each is the
agent's and says why; the owner-facing rules they rest on are in State 2.

12. **Model changes.** `StoredValuesRef` names one `value_id`: a value port,
    `one` or `many`, refers to one StoredValue, a `many` value being one JSON
    array (A13 rule 6). `EffectApproval` gains `attempt_number`, the attempt it
    was requested for, so "requested after a `not_applied` resolution" is
    decided from the records (A10 rule 1, A11 rule 1). `EffectAttempt` and
    `RecordAttemptInFlightChange` gain `inputs`, the element's PortRefs, so a
    recovered attempt's NodeExecution names its inputs (A11 rule 4).
    `FileFactsRef` gains `disclosure_class`: a trial execution's file output is
    recorded by facts only, and its class — the highest class of the case's
    inputs (A07 rule 3) — must travel with it to be masked. `SpooledFilesRef`
    gains `disclosure_class`, the class of the file list it names, so an empty
    list keeps the class A13 rule 6 gives it and counts in an execution's
    class (A07 rule 5).
13. **Continuation token**: base64url without padding of the canonical JSON
    object of `record_type`, `filter_digest` and `store_position`; with no
    filter the digest is that of canonical `null`.
14. **Content identities** are computed over the canonical JSON object of all
    fields of the variant, `subject_kind` included; a JSON schema is held as
    its canonical text; only unordered lists are sorted, so a corpus keeps its
    order. An idempotency key is the object of port name to JSON value, `null`
    kept (decision 3). `request_digest` is the content identity of the request
    description's canonical JSON (A10 rule 7).
15. **Time left before a deadline** rounds up to whole milliseconds, so zero
    remaining means the deadline has passed (decision 26 moved this from the
    withdrawn `MonotonicDeadline.remaining_ms` to each waiting function).
16. **Store writes.** Writing a StoredValue whose `value_id` exists returns the
    existing record; repeating any other immutable record is
    `StoreInternalError`, since its caller checks existence first.
17. **Request body and addresses.** A JSON request body is sent as its RFC 8785
    canonical bytes. "Loopback" (A09 rule 4) is an IP literal in
    `127.0.0.0/8` or `::1`; no name is resolved to decide it.
18. **Media types.** Within the kernel — ports, fixtures, proof (K-06) — media
    types are equal only as equal text; only an HTTP response's
    `Content-Type` is compared on type and subtype without regard to case,
    parameters ignored (A09 rule 3). An authored file fixture takes its port's
    media type.
19. **Corpus place** (`corpus_position`) counts from 0 in corpus order.
20. **Listing.** `list_records` lists the fourteen record types of
    `ShownRecords`; the other members of `RecordType` are read through the
    operations State 5 names for them and are `invalid_request` there.
    Amended by decision 100: sixteen, with processes and process versions.
21. **A stop during a request.** `surface` lets `StopRequiredError` pass out of
    `answer_request`; `serve_kernel` sends that request the `internal_error`
    answer and then ends the process with a non-zero status (State 3,
    "Unconfirmed cleanup").

## Decision closed at assembly (2026-10-10)

Assembly found that no state named the kernel's dependencies (A20 rule 3)
nor the MCP messages around the catalogue (decision 6). The owner chose the
standard library (2026-10-10); the protocol details below are the agent's,
each the narrowest the MCP specification allows.

22. **Dependencies and the MCP subset of release v1.**
    - *Dependencies.* The kernel imports only the standard library of CPython
      3.12; no third-party package (`imports.third_party` is empty by this
      decision). Amended by decision 25: pydantic, on which the Factory emits
      the models and the store repository, is the one third-party package. The entrance is `http.server.HTTPServer`, which serves one
      request at a time (A18 rule 3); services are called through
      `http.client`, which lets the kernel send exactly the headers of A10;
      the store is `sqlite3`. Two host programs belong to the release with
      the interpreter: `git`, through which `bindings` reads a manifest
      record as a git object (decision 8), and `bwrap` (A03). The release
      names their versions; the kernel runs no other program.
    - *Transport.* Streamable HTTP without sessions and without event
      streams: a POST to the path `MCP_ENDPOINT_PATH` carries one JSON-RPC
      2.0 message and is answered `200` with `application/json` and one
      response, or `202` without a body when the message is a notification
      or a response. Any other method on that path is `405`, any other path
      `404`, and a request with an `Origin` header `403`, all without a
      body; no `Mcp-Session-Id` is issued, one presented is ignored.
    - *Messages.* Every message is checked in A16 rule 1 order — size, then
      token — before its method is read. `initialize` answers
      `MCP_PROTOCOL_VERSION`, the tools capability without change
      notification and the server `MCP_SERVER_NAME` / `MCP_SERVER_VERSION`,
      whatever version the client asked; `ping` answers an empty result;
      `tools/list` answers one tool per catalogue operation, in catalogue
      order, without pagination, its `inputSchema` the `data_provider`
      constant of decision 58; `tools/call`
      runs the operation. A batch, an unknown method, or a call whose name
      is no catalogue operation is a JSON-RPC error.
    - *Answers.* An operation's answer is a tool result with one text
      content, the answer as JSON text, and `isError` false. A refusal
      decided once the operation is known — fit, bounds, permission, or the
      operation's own — is a tool result with `isError` true whose text is
      the `RefusalAnswer` as JSON, so the agent reads the reason. A refusal
      decided before — size, token, a message nested too deep, a malformed
      message, unknown method or
      tool — is a JSON-RPC error with the code JSON-RPC defines for it, the
      refusal code as its message and the `RefusalAnswer` as its data;
      `internal_error` is `-32603`. The kernel defines no error number of
      its own.

## Decision closed for the store's persistence (2026-10-10)

Factory admission FA013 found the store's tables and its repository of mutable
records left to generation. They are now a deterministic closure
(`persistence_backend/v3`, emitter `sqlite_sync_v2`, cabinet-flow 5987af6 as
precedent); State 3 split `store_persistence` off `store` for it.

23. **The store's rows and their port.**
    - *One row per record.* Every record type of `store.read_records` has one
      table whose row model is named after it (`RunRow` for Run): its
      `store_position`, its `record_type`, the fields a lookup filters on, and
      `record`, the record itself as one JSON object. A store position is the
      store's fact, not a field of the record — records are returned as they are
      (State 5) — so it cannot be a column of the record's own table; the row is
      the store's envelope. Activation and FlowActivation, identified by their
      store position, are keyed by it; the counter of store positions is one row
      of `StorePositionCounter`, keyed by the one `StoreCounterName` member.
    - *Keys of an element.* `map_index` is absent for an element of a node that
      is not mapped, and an equality on an absent column matches nothing; so an
      element and an attempt are columns holding the record's `ElementKey` and
      `AttemptKey` (and a spooled file its `SpooledFileKey`), compared whole as
      their JSON form, which is equal exactly when the keys are equal.
    - *What the port offers.* Per row: insert; load by the complete key; for a
      type `list_records` pages, one page read `page_<row>_rows(field, value)`
      in store order — the whole table, or the rows whose column for the given
      `FilterField` member equals the value (`list_selected`, decision 56) —
      and find by store position (the continuation token's check); the equality
      lists a relation reads, in store order; and, for the five
      records whose lifecycle fields change, an update of `status` and `record`
      in place, which keeps the store position. No other record type has an
      update, so A01 rule 6 holds by the port's shape.
    - *What stays in `store`.* The transaction (`transaction: external`: `store`
      begins, commits and rolls back on its one connection), store positions
      (`next_store_position`, the one internal function that takes the port),
      attempt numbers, minted identities, which rows a relation reads and how
      they combine — latest as the last of a list —, and for a page which table
      its record type reads, a set filter as one page read per value merged by
      position, the reverse of that list below the token's position, the page
      size and the tokens (decision 56); the files, their durability and the
      lock (State 7).
    - *Implementation.* `StoreRepository` is a `kind: interface` of `models`;
      `implementation_obligations` names `SqliteStoreRepository` its `local`
      implementation, and `store` builds that class over its connection.
      `StoreRepository` and its rows are contract-only models: they are not State 1
      records and carry no persistence class; the records keep theirs (five
      `master`, thirteen `issued`).
    - *Accepted by the owner (2026-10-10).* A row is the store's envelope, not a
      second domain model (§15.5.1): it adds no domain fact. A page reads the
      whole equality list and is cut in `store`; v3 has no limit or range, and
      one owner on one local kernel does not need one — a v4 form is asked for
      only when a list's size makes it necessary. The JSON form of a key column
      is that of the pinned pydantic of the release (A20 rule 3): a release that
      changes the pydantic version checks that the form of `ElementKey`,
      `AttemptKey` and `SpooledFileKey` is unchanged, or migrates those columns.
      The A18 witness counts `store_persistence` as part of the store module:
      it may send row statements (`.cursor`, `.execute`) and nothing else.

## Decisions closed at Stage 8.1 (2026-10-10)

The module review (spec-workbench PR #100) left three modules undecided; the
owner decided each on 2026-10-10.

24. **Rollback order, the runs to recover, and the shown effect attempt.**
    - *Rollback to the serving implementation.* `roll_back_slot` checks, after
      the slot, the implementation and its contract version, whether the named
      implementation is the current activation; if it is, it returns that
      Activation and records nothing, without the verdict check. A serving
      implementation that lacks a verdict over a grown corpus (A04 rule 7) is
      therefore named, not refused (A04 rule 5: "Naming the implementation that
      is already current returns the current activation and records nothing").
    - *Runs to recover, in store order.* `RunsByStatus` names a set of
      statuses (`statuses: tuple[RunStatus, ...]`, non-empty, no repeats) and
      answers the runs of any of them oldest first in store order: `store`
      merges one `list_run_rows_by_status` per status by store position, as it
      merges a page's set filter (decision 23). `runs.recover_running_runs`
      asks once for `running`, `awaiting_approval` and `pending` (A14 rule 5,
      A19 rule 3); a store position stays the store's fact.
    - *The shown effect attempt.* `ShownRecords.effect_attempts` is
      `tuple[ShownEffectAttempt, ...]`: every field of the EffectAttempt, its
      inputs as `ShownPort` through `show_port_refs`, so an agent receives a
      `personal_data` input only as digest and class (A07 rule 4). `RecordSet`,
      the store's answer, keeps the record itself.
    - *A port named twice in a trial case* (Stage 8.1 note repair N07): the
      case is refused, never one of the two values kept silently.

## Decisions closed before the first Route B (2026-10-10)

The `semantic_runtime` fixture review (code-factory PR #51) found that the
Factory's emitters contradict decision 22 and that the release, the entry
point and the store's directory names were nowhere written. The owner decided
each on 2026-10-10.

25. **Release v1 pins, the entry point and the store layout.**
    - *pydantic.* The Factory emits `models` as pydantic models and the store
      repository's JSON columns through pydantic (SPEC_STANDARD §6.3); the
      kernel therefore imports the standard library and pydantic, nothing
      else. `imports.third_party` stays empty: the emitters import it, no
      generated module names it. Decision 23's key-column form is that of
      this pinned pydantic.
    - *What the release pins* (A20 rule 3), as `data_provider` constants:
      `RELEASE_SANDBOX_INTERPRETER` "CPython 3.12.3", `RELEASE_BWRAP_VERSION`
      "0.9.0", `RELEASE_PYTHON_DEPENDENCIES` {pydantic: 2.12.5} — the versions
      of the owner's host on 2026-10-10 — and `SANDBOX_RUNTIME_PATHS`
      ("/usr"), the only host paths `execute_function` binds read-only. The
      sandbox is the security boundary, so `probe_sandbox` stops the start when
      `bwrap --version` or the probe's interpreter differs from these. `git`
      2.43.0 is recorded here only: it reads manifests and bounds no sandbox,
      and the kernel does not check it.
    - *Entry point.* The host starts the kernel as
      `python -m cabinet_kernel.surface <config_path>`; run as a script, the
      surface module calls `serve_kernel` and exits with its status.
    - *Store layout.* The content-addressed area is
      `STORE_VALUE_AREA_DIRECTORY` ("values") with a value's bytes named by
      its digest, the spool area `STORE_SPOOL_AREA_DIRECTORY` ("spool") with
      one directory per `run_id`, both directly inside `data_directory`.
      The exchange area (A23, 2026-12-07) is `STORE_EXCHANGE_AREA_DIRECTORY`
      ("exchange"), also directly inside it: `open_store` makes it and
      names its full path in `StoreOpened.exchange_area`, and
      `probe_sandbox(exchange_area)` empties it before the probe and keeps it
      for every later `execute_function` of the process.
    - *Smaller points.* An answer writes a field that is None as `null`,
      never omitting it; `probe_sandbox` looks for `bwrap` on the process's
      `PATH`; the fixture's one wrapper process between the kernel and
      `bwrap`, and its way of obstructing a cleanup, are accepted as test
      harness; `RUNTIME_SURFACE.md` is corrected (`ShownComposedFlowVersion`,
      `token=None`, `raw`, `run_spool`, the default page size).

## Decision closed for the clock (2026-10-10)

The first Route B stopped at `clock`: the Factory's time-source gate refused
the generated module with `clock_representation_mismatch`, because the
`kernel_now` note asked for a private reader function and SPEC_STANDARD §6.8
wants the operation that samples the clock to return the instant itself — no
generation could pass. The Factory then closed the gap that let `clock` be
generated at all (code-factory PR #57): every module `rules.time_source_policy`
grants a host clock is an executable boundary produced by a deterministic
backend (§6.9), whatever `single_host_source` says. The owner decided on
2026-10-10 to bring the kernel to Route B on that form, as Cabinet Flow did
(its A25, which A19 reuses).

26. **The clock is emitted, not generated.**
    - `clock` owns exactly `kernel_now() -> KernelInstant` and
      `monotonic_ns() -> int`, lowered by the Factory's `python_host_clock_v1`
      from `70_system_clock_closure.json` (`system_clock_backend/v3`);
      `rules.time_source_policy` names `clock` the single host source of both
      clocks. The module has no notes: its code is fixed by the policy (one
      `time.time_ns()` sample floored to microseconds, one raw
      `time.monotonic_ns()` sample).
    - `monotonic_deadline` and `MonotonicDeadline` are withdrawn. A bounded
      wait reads `monotonic_ns` once at its start; its deadline is that
      reading plus the bound in nanoseconds, held in a local variable of the
      waiting function only and never stored (A19 rule 2); the wait has
      passed when a later reading reaches it, and the time left is the
      difference rounded up to whole milliseconds (convention 15).
      `sandbox.execute_function` and `service_invoker.send_prepared_request`
      each bound one wait this way.
    - Tests still replace the clock module as a whole (A19 required tests);
      fixing its monotonic source fixes `monotonic_ns`.

## Decision closed for the surface's imports (2026-10-10)

Route B on decision 26 stopped at `surface`, the last generated module: its
candidate imported `BaseModel` from pydantic, as the `serve_kernel` note
allowed ("like every kernel module it imports nothing outside the CPython 3.12
standard library except pydantic"), while decision 25 left
`imports.third_party` empty, so the Factory's `unknown_top_level_import` gate
refused it. The note and the declared imports said two things; the owner left
the call to the agent.

27. **The surface names pydantic; no other generated module does.**
    `surface` declares `from pydantic import BaseModel`
    (`imports.third_party_by_module`): it builds the published `inputSchema` of
    each operation from its request model and writes every answer model as
    JSON (decision 22), which needs to recognise a model class, and the
    Factory's static gates forbid recognising it by reflection
    (`getattr`/`hasattr`). Every other generated module reaches pydantic only
    through the models it imports. Decision 25's "no generated module names
    it" holds for every module but the surface; its pin is unchanged.

## Decisions closed by the State 7 contradiction round (2026-10-10)

The State 7 round-02 (`questions/state7/round-02/summary.json`) read the prompt
the Factory builds for each generated module and judged 36 topics blocking: two
passages of one prompt that a generator cannot both satisfy. The owner left
every technical call to the agent. Each topic was checked first; 31 are
contradictions and are removed by the smallest edit of the text that owns them,
5 are a general rule whose exception is already written beside it and are left
as they are. No text of States 2–5 changed: every contradiction was in a note,
or between a note and a State 6 signature, and each edit aligns the note with a
rule States 2–5 already state. The exact text is in `80_notes.md`; the
contradiction gate is `questions/state7/round-02`.

28. **The State 7 contradiction round.**
    - *canonical_values T3, not a contradiction.* `fit_port_value` judges list
      elements one by one "within one check", and its size note takes a value
      port's canonical JSON "as the whole value even for cardinality many": a
      `many` value is one JSON array (decision 12), so its size check judges no
      element, and the size note states that exception in its own words.
    - *store T1, T4, T9.* `page_records` asked for a whole list and a find at a
      position "for every listed type", which read as every record type, while
      the port has none for StoredValue and SpooledFile (only lookups by digest,
      attempt or run). It now names the fourteen types `list_records` lists
      (decision 20); activation, flow_activation, stored_value and spooled_file
      are never paged — the surface refuses them — and as `record_type` raise
      `InvalidRequestError` before any read. Decision 23's port is unchanged.
    - *store T2.* `open_store` kept the value files a StoredValue "and a file
      fixture record" names, but no fixture record exists: a trial case's file
      fixture is a file-carriage StoredValue (M21), so the digest lookup it
      gives covers every kept file. The note now says so.
    - *store T3.* The lock was taken on a lock file inside `data_directory`
      before the privacy and link checks, while a failed check "creates
      nothing" (State 5, `open_store`). The lock is now taken on
      `data_directory` itself, opened as a directory without following links,
      so no check can leave a created file; A18 rule 1's "an exclusive lock in
      the data directory" holds, and the lock file leaves the list of files the
      store creates.
    - *store T5.* "Only the status and decision fields" change contradicted the
      lifecycle fields the same function updates (outputs, waiting points,
      times, resumptions). The boundary now names the lifecycle fields
      `record_change` lists, a run's resumptions added there; State 5's "an
      entity's lifecycle fields change in place" is the rule.
    - *store T6, not a contradiction.* "A relation that finds nothing answers an
      empty RecordSet" is the general rule; the validation note of the same
      function writes its one exception, `ActivationBeforeRun` finding no
      activation, which is a broken invariant (a run starts only under an active
      version), not an empty relation.
    - *store T7.* An over-ceiling `spool_file` at a position a SpooledFile
      record names was both refused-and-cleaned and `StoreInternalError`. The
      position check now comes first and removes nothing; the ceiling refusal
      then removes only the attempt's files, none of which a record names, the
      attempt being the element's next (A11 rule 1).
    - *store T10.* `record_change` returned records "with every store position",
      but a store position is not a field of a record (decision 23). It is now
      returned only where it is the identity, of an Activation or a
      FlowActivation.
    - *sandbox T1.* The isolation note allowed no host path but the exchange
      directory, while the next note binds `SANDBOX_RUNTIME_PATHS` read-only
      (decision 25). The note now names both, as A03 rule 1 does ("no host
      directory is mounted except the read-only runtime and that exchange
      directory"); decision 25 is unchanged.
    - *sandbox T2.* "A many file port as the list of its bytes" now says a
      `FileListPayload` whose `contents` is the tuple of its files' bytes.
    - *sandbox T4.* `probe_sandbox` returns None only when every check of its
      validation note holds, the version and interpreter checks of decision 25
      included.
    - *service_invoker T1.* "Read at most to the ceiling, a longer body being
      over it" could not detect a longer body. The body is now read to one byte
      past `service_response_bytes_max`, that byte arriving meaning over the
      ceiling, as `resolve_service_credential` already reads its secret; the
      credential search and an output-less binding read the same way.
    - *service_invoker T2.* A credential header named `host` would have given a
      second Host header. The header note now states that the credential header
      is never a name of `KERNEL_SET_HEADER_NAMES`: an installation holding such
      a credential refuses to start (A09 rule 1) and credentials do not change
      until restart.
    - *functions T1.* `contract_version_id` was computed before the bound
      checks, from a `ResourceBoundsRequest` that may hold None while
      `ContractVersionContent` needs `ResourceBounds`. The identity is computed
      when every bound is given; a request that omits one equals no stored
      version, computes no identity and is refused by the bound check. A01
      rule 4 and A20 rule 4 (an equal existing version returned even under a
      lowered ceiling) are unchanged.
    - *bindings T1.* `check_installed_instances` checked the credential header
      name for every service, and also said a service with no selected instance
      "fails nothing here". It now fails no check that reads the manifest; the
      header-name check, which reads none, applies to it (A09 rule 1).
    - *effects T1, T2, T3.* `send_under_authority` had to write the element's
      input PortRefs and build the idempotency key from input values, with
      neither among its arguments nor in `ElementRef`. The signature gains
      `inputs: tuple[PortRef, ...]` (an internal function; no State 5 text
      names it); `reach_operation_element` passes the inputs it was given, and
      the key reads each key field's StoredValue bytes (a key field is a value
      input, A08 rule 5).
    - *effects T4.* A pre-send failure's `ended_at` was "the time of the check"
      against the module rule "the moment the outcome change is built". It now
      follows the rule: `started_at` when the checks began, `ended_at` when its
      RecordOperationFailureChange is built (A19 rule 1).
    - *effects T5, T7.* `authority` may be None and `SendResult.attempt_status`
      may be None, while a non-read send writes both into fields that need a
      value. Both are None exactly for a `read` binding: `reach_operation_element`
      sends a non-read binding only with the authority found, and
      `send_prepared_request` sets the attempt status for every other class. A
      non-read send given either as None is a broken invariant,
      `StoreInternalError`, nothing sent.
    - *effects T6, T9.* The execution copied the SendResult outcome and one
      output per port even when storing the outputs turned the outcome into
      `contract_violation`. Its status, detail and outputs now come from the
      outcome after storing: `value_too_large` for an output over the stored
      value ceiling, no detail for a spool refusal (A09 rule 7: an answer
      refused only by the spool ceilings keeps no `failure_detail`), outputs
      only when succeeded (A13 rule 3: an element that does not succeed keeps
      no output).
    - *effects T8.* A binding port's `disclosure_class` is optional in the type,
      but StoredValue and SpooledFile need one. The note now states that every
      binding port has a class, a proposal without one being refused (A08
      rule 5, M01).
    - *runs T1.* A produced flow output needs a `value_id`, while a mapped
      node's file output is a SpooledFilesRef. A flow output is never of file
      carriage (A05 rule 7), so a file list reaches only node inputs and every
      produced flow output is a StoredValuesRef; the notes now say so.
    - *runs T2, T3.* `start_run` takes `PortPayload`, file forms included, but
      fits every input as a JSON candidate and stores it as a value. Every flow
      input is of value carriage (A05 rule 7): a file payload is refused at the
      carriage check, naming the port, before a candidate is built.
      `handle_start_run` builds only `JsonPayload`, so no answer changes.
    - *runs T5, T7, not contradictions.* After each function element runs
      writes the element's execution with the records it made non-executable,
      and a failed element of a mapped node does not stop the next one; the
      `cleanup_failed` note of the same function writes its exception in full
      ("that one execution … execute and reach nothing more … raise
      StopRequiredError"), which A03 rule 7 and State 3 "Unconfirmed cleanup"
      require.
    - *runs T6.* "No record of its own holds" a mapped node's file output, yet
      over an empty list the node's one NodeExecution holds every output as an
      empty list. The note now says what A13 rule 6 says: a non-empty list is
      derived from its elements, an empty one is named by the node's one
      NodeExecution without `map_index`.
    - *surface T1.* The start sequence propagated an exception "unchanged with
      the step named in its reason". The exception now propagates unchanged and
      `run_start_sequence` writes the failing step's name to standard error
      first; `serve_kernel` adds the reason. State 5 (`serve_kernel`: "the
      failing step and its reason on the host's standard error") is unchanged.
    - *surface T3, not a contradiction.* The first `answer_request` note orders
      the checks of a catalogue operation; the method note writes the
      exception: `initialize`, `ping` and `tools/list` answer after the size and
      token checks, and only `tools/call` "then pass[es] the remaining checks of
      the first note", as decision 22 ("checked in A16 rule 1 order — size,
      then token — before its method is read") decides.
    - *surface T4.* A file-carriage StoredValue's `media_type` is optional in the
      type while `ShownFile` needs one. Every such value has its port's one
      media type (decision 18); one without is a record that cannot be read,
      `StoreInternalError`.
    - *surface T8.* The note listed "JSON texts" among texts never
      "interpreted", while the surface canonicalizes them. A16 rule 5 lists
      purposes, code and names only; the note now does the same and says a
      JSON text is data parsed only as JSON, by `canonical_bytes` and the
      schema check that judges it, never evaluated or executed.

### State 7 round-03 (2026-10-10)

Twelve contradictions remained; eleven are removed by wording, one was a
misreading (`FileFactsRef` is in the IMPORTS of `functions`):

- An exception written in another note is now stated at the general rule it
  narrows: `read_records` (ActivationBeforeRun raises), `advance_run`
  (`cleanup_failed` stops the run), `answer_request` (initialize, ping and
  tools/list name no catalogue operation).
- `record_change`: ResolveAttemptChange sets the AttemptStatus member named
  like the AttemptResolution; a change's StoredValues take their positions
  before every other record it writes.
- `remove_run_spool`: a link inside the spool raises StoreInternalError with
  nothing removed, as everywhere under the data directory (A18 rule 2).
- `issue_contract_version`: a Port's value_schema is JSON text; a file port's
  is `{}`. `add_trial_case`: value_digest is content_identity of a BytesContent.
- `reach_operation_element`: a non-read binding with no authority requests the
  approval and sends nothing. `send_under_authority`: a read binding has no
  attempt to stay applied. `execute_function_element`: spool_file's refusal
  has already removed the attempt's files.

### State 7 round-04 (2026-10-10)

Four more, by wording: `prepare_request`'s digest ignores the multipart
boundary the description leaves out; `find_send_authority` takes the oldest
approval among those that count; the empty mapped list's StoredValue of `[]`
is written and named by its one NodeExecution (A13 rule 6); a kernel
exception's message holds no secret, so `translate_failure` may show it.

### State 7 round-05 (2026-10-10)

Three more, by wording: the statuses a variant writes or sets are the
module's, like positions and by-fields; store_position is a field exactly
where it is the identity (Activation, FlowActivation); a mapped output's array
takes the port's stored schema as items, so a many port nests arrays.

### State 7 round-06 (2026-10-10)

Two more: the closed inputSchema rule maps `X | None` to
`{"anyOf": [the schema of X, {"type": "null"}]}`, so what is published admits
the null a request may carry (the 8.1 remark "Published inputSchema and null",
decided); an end of stream is a transport failure only before the response is
complete — a body delimited by the connection's close is complete at it.

### State 7 round-07 (2026-10-10)

Six more, by wording: lifecycle fields are those the model declares (a
resolution sets status and resolved_by and records no time); attempt_number
comes from the change, the element's next number the caller read and spooled
under; a failed change's unnamed spool file stays until replaced or its run's
spool is removed, and recover_running_runs removes ended runs' spools
(A18 rule 4); the general per-element progress change excepts cleanup_failed;
ended_at is the draft's; a waiting operation element is not reached again.

### State 7 round-08 (2026-10-10)

Two more: round-07's wording moved attempt_number to the change, against the
derivation note that has record_change compute it — it is the module's again,
and a caller spooling first reads the same next number; a start failure writes
a kernel module's own reason, which holds no secret, and only the type of an
exception no kernel module raised.

### After Route B on decision 28 (2026-10-10)

Route B stopped at `effects`: its candidate computed a value's digest as
`content_identity(BytesContent(...))`, the rule round-03 had written for
`add_trial_case` only, and BytesContent was no import of `effects`. Every note
that publishes a value with `put_value_bytes` now states the one rule —
value_digest is content_identity of a BytesContent holding the bytes, value_id
content_identity of the StoredValueContent — so every such module imports
BytesContent (`flows`, `functions`, `effects`, `runs`).

### After Route B on the value-digest rule (2026-10-10)

The link of `functions` found `contract_version_id` possibly None where the
change is built: the round-02 fix computed the identity only when every bound
was given and left an omitted bound to a later check. An omitted bound is now
refused right after the purpose rule, before any identity is computed; an
existing equal version is still returned before the ceiling checks (A01
rule 4, A20 rule 4). The other link finding was the linker's (code-factory
#67).

## Decision closed at the first verification (2026-10-10)

The first Route B to reach verification deployed all fifteen modules; the
kernel stopped in its start sequence for two reasons the texts left open.

29. **The sandbox root and the manifest path.**
    - *Root links.* Binding only `SANDBOX_RUNTIME_PATHS` ("/usr") leaves a
      usr-merged host's interpreter unable to start inside bubblewrap (its
      loader is named under `/lib64`; `execvp ... No such file or
      directory`). `SANDBOX_ROOT_SYMLINKS` — `/bin`, `/lib`, `/lib64` to
      `usr/bin`, `usr/lib`, `usr/lib64` — are made inside the new root by
      `execute_function` and by `probe_sandbox`'s interpreter run. They are
      links in bubblewrap's own root, not host paths, so A03 rule 1's
      "no other host directory" holds.
    - *Manifest path.* `read_service_record` reads
      `git -C manifest_location show <revision>:./<service_id><suffix>`: a bare
      `<revision>:<file>` names a path from the repository's root, which is not
      `manifest_location` (decision 8 puts the manifest in a directory of the
      repository).
    - *Interpreter path.* The interpreter started in the sandbox is
      `os.path.realpath(sys.executable)`, the kernel's own CPython by its
      resolved path, which must lie under `SANDBOX_RUNTIME_PATHS`;
      `probe_sandbox` stops the start otherwise. A launcher path (a virtual
      environment's `bin/python`) is never bound into the sandbox; the second
      verification run found the generated probe starting it and printing
      nothing.

## Decisions closed at the second verification (2026-10-11)

Route B run 10 generated, linked and deployed all fifteen modules; the
witnesses stopped it. With six preview patches that remove the start and
infrastructure layers (code-factory `analysis/cabinet-kernel-preview-20261011`,
`projects/cabinet_kernel/analysis_preview_20261011/`), the witnesses gave 60
passed, 70 failed. Each failure was traced to the text the generator read
(the module prompt of `factory_slice_workbench.module_prompts`); where the
text was silent, ambiguous or contradicted a witness, it is decided here. The
generated code itself is never repaired: the package is regenerated from these
texts. The owner left every technical choice to the agent on 2026-10-11; each
item names the module, the witnesses, what the text said and what it says now.

30. **The second verification: sandbox layers, identity reads and the run's
    derivations.**

    *Layers the preview patches removed (patches 2–6).*

    1. *Descriptors reach the sandbox by inheritance* (`sandbox`, every
       witness that executes a function). The trap channel's write end — and
       the `--info-fd` pipe of item 18 — reaches bubblewrap through
       `subprocess` `pass_fds`, and bubblewrap keeps an inherited descriptor
       open for its child. bubblewrap has no option that names a descriptor
       to keep; the generated `--preserve-fds` does not exist and stopped
       every execution. Was: the note was silent on how the channel crosses.
    2. *Every limit is set by the runner, inside the namespace* (`sandbox`;
       A03 rule 5 edited). The runner sets address space, the file size in the
       scratch and `RLIMIT_NPROC` inside the sandbox's user namespace, before
       the code is loaded, soft and hard alike; the code holds no capability,
       so it cannot raise one. The process limit is `process_count + 1`: the
       one is the task bubblewrap's init would be — with the runner as the
       namespace's init (item 18) it is the margin that keeps this outer bound
       above the audit hook's exact count. Set by the parent, that limit
       counts every process of the kernel's user on the host, and bubblewrap
       cannot create its namespace (`EAGAIN`). The parent keeps, from outside,
       the wall deadline and the output count. The scratch bound is the host
       kernel's file-size limit on every file the code writes (the runner
       ignores SIGXFSZ, so the write fails with EFBIG); the exchange directory
       as a whole has no separate bound in this release. A total watched
       while the code runs depends on when it is read (State 2 round 114), and
       one measured at the end left open whose files count and what a failed
       measurement gives (round 115); A03 rule 1 now says the bound is per
       file. Only EFBIG is a scratch hit; exhausted host storage (ENOSPC,
       EDQUOT) is an ordinary error, and code killed by SIGXFSZ after
       restoring its default exited abnormally — both `crashed` (round 116).
       From round 118 A03 rule 5 states only the decision — which limits,
       set inside before the code loads and beyond the code's power to raise,
       an unsettable limit `crashed` — and the mechanics stand in the
       `execute_function` notes: each round of 109–118 asked one level deeper
       about mechanics written into State 2 itself (signals, host storage,
       partial writes), which the method answers in notes (QUESTIONS.md, "A
       gap no passage speaks to"). A runner
       that cannot set a limit exits before loading the code and the execution
       is `crashed`; the start probe runs the same runner with the current
       ceilings, so such a host never starts the kernel, and an earlier
       contract version's larger bounds (A20 rule 4) are set when it executes,
       `crashed` where the host refuses them. Was: A03 rule 5 and the bounds
       note had the parent set "address space, processes" from outside. This
       refines A03 rule 5 (State 2), which reopens the rounds of States 2–5.
       History: rounds 109–110 (State 2) and 116–117 (State 5) first kept
       address space and file size with the parent; a limit the parent could
       not set then needed its own path — no environment, its own resources
       used — and every round found a new gap in it. With every limit in the
       runner there is one path: the environment is created, the code is not
       loaded, `crashed`.
    3. *How the runner installs a trap* (`sandbox`). An attribute of a module
       is replaced with `setattr` on the module. A method of a class or of a
       built-in type (`datetime.datetime.now`) is replaced by setting, on the
       class's module, the class's name to a subclass that defines the
       trapping method. The `__dict__` of a type is read-only and is never
       written; the generated `owner.__dict__[name] = …` raised before any code
       ran. The runner's source is a string the sandbox module writes into the
       exchange directory and the Factory's static gates do not read, so
       `setattr` is allowed there only; the note says that the sandbox
       module's own code calls none of `setattr`, `getattr`, `hasattr`,
       `delattr` and `vars` (the Factory's `reflective_attribute_access`
       gate), and it names no constant the slicer cannot import (the limits
       are named in words, not as `RLIMIT_*`, SPEC_STANDARD §15.3).
    4. *A request fits its model in JSON mode* (`surface`). The fit of
       `answer_request` is the request model's `model_validate_json` over the
       JSON text of the canonicalised arguments, `strict=True`. Strict
       validation of Python objects refuses an enum given as its value string
       and a tuple given as a JSON array, which is how every request carries
       them: every call with an enum or a list was `invalid_request`.
    5. *The store decides a missing identity; its caller names how*
       (`store` and its callers; models `MissingRecord` and the field
       `when_missing` of `RecordsById`, `RecordsByPosition`, `RecordsByAttempt`
       and `SpooledFilesByKey` added; State 5 "Relations of
       `store.read_records`" and its Errors edited). Every identity query
       carries `when_missing`: `omit` answers the records found;
       `unknown_reference` raises `UnknownReferenceError` naming the first
       missing identity in the order given; `internal_error` raises
       `StoreInternalError` the same way. A caller passes `unknown_reference`
       for an identity its own caller named, `internal_error` for one a stored
       record names, and `omit` only when it asks whether a record exists; it
       never checks the answer for absence itself. Was: the `read_records`
       validation note raised `UnknownReferenceError` for every missing
       identity, while the generated callers read existence from an empty
       answer — `compose_flow_version` (does the flow, the version exist?) and
       `recover_in_flight_attempts` ("finds no NodeExecution") need exactly
       that — so the start stopped in `recover_in_flight_attempts` and an
       unknown approval or grant ended the process `internal_error`.

       Why the decision stays in the store (owner's review, 2026-10-11): the
       first draft of this item had every identity read omit and every caller
       raise on an empty answer — the same absence check written in six
       modules, which is the store's decision leaking to its callers. With
       `when_missing` the absence rule stands once, at the store's boundary,
       and each caller states only its intent. Every identity read of the
       run-10 package was classified (24 calls; the other read_records calls
       are relations):

       | caller (module) | query | `when_missing` |
       |---|---|---|
       | `decide_effect_approval`, `revoke_standing_approval`, `resolve_unknown_outcome` (effects) | by id / by attempt | `unknown_reference` |
       | `read_run`, `cancel_run`, `release_run`, `resume_run`, `advance_run`, `continue_after_approval`, `continue_after_resolution`, `capture_failed_execution` (runs) | by id / by attempt | `unknown_reference` |
       | `read_flow_version`, `active_flow_version` (flows) | by id | `unknown_reference` |
       | `read_slot`, `read_contract_version`, `read_implementation`, `add_captured_trial_case`, a spooled file a request names (functions) | by id / spooled files | `unknown_reference` |
       | `read_binding` (bindings) | by id | `unknown_reference` |
       | `handle_read_fixture_file`, `handle_read_spooled_file` (surface) | by id / spooled files | `unknown_reference` |
       | `show_port_refs`, a trial execution's class (surface); stored values and spooled files a PortRef names (runs); constants a version names (`prove_version`, flows) | by id / spooled files | `internal_error` |
       | `compose_flow_version` (flows): the flow and an equal version | by id | `omit` |
       | `recover_in_flight_attempts` (effects): the attempt's NodeExecution | by attempt | `omit` |

       Witnesses: `kernel_a16_owner_only_actions_refuse_agents` (an unknown
       approval and grant ended the process `internal_error`, then
       `kernel_a19_request_cannot_supply_time` found it gone),
       `kernel_a11_restart_turns_in_flight_unknown`,
       `kernel_a14_restart_in_flight_becomes_unknown`,
       `kernel_a14_recovery_completes_before_surface` (the start stopped in
       `recover_in_flight_attempts`).

    *Texts the witnesses found silent, ambiguous or contradictory.*

    6. *A flow endpoint is the node `""`* (`runs`; M15 edited). A05 rule 2
       names the flow's own inputs and outputs by the empty node id; the runs
       notes did not, and the generated `runs` compared `from_node` with the
       `flow_id`, so every node fed by a flow input was recorded
       `skipped_by_guard` and nothing was sent. 39 witnesses — A09 (8), A10
       (7), A14 (5), A17 (4), A11 (3), A08 (2), A07 (2), A15 (2), A19 (2), A04,
       A12, A13 `next_node_min_node_id`. Now the `advance_run` readiness note
       and M15 say it. The empty string is reserved for these endpoints: no
       node has it as its `node_id`, and `compose_flow_version` refuses a node
       that does (State 1 round 48: otherwise an edge naming that node could
       not be told from a boundary edge; A05's composition refusals
       name it first, State 2 round 109).
    7. *Every schema keyword is optional* (`functions`, `canonical_values`;
       decision 2). `issue_contract_version` required `type`, so a closed set
       `{"enum": [...]}` — the guard schema of A05 — was refused
       `value_schema`. Decision 2 and both schema notes now say each keyword
       is optional, `type` included. Witnesses:
       `kernel_a05_exclusive_guards_share_input_port`,
       `kernel_a05_same_guard_value_edges_refused` and the A13 guard
       witnesses.
    8. *A guard value is canonical JSON text* (`flows`). The proof compared
       the guard value text `"new"` with the decoded enum member `new` and
       refused every guard. The `prove_version` phase-4 note now says the
       guard value is a member when it equals, as text, the canonical JSON of
       an enum member or of the const. Same witnesses as item 7.
    9. *A derived StoredValue is written before it is read* (`runs`). A
       mapped element's own value and a mapped node's value list were checked
       with `fit_port_value` (through `read_value_bytes`) and executed before
       the change that writes them, and `read_value_bytes` knows only written
       StoredValues: every mapped node failed `unknown_reference`. The fit
       note now says such a StoredValue is written in a RecordRunProgressChange
       without executions before it is checked or handed on.
       `kernel_a13_failed_input_gives_upstream_failed`.
    10. *Non-execution records follow written records* (`runs`). One note put
        the `skipped_by_guard` and `upstream_failed` records an element
        determines into that element's change, another into "its next"
        change; the code derived them in the element's change from guard
        values not yet written. They are now derived from the written trace
        and go into the next change. `kernel_a13_guard_skip_transitive_run_succeeds`.
    11. *A guard skip is per input port* (`runs`; M15 edited). A13 rule 4
        speaks of an input port all of whose edges are disabled; the note
        said "every edge into it" and M15 "every incoming edge" of the node,
        so a node with one disabled and one live input was never concluded.
        `kernel_a13_upstream_failed_wins_over_skip`.
    12. *A run that fails keeps its produced outputs* (`runs`). The final
        change "carries the produced flow outputs"; the code carried them only
        for `succeeded`. Now "whether the run ends succeeded or failed", and
        an output reached by an edge straight from a flow input is that
        input's StoredValuesRef (A13 rule 3; the code raised on it).
        `kernel_a13_any_failure_ends_run_failed`,
        `kernel_a07_agent_gets_personal_data_as_digest` (its first failure).
    13. *An operation element's state is its conclusion* (`runs`). The code
        read an operation node's state from NodeExecution statuses, which stay
        `outcome_unknown` after a resolution, and never saw an element waiting
        for approval, which has no NodeExecution: it re-selected that node
        forever and never reached the nodes after it, and listed no waiting
        point for a mapped element. The notes now say: the state comes from
        `operation_element_conclusion`; a node none of whose unconcluded
        elements can execute is not ready and the next is selected; a mapped
        operation node's elements are the positions of its delivered list.
        `kernel_a13_resolved_unknown_conclusion`,
        `kernel_a13_advance_only_inside_request`,
        `kernel_a11_applied_no_outputs_succeeds_one_execution`,
        `kernel_a11_applied_with_outputs_fails_element`,
        `kernel_a15_one_record_per_conclusion`,
        `kernel_a10_approval_scoped_per_element`,
        `kernel_a14_resume_leaves_other_waits_untouched`.
    14. *A constant's bytes are its canonical_json as given* (`flows`). The
        code called `.encode()` on the `bytes` of `ConstantInput.canonical_json`
        and every composition with a constant ended `internal_error`. The
        `compose_flow_version` note now names the bytes.
        `kernel_a10_grant_bound_to_flow_version`,
        `kernel_a06_new_version_inherits_nothing` (its first failure).
    15. *A FlowConstant names a StoredValue* (`runs`; M16 edited). M16 said
        "value: a StoredValue", the field is `value: str`, and only `flows`
        was told it holds the value_id; `runs` read it as JSON text and
        published it again with the port's class. Now `runs` delivers a
        StoredValuesRef naming that value_id. Same witnesses as item 14.
    16. *A current implementation is not activated again* (`functions`). A
        new admitted verdict set `activate` true even for the current
        activation (A04 rule 4: "nothing is recorded"); the note's colon read
        as unconditional. `kernel_a04_rollback_requires_current_verdict`.
    17. *Canonical bytes parse again to themselves* (`canonical_values`;
        decision 1). `1e20` is written `100000000000000000000` by JCS, and
        that text was refused as an integer outside ±(2^53 − 1), so a value
        canonicalised by `answer_request` failed when `handle_start_run`
        canonicalised it again. An integer that an IEEE double holds exactly
        is that double; only one it cannot hold is refused.
        `kernel_a12_start_inputs_exact_and_valid`. This widens what is
        accepted: `9007199254740992` (2^53) was refused and is now a number.
    18. *The runner is the namespace's init; a kill reaches it, not the
        launcher* (`sandbox`). bubblewrap returned while processes of its
        namespace were still exiting, and a wall-deadline kill of
        bubblewrap's process group also killed the launcher, so an execution
        could be neither confirmed reaped (A03 rule 7) nor observed. bubblewrap
        now starts with `--as-pid-1`, the deadline kill sends `SIGKILL` through
        a pidfd to the init bubblewrap reports on `--info-fd`, and every process
        counts as reaped once bubblewrap has exited.
        `kernel_a03_deadline_and_limits_classified`; also the intermittent
        `kernel_a03_fresh_env_no_network_no_host_mounts`. Needs a run on the
        owner's host (non-root user, its kernel's pidfd and user-namespace
        accounting).
    19. *The code sees exactly the release environment* (`sandbox`).
        bubblewrap sets `PWD` after `--clearenv` and CPython's C-locale
        coercion sets a locale variable, so the code saw three variables. The
        runner now sets `os.environ` to `SANDBOX_ENVIRONMENT` before loading
        the code. `kernel_a03_env_holds_only_hash_seed`.
    20. *A waiting point lags when its reason changed* (`runs`). After a
        restart recovery turned an approved element's in-flight attempt
        `unknown`, the stored `owner_approval` point was kept because the
        element still "waits". The recovery note now compares the reason.
        `kernel_a11_restart_turns_in_flight_unknown`.

    *Contradictions State 7 round 24 found in the prompts of these items*
    (wording only, no decision changed): every `setrlimit` limit is set by the
    runner (item 2, as it now reads); the code never sees a variable outside
    `SANDBOX_ENVIRONMENT`, which the runner sets (item 19), whatever bubblewrap
    and the interpreter add before it; the scratch ceiling bounds each file
    (the runner's file-size limit; item 2 removed the directory total);
    a refused verdict returns no Activation (item 16); a guard value is a
    member when its UTF-8 bytes equal `canonical_bytes` of the member's JSON
    (item 8); the write-before-delivery rule of item 9 covers the values runs
    derives and no NodeExecution names — a mapped element's value and a
    non-empty mapped node's array output — while a value a NodeExecution names
    as an output, the `[]` of a mapped node over an empty list included, is
    written with that NodeExecution (round 25 corrected round 24's wording,
    which had excluded every output); the array is written before its
    first delivery — after its size is measured, before the receiver's fit
    check — so a misfit leaves it written and undelivered (round 26).

    *Not changed here.* Three witnesses send to a service the installation
    gives no credential (`kernel_a06_new_version_inherits_nothing`,
    `kernel_a07_agent_gets_personal_data_as_digest`,
    `kernel_a07_preview_hides_personal_data_from_agent`); A17 rule 2 and its
    own witness `kernel_a17_credential_resolved_per_request` decide that such
    a request fails `credential_unresolved`. One witness composes a flow whose
    function node `e_photo` has an output no edge takes
    (`kernel_a15_node_execution_immutable`), which A05 rule 1 phase 9
    refuses. The decisions stand; the witnesses are reported for review. Four
    witnesses compare an answer's list with `()`
    (`kernel_a14_resume_resends_unreachable`,
    `kernel_a14_cancel_empties_spool_keeps_trace`,
    `kernel_a15_spool_file_ceiling`, `kernel_a15_spool_run_ceiling`): the
    fixture returns every JSON array as a list, while RUNTIME_SURFACE.md
    returns the output model, whose sequences are tuples; that is the
    fixture's (code-factory `factory/cabinet-kernel-fixture-verify`).

## Decision closed at the third verification (2026-10-11)

31. **The third verification: seven texts made direct.** Route B run 11 on
    decision 30 generated every module; with the linker fixed (code-factory
    #74) and the tuple rule in the prompt (#75), `runs` regenerated, the
    deployed kernel did not start: the probe execution crashed. On a copy
    with seven fixes written as the texts below say, the witnesses gave 130 of
    130 (from 0, then 112, 122). Each item names what the generated code did.

    1. *A trapped path is a method when its owner is a class* (`sandbox`). The
       runner subclassed only the trapped class and set
       `datetime.datetime.now` on the built-in type, which raised before any
       code ran: every execution crashed, so the kernel never started. The
       trap note now chooses the way per path by the object before its last
       dot.
    2. *A request that does not fit is `invalid_request`* (`surface`). The fit
       raised pydantic's ValidationError, which `translate_failure` answers
       `internal_error`; the note now raises it again as InvalidRequestError.
       Witnesses: a01 caller-supplied identity, a04 verdict only by kernel,
       a16 schema before record read, a17 instance fixed, a19 request time.
    3. *Answer bytes are base64* (`surface`). The note said so; the code used
       `model_dump_json`, which writes bytes as UTF-8. Witnesses: a14 cancel,
       failed spool, cancel owner-only; a15 spool run ceiling, file outlives
       run.
    4. *The runner measures the output count before encoding* (`sandbox`). A
       128 MiB file output was encoded inside the environment and exhausted
       its address space: `crashed`, not `resource_exhausted`. Witness: a15
       spool file ceiling.
    5. *An edge is disabled only after its source concluded* (`runs`). The
       code judged a guard of a source not yet run as disabled and skipped its
       target at once. Witnesses: a13 guard skip transitive, upstream_failed
       wins over skip.
    6. *A resting run carries the outputs produced so far* (`runs`). Only the
       final change carried outputs; A13 rule 7 shows them on a resting run.
       Witnesses: a14 resume resends unreachable, recovery before surface.
    7. *An ElementFailed is failed whatever its status* (`runs`). The
       applied-outputs-unknown conclusion has status `outcome_unknown`, which
       the code's failed list left out. Witnesses: a11 applied with outputs,
       a13 advance only inside request, resolved unknown conclusion.

## Decision closed at the fourth verification (2026-10-11)

32. **The fourth verification: three actions under one name, split by depth.**
    After decision 31 `sandbox`, `runs` and `surface` were generated again.
    `surface` came out clean; `sandbox` and `runs` brought five new defects,
    each against a text the specification already held:

    | module | defect | text the generator broke |
    |---|---|---|
    | `sandbox` | the runner's descriptors moved by `dup2` to 3/4/5 in `preexec_fn`; the probe fails `Bad file descriptor` | `execute_function`: inheritance by `pass_fds` (decision 30) |
    | `runs` | a list element checked by `fit_port_value` through `read_value_bytes` before its StoredValue was written: `unknown_reference` | `advance_run`: "MUST be written … before fit_port_value checks it" |
    | `runs` | the same for a mapped node's assembled list | `advance_run`, the mapped list |
    | `runs` | the guard read from the port the edge leaves by; with `guard_port != from_port` the edge stays undecided and the node is never `skipped_by_guard` | M15: the guard is an output port of the same source node |
    | `runs` | a dead `RecordsById(record_ids=())` at start: `malformed by-id query` | — |

    and one decision left open: `recover_running_runs` introduced a lagging
    waiting point (the element waits for another reason) and in the same
    sentence said that an element whose wait no longer holds is reached again.
    The generator took one for the other and reached again an element that
    after recovery simply waits `outcome_unknown`: a new approval was asked and
    the run stayed `awaiting_approval` instead of `pending` (witness
    `test_restart_turns_in_flight_unknown`).

    *Was.* The owner's rule: when the change of a module brings new defects,
    either a decision is open or several actions hide under one name — the
    depth principle is broken. The note sizes (`global_spec.json`, `notes`)
    confirm it: `sandbox.execute_function` 13 049 characters, 90 % of its
    module; `runs.advance_run` 11 577, half of its module; no other kernel
    operation above 9 000 (`surface.answer_request` is a dispatcher). All five
    defects sit in these two. Each hid three actions: `advance_run` the plan
    of the graph, the delivery of values and the move of the run;
    `execute_function` the launch of the environment, the runner inside it
    and the supervision from outside.

    *Became.* Each action is a deep module with a narrow interface (State 3).
    1. `run_graph.plan_run(run, context, flow_version, trace) -> RunPlan`
       derives, writing nothing, every element's conclusion (an operation
       element's from `effects.operation_element_conclusion`), each edge
       enabled, disabled or undecided, the skip and upstream-failure drafts,
       the next ready node with the source of each input, the waits, the
       status and the outputs. It owns A13 rules 2, 4, 5, 7 and 8, now the
       primary owner of A13. **The guard is read from the `guard_port` of the
       edge's own source node (M15)**, decided only once that node concluded.
    2. `run_values` is the only place where a StoredValue for delivery comes
       into being: `assemble_mapped_lists` builds and measures every delivered
       list of a mapped node, writing nothing; `deliver_input(source, port,
       actor) -> DeliveredInput | InputMisfit` writes what the source still
       needs written in a `RecordDeliveryValuesChange` (a new named store change
       of `record_change`, caller `run_values`, writing only StoredValues) and
       only then checks it with `fit_port_value`. The signature says it: an
       unchecked value does not leave, an unwritten one is not read.
       `empty_list_outputs` builds the empty lists `runs` writes with the
       node's one record; `record_flow_output` writes a produced flow output.
    3. `runs` keeps the lifecycle — start, continue, resume, cancel, release,
       recover, capture, read — and `advance_run` as the loop that asks
       `run_graph`, delivers through `run_values`, executes through `sandbox`
       or reaches through `effects`, and writes the run's progress. Its notes
       are the order of steps.
    4. `sandbox_runner` owns the inside of an execution: `runner_source()` is
       the runner's text, `runner_arguments(launch)` its command line,
       `read_runner_report(message)` the decoding of what it sent. **The
       descriptor numbers reach the runner as arguments and are the parent's
       own: `sandbox` passes them with `pass_fds` and never renumbers one — no
       `dup2`, no `preexec_fn`.** `sandbox` keeps the launch and the
       supervision; its internal `judge_execution(observation, output_ports,
       bounds)` names the outcome from what the parent observed, so
       `execute_function` is one action too. The Factory's reflection gate
       judges calls in a module's syntax tree (`code_invariant_gates.
       reflective_access_findings`), not the contents of a string, so the
       runner's `setattr` stays legal; the module's own code calls none. The
       members of the runner's configuration are not spelled like the data
       symbols they carry (`raise_on_call`, not `trapped_functions`): the
       Factory validator reads such a spelling as a retired table key
       (SPEC_STANDARD 15.11).
    5. **`recover_running_runs` decides each stored waiting point by
       `operation_element_conclusion` of its element**: the same wait stands;
       `ElementWaiting` with another reason rewrites only the waiting point and
       the element is not reached; `ElementWaiting` for `owner_approval` with
       no `approval_id` — an attempt resolved `not_applied` whose fresh
       approval was never requested — and `ElementNotReached` — no
       NodeExecution and no requested approval — are reached again through
       `reach_operation_element`; a conclusion is taken by the advance. Every
       run that derivation leaves `running` is advanced; a run that still
       waits only has its lagging status and waiting points rewritten, and
       nothing of it is reached (as closed by the rounds, below). This agrees with
       A11 rule 4 (the kernel does not ask the service; the element waits as
       rule 2 says) and with A14 rule 5 (an element never sent is reached as
       if for the first time; a run is advanced only when the derivation
       leaves it `running`).
    6. The dead by-id read: every read by identity of the new notes is made
       only when there is an identity to name.

    No rule changed its meaning except the three in bold. Every other text
    moved to the module that owns it and was shortened; the caller names the
    call and checks nothing again. The notes of each operation of `runs`,
    `run_graph`, `run_values`, `sandbox` and `sandbox_runner` are now at most
    5 700 characters (`execute_function` 4 360, `advance_run` 3 331);
    `plan_run` (5 699) is one derivation and `runner_source` (5 398) one
    program, so neither splits further without splitting one action.

    *Why.* The table above and the owner's rule: a generator follows one
    action per name; three actions under one name let it satisfy one and break
    another that the same text states.

    *Closed by the rounds that followed* (State 3 round 97, State 4 round 88,
    State 5 round 127, State 7 round 49):

    7. A13 rule 6 (State 2) no longer names a module: a mapped value list is
       "written when the list is first delivered"; which module writes it is
       State 3's, `run_values`. Recovery is worded as A14 rule 5 (State 2)
       has it: only a run that derivation leaves `running` is advanced; a
       run that still waits is rewritten, nothing of it reached.
    8. `run_graph.plan_run` takes the ports of every node (`NodePorts`), read
       by `runs`; `run_graph` reads no contract version and no binding.
       `MappedList.port` is the declared `Port`, so the list's schema is
       derived from it.
    9. `effects.operation_element_conclusion` is called by `runs` and
       `run_graph`, for a run `runs` read and passed down.
    10. A `skipped_by_guard` or `upstream_failed` draft carries the full M23
        projection and one `kernel_now` reading for both times, taken by
        `plan_run`; `runs` writes it in its very next change.
    11. `empty_list_outputs` publishes the bytes of `[]` — that is its state
        impact; `deliver_input` and `empty_list_outputs` raise every read,
        publication or store failure as `internal_error`.
    12. `plan_run`: a `refused_by_owner` record makes the run `refused` with no
        drafts and no next node, whatever else is ready; an operation
        element's `skipped_by_guard` or `upstream_failed` record, answered by
        `operation_element_conclusion` as `ElementFailed` with that status,
        concludes as the record does; an edge from a flow input is decided
        from the start; a flow output straight from a flow input is a
        `RecordedSource`; the one element of a mapped node over an empty list
        has the empty list's own source, never a `ListElementSource`.
    13. `judge_execution`: "no returned message" is a report whose `returned`
        is `None`; `read_runner_report` always gives a report.

    *Closed by the second rounds* (State 5 round 128, State 7 round 50):

    14. `plan_run` takes `now`, the `kernel_now` reading `runs` takes just
        before it, for the times of its drafts; `run_graph` reads no clock,
        so one set of facts gives one answer. Its inputs are listed exactly:
        the Run (stored status, outputs and waiting points ignored), the
        RunContext only for `operation_element_conclusion`, the pinned flow
        version, NodePorts, the trace as ExecutionsOfRun in store order.
    15. The report channel is bounded: the parent reads at most eight times
        `output_bytes` plus 1 048 576 bytes, room for base64 (4/3), JSON
        escaping, trap lines and the failure; past it the parent stops
        reading, kills the environment as for its deadline and the execution
        concludes `resource_exhausted` (`ExecutionObservation.channel_over_bound`).
        An unbounded read would let agent code exhaust the kernel's memory.
    16. `record_flow_output` names a recorded source's value under the flow
        output port and raises publication failures as `internal_error`;
        `judge_execution` decides from the observation, ports and bounds.
    17. `plan_run` wording: flow inputs go along every enabled edge; an empty
        list has no position and its node one synthetic element; a skip or
        upstream-failure record, written only for a node none of whose
        elements executed, concludes the whole node.
    18. `execute_function_element` may read the pinned contract version again
        through `read_implementation`: a pinned version never changes, so the
        ports are those `advance_run` read. Recovery turns `plan_run`'s output
        sources into references with `record_flow_output`, as the final
        change of an advance does.

    *Closed by the third and fourth rounds* (States 3–5 rounds 99–130,
    State 7 rounds 51–52):

    19. Recovery has no rule of its own about a waiting point. Was: `runs`
        decided each stored waiting point before deriving the run and reached
        an element whose fresh approval after `not_applied` was never
        requested, while a run that still waited was "not reached"; three
        rounds in a row found that order and that exception contradicting
        State 2 (A13 rule 8, A14 rule 5). Is: `operation_element_conclusion`
        answers an element whose latest attempt the owner resolved
        `not_applied` as not reached, like an element whose approval the
        owner approved (a refused one ends the run `refused`); after
        `not_applied` only a fresh approval makes it wait, so `plan_run` takes it as ready and its run derives
        `running`; the advance reaches it, where `find_send_authority` admits
        only a fresh approval, so `reach_operation_element` requests one.
        Recovery derives each run, advances one derived `running` and
        rewrites a lagging one that still waits; `continue_after_resolution`
        only advances the run after either resolution. Why: one decision —
        "what is ready" — had two owners, `run_graph` and recovery; now it
        has one.
    20. `judge_execution` may use the release constants it imports; the
        scratch limit is `RELEASE_CEILING_SANDBOX_SCRATCH_BYTES_MAX`, which
        `runner_arguments` writes as `file_size_limit` and the parent sees
        only as the report's `resource_hit`; the parent kills an environment
        for its wall deadline and for its channel bound. `run_graph` is no
        caller of `kernel_now`. A skip or upstream-failure draft carries no
        `map_index`. `plan_run` reads a StoredValue with a
        `StoredValueSource` and takes a flow input's PortRef as `Run.inputs`
        holds it, a SpooledFilesRef for a file port.

    *Closed by the first generation after the split* (linker, 2026-10-11):

    21. `AssembledList` is a discriminated union on `list_kind`:
        `AssembledValueList` (a `StoredValuesRef`, its `StoredValue` and its
        `canonical_json` bytes) or `AssembledFileList` (a `SpooledFilesRef`).
        Was: one model with `stored_value: StoredValue | None` and
        `canonical_json: bytes | None`, which admitted "both" and "neither"
        although the notes allowed exactly one of two shapes; the generated
        `run_values` passed the optional bytes on where bytes are required
        and the linker refused it. Why: an either that the type leaves
        open is an open decision; the union closes it, and a reader of a
        value list no longer has to prove that its bytes are there.

    *Closed by the first verification after the split* (2026-10-12):

    22. The runner's command line and the peak memory. Was: `sandbox` wrote
        the runner file and `sandbox_runner` gave "exactly two arguments",
        but no module named the runner file in the command, so the
        generated `sandbox` started the interpreter on the descriptor number
        and every execution crashed; and "the peak memory_bytes" said what,
        never how, so the generated `sandbox` read `/proc/<pid>/status` of
        a process that may already have exited. Is: bubblewrap runs the
        resolved interpreter, `/exchange/runner.py`, then the two
        `runner_arguments`; the runner reads them as `sys.argv[1]` and
        `sys.argv[2]`. `sandbox` waits for bubblewrap with `os.wait4` once
        and takes the exit status and `ru_maxrss` × 1024 from that call,
        reading no `/proc` file. A value port reaches the runner as one
        file, for cardinality many the JSON array itself; only a many file
        port is a list of files — the runner had wrapped the array in another
        list, so a sum over a many value port crashed. Why: a split hands a
        decision across a seam; both ends must name it, or neither owns it.

    23. The `--info-fd` report and an init that has already exited. Was:
        "the child-pid bubblewrap reports on `--info-fd`" said whom to kill,
        never when the report is complete or what a kill finds after the
        init has exited, so one generation read the pipe until it closed and
        another opened the pidfd unguarded. Under the fixture's bubblewrap
        the pipe stays open while the code runs, so a busy loop was never
        killed and the kernel spun; and a probe function that returned at
        once made the kernel's start fail with `ProcessLookupError`. Is: the
        report is one JSON object, taken as soon as what was read parses,
        and the pipe is not read further; the pidfd is opened at once; a
        `ProcessLookupError` from opening it or signalling through it means
        the init has exited, so nothing is killed and the module waits for
        bubblewrap as always. `kernel_a03_deadline_and_limits_classified`,
        `kernel_a03_outcome_precedence_order` and every witness that starts
        or restarts the kernel.

## Decision closed by the data-closure tables (2026-10-18)

The live run of the State 7 notes writer on `run_graph` (2026-10-17) found
`plan_run` holding correspondences over enumeration members as prose — "succeeded
concludes succeeded, contract_violation … crashed conclude failed" — and stopped
with four structure requests: the statuses that conclude an element failed, the
node conclusions that let a run succeed, those that make dependants
`upstream_failed`, and the status a run rests in for each wait reason. The same
form stands in `prepare_request` and `check_request_shape` ("for POST, PUT and
PATCH", "for GET and DELETE"). SPEC_STANDARD §2 and §15.2 (Workbench decisions
Q9-b and Q9-c, homes corrected by the owner on 2026-10-17) give each the one home
code can read: a `data_provider_backend` version 2 `record_tuple` keyed by the
enumeration and total over its members.

33. **Correspondences over enumeration members are provider tables.**
    The owner decided on 2026-10-18: a new enumeration of node conclusions;
    the status table covers all thirteen statuses and is total; the run's and
    the dependants' readings of a conclusion are one table.
    - `NodeConclusion` (`60_model_closure_domain.json`): `succeeded`,
      `failed`, `waiting`, `refused`, `skipped_by_guard`, `upstream_failed` —
      what an element or a node has concluded (A13 rules 5 and 7). Not
      reached is no conclusion and is not a member. `ElementConclusion` stays
      the union `effects` answers; its discriminator is the variant, not this
      taxonomy.
    - `EXECUTION_STATUS_CONCLUSIONS` (row `StatusConclusion`, key `status`,
      total): every NodeExecutionStatus with its NodeConclusion. The seven
      failures of A13 rule 5 conclude `failed`; `service_unreachable` and
      `outcome_unknown` are waits (A13 rule 5), an unresolved one concluding
      `waiting` and a resolved one as A11 rule 3 says; `refused_by_owner`
      concludes `refused`, which makes the run `refused` (A10); a
      `skipped_by_guard` or `upstream_failed` record concludes so. An
      operation element is still judged by `operation_element_conclusion`
      alone (A13 rule 7); the table is the reading of a status, not a second
      judgment of the operation.
    - `NODE_CONCLUSION_EFFECTS` (row `ConclusionEffect`, key `conclusion`,
      total): `lets_run_succeed` — a run that ends without waits succeeds
      when every node's conclusion has it (A13 rule 7: `succeeded`,
      `skipped_by_guard`); `fails_dependants` — a node with an input from a
      node whose conclusion has it concludes `upstream_failed` (A13 rule 5:
      `failed`, `upstream_failed`). One table, because both readings are
      asked of every new conclusion together; `waiting` and `refused` have
      neither, since a waiting node's dependants wait and a refused run
      derives nothing.
    - `WAIT_REASON_RESTING_STATUSES` (row `WaitReasonRestingStatus`, key
      `reason`, total): every WaitReason with the RunStatus a run rests in
      while an element waits for it (A13 rule 8). That `awaiting_approval`
      wins over `pending` when elements wait for different reasons stays a
      rule of `plan_run`'s notes, naming the two members.
    - `HTTP_METHOD_BODIES` (row `HttpMethodBody`, key `method`, total): every
      HttpMethod and whether its request carries the inputs not used in the
      path as a body (A09 rule 2); without one they become query parameters.
    - `data_provider` knows `models`; `run_graph` knows `data_provider`;
      `service_invoker` already did. The notes that stated these
      correspondences in prose — `plan_run`, `check_request_shape`,
      `prepare_request` — now name the imported constants and the row field
      each reads.
    - Not changed, and why. A flow endpoint stays the empty `from_node` /
      `to_node` of M15 (A05 rule 2): it is the form of FlowEdge, not a value
      code chooses, and a provider `string` is non-empty by §6.10. `plan_run`
      reads no clock (State 3, `run_graph` knows no clock); its note's clause
      on where `runs` takes `now` is `runs`' rule and leaves `run_graph`'s
      text, so `clock` does not become an import of `run_graph` (§7), and
      `30_trace.json` no longer names `run_graph` a consumer of A19 — a
      remnant of decision 32's split that the State 3 table never had.

## Decision closed at the first Route B with gate observation (2026-10-18)

Route B `cabinet_kernel-route-b-20261018T071028Z` on the spec of decision 33
stopped at `installation`: the candidate opened each path component with
`O_NOFOLLOW` and `O_CLOEXEC` only after `hasattr(os, ...)` said the flag
existed, and the static gate `reflective_attribute_access` rejected it
without repair (coverage failure, terminal; the prompt forbids `hasattr`).
The probe was not a slip. A17 rules 1–2 and A18 rule 2 require opening
"without following a symbolic link", but no decision named the host: Linux
was said only by the sandbox (A03), which neither `installation` nor `store`
knows. A writer that must guarantee the rule and is not told the means
exists hedges, and the hedge weakens the MUST — on a host without the flag
the candidate would have followed links.

34. **The kernel runs on Linux, so `O_NOFOLLOW` is never tested for.**
    The owner decided on 2026-10-18: the kernel runs only on Linux, no
    version named; another host is unsupported. Today's host is the owner's
    machine, later a home server.
    - A20 rule 3 (`02_rules_installation.md`) says so; its formal invariants
      gain `host = linux`. Another system, or a Linux or file system on
      which a call the rules rely on (opening with the named flags, locking,
      renaming, flushing) does not act as documented, is unsupported and
      untested; the sandbox's facilities stay A03's. Rule 3
      stays outside the running kernel (State 3).
    - A17 rule 1 (and through "here and in rule 2" the secret files) opens
      each component with `O_NOFOLLOW`, whose presence no code tests; the
      configuration path must be absolute or the start is refused (as the
      secret files' paths already were), so the walk always starts at the
      root directory and no working directory is read; each directory on the way with `O_PATH` and `O_DIRECTORY`
      so that a search-only directory such as a home of mode 0711 is passed,
      `.` and `..` opened as named and empty components skipped, a path
      naming no component unreadable, the last component opened with
      `O_NONBLOCK` so that a FIFO is refused rather than waited on, and no
      such descriptor inherited by a process the kernel starts; any
      component that cannot be opened so makes the file unreadable (State 2
      rounds 129–132, State 5 rounds 145–147). Notes:
      `read_configuration` (and through it `current_token_list`) and
      `resolve_service_credential`.
    - `open_store`'s note said the database file is "opened without
      following links", which Python's `sqlite3` cannot do (it cannot pass
      SQLite's no-follow flag; checked on SQLite 3.45). It now says what the
      code does: the database path is checked with `os.lstat` before the
      connection opens. A18 is unchanged.
    - Left open on purpose (owner, 2026-10-18). State 2 round 134 asked
      which Linux release or documentation fixes "acts as Linux documents
      it", and what a device file that blocks even under `O_NONBLOCK` at the
      configuration path does. No version is named, by the owner's
      decision; a device there can be placed only by whoever already rules
      the host. Neither is answered here, and a later round that asks again
      is answered by this paragraph.
    - The questions tool. From round 129 State 2 reviewed A18 whole although
      its text was the closed one: restored word for word by the cut-back,
      it had no closing pair among its two latest reviews and no diff, so
      it was asked as if never closed (points on A18 12–23 per review
      against 7–11 before). Fixed in the Workbench tools by PR #129 (a unit
      restored to its closed text is closed again).
    - Why no more is specified. In between, the State 2–5 and 7 rounds of
      2026-10-18 (State 2 123–134, State 3 110–115, State 4 99–104, State 5
      138–143, State 7 68–73) were run on a fuller text that named
      `O_NOFOLLOW` for every store open, an exception for SQLite's files,
      `O_PATH` for pass-through directories and the treatment of `.`, `..`
      and relative paths. Each answer drew a narrower question — renames of
      the data directory, journal modes, the ordering of checks — about
      implementation, not about what the kernel guarantees. The owner chose
      on 2026-10-18 to keep the decision to what the defect needed. The
      owner's reading of the threat stands as the reason the store needs no
      more: inside the private data directory only the kernel's user or root
      can place a link, and either can change any record directly, so a link
      there gives them nothing more; the configuration and secret files are
      where another user could place one, and A17 guards them. The agent
      reaches the kernel only through `surface` and sends bytes, never paths
      the kernel follows. Running the kernel under an operating-system user
      of its own is a matter of the installation on the host.

## Decision closed by the model-copy analysis (2026-10-19)

An analysis of the models that copy another model's fields (code-factory
`analysis/cabinet-kernel-model-copies`, `collab/cabinet-kernel`) found no copy
against a written rule, but found the copies undeclared: of the shown models
only `ShownEffectAttempt` and `ShownRun` had a note saying every other field is
copied, so a generated `surface` could drop an optional field or swap two of
one type with no gate seeing it. It also found `ShownTrialExecution` without
`executed_by`: the field reached M07 on 2026-10-04 (5aadf37) after the shown
model was written, and no rule hides it — K-15, decision 10 and State 5
("Records reach a caller as they are") require it shown. Closed by the texts,
not by a new owner decision.

35. **Every shown copy of a record is declared, and a field empty until its
    event says so.**
    - `ShownTrialExecution` gains `executed_by: Actor`.
    - The builder of each shown model carries a `[FIELD_PROJECTION]` note:
      every field of the record copied, except the fields it names and their
      one rule (A07, K-12) — `handle_compose_flow_version`,
      `handle_list_records`, `handle_get_repair_view`,
      `handle_add_trial_case`, `handle_try_implementation`,
      `handle_get_implementation`.
    - State 1 says which by- and time-fields are empty until a later event
      (M11, M24, M25, M26), as M18 already said for a run, and that a slot's
      and a flow's `created_by`/`created_at` are those of the first version
      that creates it (M02, M12). `record_change` says the same as a
      `[FIELD_ASSIGNMENT]` note.
    - Not changed here: `FlowEdgeKey` (only `ProofFailure.edge`) stays as it
      is; replacing it by `FlowEdge` changes the answer of
      `prove_flow_version` and waits for the standard's projection rule.

## Decision closed at the Route B of decision 35 (2026-10-19)

Route B on the spec of decision 35 stopped at `store`: the candidate tested
`os.O_NOFOLLOW` and `os.O_DIRECTORY` with `hasattr` in four helpers and
`open_store`, rejected by `reflective_attribute_access` (coverage failure,
terminal). Decision 34 had told `installation` that the flag is never tested
for, but the store's own path note said only "without following symbolic
links"; the earlier Route B never reached a `store` candidate that hedged.

36. **The store opens with the Linux flags, never tested for.** No new
    decision: A20 rule 3 already names Linux and says no code tests for
    `O_NOFOLLOW`. The store's path note now says so in the words of the
    `installation` notes — `os.O_NOFOLLOW`, and for a directory also
    `os.O_DIRECTORY`, whose presence is never tested (A20).

## Decision closed at the linker of decision 36 (2026-10-19)

Route B on the spec of decision 36 generated every module and stopped at the
linker: `run_values.py:345` passed a value seeded `None` and set in branches
to `JsonCandidate.canonical_json`, used under a check of another variable
(`model_field_type_mismatch`; the same class stopped the run of 2026-10-18 at
`run_values.py:231`). Once the Factory ran the same check on the draft
(code-factory PR #129), three fresh `deliver_input` candidates out of three
repeated the shape — at `JsonCandidate.canonical_json` and
`BytesContent.content` — or dropped imports: four source kinds converge on one
check with two possible results, and the generator carries them across the
kinds in variables seeded `None`.

37. **`deliver_input` checks each result where it is resolved.** No new
    behaviour: the note says the source resolves to one of two results — a
    written StoredValue with its canonical bytes, or a SpooledFilesRef — each
    checked and returned with what it was resolved with, so no possibly-None
    value reaches `fit_port_value`, a `JsonCandidate` or a `BytesContent`.

## Decisions closed at the first verification of decision 37 (2026-10-20)

Route B on the spec of decision 37 (after code-factory PRs #129–#131) built,
linked and deployed every module; verification failed 46 of 130 semantic
checks, on two notes the generator read otherwise than the decisions say.

38. **An absent idempotency key is accepted for every effect class.** A08
    rule 4 says `null` means no key and the EffectAttempt's key is absent
    when the manifest declares none; `read_manifest_operation`'s refusal note
    listed only the checks of a key's text, and the generated `bindings`
    refused a non-read operation without a key
    (`manifest_mismatch: idempotency_key_invalid`) — 45 checks failed in their
    set-up. The note now says an `idempotency_key` of None passes for every
    effect class.
39. **A resend takes the element's inputs from its latest NodeExecution.**
    `resume_run`'s note said "with its current inputs" without their source;
    the generated `runs` took them from the latest EffectAttempt, which a
    `read` never writes (A10), and a resumed read failed as an internal
    error (`kernel_a09_read_5xx_service_unreachable`). The note now names the
    element's latest NodeExecution, read with ExecutionsOfElement.

## Decision closed at the verification of decisions 38–39 (2026-10-20)

Route B on the spec of decisions 38–39 built, linked and deployed every module;
verification 20261020_200558 passed the 46 checks decision 37's spec failed and
failed one that had passed: `kernel_a03_deadline_and_limits_classified`, the
fork loop concluding `sandbox_violation` instead of `resource_exhausted`. The
`sandbox_runner` draft was reused unchanged; the assembler rewrote the
program's task count.

40. **The audit hook counts tasks by listing them, opening no file; the proc
    mount is named on both sides.** `runner_source`'s process-count note said
    what is counted — the tasks of the environment's proc, bubblewrap's own
    processes excepted — never how. The assembled program kept only the
    runner's descendants and read each process's `stat` file to find its
    parent; that read is an open outside the exchange directory and the
    readable_paths, so the audit hook's own count hit the open trap. With
    the runner as the namespace's init (decision 18 of the first
    verification) no process of bubblewrap is in the environment's proc, so
    there is nothing to tell apart: every listed task counts, and the count
    lists each process's task directory, opening no file there. State 7
    round 92 then found that the runner may hold no path of its own and
    that neither side named where the proc is: `execute_function` mounted
    "bubblewrap's own fresh proc" without a place, and `runner_arguments`
    passed none. The place is now `SANDBOX_PROC_MOUNT` in the data provider
    (`/proc`): `execute_function` mounts the proc there, `runner_arguments`
    passes it as the member `proc_directory`, and the runner lists it. Why: as
    with the runner's peak memory (decision 22), a means left unnamed is
    chosen anew by every assembly, and a split hands a decision across a
    seam that both ends must name.

## Decisions closed by the exploratory checks after assembly (2026-10-21)

The deployed kernel of decision 40 (verification 20261021_000848) passed every
witness; checks outside them, then the operator scenarios of code-factory
`projects/cabinet_kernel/operator_tests/` and an agent experiment on the same
deploy, found four gaps. None is a code fault the notes did not cause or allow.

41. **Canonical bytes are a fixed point for every number, not only the exact
    ones.** Decision 30 item 17 made an integer an IEEE double holds exactly
    that double, so that `100000000000000000000`, the JCS form of `1e20`,
    parses again. It missed the doubles whose JCS form is not exact:
    `1.801439850948199e+16` is written `18014398509481990`, the double is
    18014398509481992, and that integer spelling was refused —
    `canonical_bytes` refused its own output, and `fit_port_value`, which
    parses `canonical_json` again, failed values the kernel had accepted.
    An integer written without a fraction or exponent outside ±(2^53 − 1) is
    now accepted when an IEEE double holds it exactly, as before, or when it is
    the ECMAScript shortest round-trip form of the double it rounds to, which
    is how JCS writes that double; any other spelling still loses digits
    silently and is refused. Nothing accepted before is refused now. Why: A01
    rule 1 fixes JCS as the one canonical form, and a canonical form the
    canonicaliser refuses is not one.
42. **One depth ceiling bounds every JSON value where it enters, checked
    before any other walk.** An authenticated request of 2301 bytes nested deeper than the
    interpreter's recursion made the surface's bounds walk raise
    RecursionError; it is no InvalidRequestError, so it was answered
    `internal_error`, which stops the kernel (A16 rule 7), and the kernel
    exited. `canonical_bytes` broke the same way at about 500 levels. A20
    now has `json_depth_max` (64, owner 2026-10-21) and the data provider
    `RELEASE_CEILING_JSON_DEPTH_MAX`. `canonical_bytes` refuses a value
    deeper than it with NonCanonicalValueError, so every value, schema,
    service answer and function output the kernel canonicalises is bounded
    where it enters; `answer_request` checks the depth of a request's
    arguments without recursion before any other bound is walked and answers
    a deeper one `invalid_request`. The depth is measured on each JSON text where
    it enters the kernel, as a whole: the request message, each JSON text a request
    carries as a string (its own measure, the message adds nothing), each
    value output of a function, a service answer body that A09 parses, and a
    list assembled from mapped elements; a member's name adds no level. Each
    place keeps the outcome it has for an unrepresentable value: a function
    output `contract_violation`, counted toward `output_bytes` by the bytes
    of its text as returned so A03's order is unchanged; a parsed service
    answer `contract_violation`; an assembled list `ListsOverCeiling`, as a
    list over `stored_value_bytes_max`. A stored record entered that way and
    is never measured again. Because no record states a list's failure and
    every reader derives it again, no release changes `json_depth_max` or
    `stored_value_bytes_max` until it decides how runs already ended are read
    (A20 rule 4). Raising the interpreter's recursion limit
    is no answer: a limit reached is still an error the kernel did not
    decide. Why: A20 rule 2 — over a ceiling is a refusal, decided by the
    kernel, never a crash.
43. **A run that has ended has no waiting points, whichever note ends it.**
    A14 rule 1 removes a run's waiting points when it ends. `cancel_run`'s
    note kept that; `plan_run`'s status note made a run with a
    `refused_by_owner` record `refused` and still listed every waiting
    element, and `advance_run` writes plan_run's waiting points. Operator
    scenario N2 (three recipients, one refused) ended `refused` with two
    elements still listed as waiting for the owner — nothing was sent and no
    record was wrong, but a reader building an inbox from `run.waiting`
    showed a finished run as waiting. `plan_run` now derives no waiting
    point for a run whose status has ended. Only `refused` could end with
    waits: a run with a waiting element otherwise rests (A13 rule 8).
44. **A mismatching trial output answers its verdict, not an unknown
    reference; the witness now has an output never stored.** A submission
    whose case produced a value different from the expected one, and held by
    no stored value, was answered `unknown_reference` instead of `refused`,
    `failing_case`, `output_mismatch`: the generated `execute_trial_case`
    read the output's StoredValue back before `record_change` had written it.
    The note already says the output's digest is compared with the expected
    one; the generator erred. `kernel_a04_refusal_names_first_failing_case`
    passed only because its echo function returns its own input, already
    stored. A04 required test 8 names an output the store never held. No note
    changes.

## Decision closed by the State 7 round on the depth ceiling (2026-10-22)

45. **One operation measures depth; every pre-parse check calls it.**
    Decision 42 made five modules measure a JSON text's depth before parsing
    it — `installation` its configuration file, `bindings` a manifest record,
    `service_invoker` a parsed service answer, `surface` the request message,
    and `canonical_bytes` every value — and each note said "depth as
    `canonical_bytes` defines it". `canonical_bytes` returns only bytes, so
    four modules were told to use a measure no contract exposed, and five
    generated copies of one scan could disagree on a string's escapes
    (State 7 round 95). `canonical_values` now has the public operation
    `json_depth(json_bytes: bytes) -> int`: one pass counting brackets
    and braces outside strings, no parse, no recursion, never raising; every
    pre-parse check and `canonical_bytes` itself use it, and `installation`
    now knows `canonical_values`. Two contradictions of the same round go with
    it: `assemble_mapped_lists` gives `canonical_bytes` the JSON array text
    made of the elements' stored bytes, since the operation takes text, not a
    list; and a request body refused by the depth check is never parsed, so
    its response's id is null. Why: A20 rule 1 defines depth once, so the
    kernel has one function that computes it.

## Decision closed at the verification of decisions 41–45 (2026-10-22)

Verification 20261022_073605 of the Route B for decisions 41–45 failed 11 of
134 witnesses where the deploy of decision 40 had passed all 130. Run against
the generator's drafts instead of the assembled build, four of them pass —
the factory's assembler broke them and is the factory's to repair — and a
fifth cluster comes from a prompt that showed no discriminated union's
variants. The rest the notes allowed.

46. **Four notes say what the generator read wrongly; decision 44 is
    revised.**
    - `canonical_bytes`: decision 41's condition was one clause, "neither held
      exactly … nor written as the shortest form", inside a parenthesis, and
      the generated parser refused a spelling failing *either* test, so
      `18014398509481990` and 2^60 were refused again (A01 required test 9).
      The note now names the two tests, says that passing either accepts and
      that only a spelling passing neither is refused.
    - `execute_trial_case`: decision 44 held that the note already said the
      output's digest is compared and that the generator erred, and changed no
      note. The second generation erred the same way — it read the output's
      StoredValue back before writing it — so the note allowed it. It now says
      where each digest comes from: a value output's from its canonical bytes
      and a file output's from its facts, as the sandbox returned them; the
      expected output's from its stored record; the outcome is decided before
      any output is written. Decision 44's witness stands; its "no note
      changes" does not.
    - `answer_request`: decision 45 put the replacement of every JSON text by
      its canonical form "as part of the fit check", before "every bound
      below", while the bound note counts "the field as received"; the
      generated surface measured the canonical text and answered
      `invalid_request` for a run input whose text was within
      `stored_value_bytes_max` as received and above it only once canonical,
      which A12 rule 1 refuses at the start (`refused`). The bounds are now
      checked on the fitted request before any replacement, and the
      replacement is the last step of the fit; a canonical form that outgrows
      a bound is judged by the module that judges the value.
    - `plan_run`: "a ListElementSource with the list's own source" now names
      that source — the RecordedSource or MappedListSource that delivers the
      list to the map_over port, unchanged — and says that a
      StoredValueSource or SpooledFileSource only names bytes and is never a
      ListSource (the union `ListSource` of State 6).
    No rule, model, contract, ceiling or outcome changes. Why: A01 rule 1, A04
    rule 3, A12 rule 1 and A16 rule 4 already decide each case; the notes now
    leave the generator one reading of each.

## Edge-delivery regression closure (2026-10-23)

47. **Edge delivery is one total provider relation, never a table in a
    note.** Verification `20261022_232630` showed a generated `plan_run`
    treating every concluded non-successful source as a disabled edge. A13
    already reserved `disabled` for a guard that rejects a succeeded source,
    but the State 7 prose left the other concluded cases implicit.
    - A13 rule 9 now states the exhaustive product behavior without changing
      an outcome: only a succeeded source can enable or disable an edge; every
      other source state leaves it `undecided`.
    - `EdgeDeliveryRule` is the value row with `source_succeeded`,
      `guard_present`, `guard_matches` and `delivery`.
      `EDGE_DELIVERY_RULES` is a version 2 `record_tuple`, keyed by all three
      booleans and total over their combinations. Its rows live only in
      `70_data_provider_closure.json` and are emitted deterministically.
    - `run_graph` imports the constant. The `plan_run` note names the row
      fields used to select one row and takes `EdgeState.delivery` from that
      row; it neither repeats nor paraphrases the correspondence.
    - A13 required test 10 directly observes that failed, upstream-failed and
      skipped sources never produce a disabled edge. The existing output
      witnesses remain the end-to-end guard against confusing
      `not_produced` with `skipped_by_guard`.
    Why: SPEC_STANDARD 2, 6.10 and 15.9 forbid a machine-consumed table in the
    generated module's prose prompt. The deterministic provider is the one
    owner of the relation and makes every boolean combination explicit.

48. **Broad payload unions do not widen the values their writers can
    produce.** The State 7 re-review after decision 47 exposed two old prompt
    ambiguities, without changing A04 or A09.
    - `add_trial_case` is the only writer of authored `TrialCase.expected_outputs`
      and writes every expected value or file fixture as a `StoredValuesRef`;
      captured cases have no expected outputs. `execute_trial_case` may
      therefore read the referenced `StoredValue` for every expected output;
      the other `PortRef` variants are not possible in that field.
    - A09 rule 3 admits a binding with a file output only when that output is
      cardinality `one`, and `send_prepared_request` consequently returns one
      `FilePayload`, never `FileListPayload`, for a file output. The broader
      `PortPayload` union remains necessary for function execution and request
      inputs; it does not expand `SendResult.outputs` at this seam.
    Why: a generated consumer must receive the producer invariant that narrows
    a shared union, or it is forced either to invent behavior for unreachable
    variants or to reject a value the accepted writer produces.

## Capture-reference contract closure (2026-10-23)

49. **A facts-only reference is refused at the capture capability.** Owner
    confirmed retaining `inputs: tuple[PortRef, ...]` and explicitly refusing
    FileFactsRef, preserving the existing implementation lookup and contract
    mismatch precedence. A04 rule 7 owns the behavior; States 3–5 and State 7
    carry it to the functions capability and its prompt. No model, signature,
    readable-input behavior or store operation changes. The whole tuple is
    checked before looking up any input or reading bytes; an empty facts list
    is still facts-only, and the refusal names the smallest offending port by
    Unicode code-point order. A04 required test 9 instruments the store
    boundary in a separate subprocess; the ordinary capture witness remains.
    This replaces the unauthorized Factory-only note edit, which incorrectly
    moved facts-only refusal ahead of implementation lookup. It is authored
    and validated here before export; a Factory editor PASS never closed R11.

## Runner channel structural closure (2026-10-24)

50. **One structural contract for the runner channel.** Verification
    `20261023_235003` refused file-producing implementations before the A14/A15
    scenarios: the producer wrote a file's contents as a JSON array while the
    decoder required a string. Decision 32's ownership stays with
    `sandbox_runner`; co-location alone, contrary to the Stage 8.1 argument,
    does not close the representation shared by its two sides.

    The contract-only transport models in `60_model_closure_operations.json`
    are the sole source of message and output shape: `RunnerWireMessage` and
    its tagged message variants, with `RunnerWireOutput` and its tagged output
    variants for the returned payload. Their identity is value; they are
    transient, neither stored records nor new product entities. The models
    separate wire text from decoded `ReturnedOutput.contents`, whose bytes
    and existing public result shape remain unchanged. This separate boundary
    is necessary because the standard-library-only sandbox cannot import the
    kernel's Pydantic models, and no declared backend supplies a bytes-to-JSON
    projection for those result models.

    The codec is standard base64 of the original file bytes, encoded as ASCII
    text with padding and without line wrapping. Encoding and decoding preserve
    every byte and file-list position; the decoder accepts only valid ASCII
    base64 with validation enabled. Empty file bytes are distinct from an
    empty file list by their wire variants. A message is one UTF-8 JSON object
    followed by a newline; model fields are required, nullable fields are
    explicit null, unknown fields and wrong JSON types are rejected. No
    alternative legacy wire shape is accepted. These are hidden execution
    messages of one release, not an external compatibility boundary.

    `runner_source` implements these schemas with the standard library inside
    its returned program, with no kernel import. `read_runner_report` validates
    the same schemas in the kernel before projecting the decoded report;
    Pydantic TypeAdapter is allowed there, using the already pinned dependency,
    never in the sandbox. A resource message retains the runner diagnostic
    when an error caused the hit, otherwise null; it sets resource_hit in the
    decoded report but does not replace failure text from a crashed message.
    Invalid shape, invalid base64 or a duplicate returned message ends decoding;
    earlier complete messages remain, and the invalid message contributes
    nothing. A partial final line contributes nothing. No report line after
    the first invalid one is consumed. Outcome judgement remains sandbox's.

    State 7 references the transport models instead of redeclaring their
    fields or tags in prose. The file admission regression supplies expected
    bytes through the public trial-corpus path and checks activation for an
    empty file, arbitrary binary bytes and file lists, including an empty list;
    a mixed JSON output must survive the same returned message.


## Responsibility closure after verification 20261023_235003 (2026-10-24)

51. **Each boundary carries one decision.** The twelve observed failures are
    three groups. Eight A14/A15 witnesses were pre-empted by the runner file
    representation mismatch closed structurally by decision 50; malformed runner
    messages remain ordinary execution crashes because agent code shares the
    runner process and no protected writer boundary exists. One A03 witness
    reached unconfirmed cleanup: `sandbox` alone sets
    `SandboxResult.stop_required`, callers record first and propagate the stop
    without interpreting `detail_code`, and `surface` owns process exit. Three
    A10/A16 witnesses crossed the actor gate: `surface` owns
    `NotPermittedError`, while domain modules retain `RefusedError`.

    The serving owner sends and flushes an internal-error response, marks its
    outer one-request-at-a-time loop to stop, returns from the handler and exits
    non-zero; it never invokes `HTTPServer.shutdown` from that handler. A future
    fatal runner-protocol classification requires a separate supervisor process
    whose channel descriptor agent code cannot access; this change does not
    introduce that larger process and resource-accounting boundary.

## Decision closed at the verification of decision 51 (2026-10-24)

53. **The request fit is one callable that refuses as `invalid_request`.**
    Verification 20261024_204651 failed the A01 witness "caller-supplied
    identity": a request carrying `contract_version_id` was answered
    `internal_error`. The generated `answer_request` passed pydantic's
    ValidationError straight to `translate_failure`. The note had carried the
    conversion since decision 31, item 2, as one clause between dashes in the
    middle of the first `answer_request` note, and every generated `surface`
    from 2026-10-11 to the morning of 2026-10-24 kept it. Decision 51 made the
    actor check raise `NotPermittedError` for `translate_failure` to classify,
    so every check before the handler raises and one function classifies;
    the fit's conversion was then the only exception to that pattern, and
    the first `surface` generated on decision 51 folded the fit, bounds,
    canonical form and actor check into one handler and dropped it. Decision
    51 was not finished: it gave the actor check its exception but left the
    fit, whose failure is a foreign exception, without a place of its own.
    `surface` now has the internal function
    `fit_request(request_model: type[BaseModel], arguments_json: bytes) ->
    BaseModel`: pydantic's strict JSON-mode fit, every ValueError it raises
    raised again as `InvalidRequestError`, so the fit fails only with a
    kernel refusal. `answer_request` calls it with the canonical bytes of the
    arguments; `translate_failure` stays unchanged and still answers any
    other ValueError `internal_error`, because a ValidationError raised by a
    handler's own model construction is a kernel fault, not a refused
    request (A16 rule 7). A type named in a contract needs an origin in the
    import catalog (SPEC_STANDARD §12), so `imports.third_party` now lists
    `from pydantic import BaseModel`; decision 25 kept the catalog empty
    because no generated module named pydantic, which decision 27 already
    ended for `surface`. The Factory narrows the catalog to the symbols each
    module's slice names (§7), and only `surface` names `BaseModel`, so no
    other module gains the import. Why: A16 rules 1 and 4 make a request that
    does not fit its schema `invalid_request`; the conversion that makes it so
    is now a contract, not a clause.

## Decision closed by measuring the effects generation (2026-10-24)

Verification 20261024_215202 timed out 25 witnesses (A06, A07, A10–A15,
A17), every one at a run that reaches an operation element needing the
owner's approval: the kernel loops, taking the same element again and
again. The deployed `effects.operation_element_conclusion` returned
`ElementNotReached` for an element with no NodeExecution before it looked
at the element's approvals, so the requested approval never made the
element wait.

54. **An element with no NodeExecution is decided by its approvals.** The
    note did not change between the green kernel and this one. Ten fresh
    generations of `effects` from the identical prompt gave 6 correct and
    4 with that early return; asked the question directly, the same model
    answered correctly 10 times and 9 times named the phrase that could be
    misread. The note opened with "Decides from the latest NodeExecution",
    which code must guard when there is none, and said what an element
    without one concludes only in its last "otherwise" clause between
    dashes, so the guard took that conclusion. No note said that the first
    approval of an element is requested before it has any NodeExecution.
    The note is now five numbered steps: the latest NodeExecution decides
    only when one exists; a requested approval decides whether or not one
    exists; the element is not reached only when steps 2 to 4 found
    nothing; and it may never conclude merely because there is no
    NodeExecution. `reach_operation_element` states that requesting an
    approval writes no NodeExecution, so an element waiting for its first
    approval has none. State 5's outputs of
    `public_op:effects.operation_element_conclusion` carried the same
    reading: "not reached when the element has no NodeExecution yet, or
    when … `not_applied` and no fresh approval is requested" bound the
    approval condition to the second case only; it now reads "not reached
    when no approval of the element is requested and it either has no
    NodeExecution yet or its latest attempt the owner resolved
    `not_applied`". Behaviour, order and every other conclusion are
    unchanged. Measured before export on the Factory's prompt for `effects`
    with only these two notes replaced, ten generations each with the
    Factory's system prompt: the previous text 5 correct of 10, this text
    10 of 10. Why: A10 rule 2 makes a gated element wait for the owner;
    the conclusion that makes it wait must not depend on a record the wait
    itself precludes.

## Decision closed by the full project test run of decision 54 (2026-10-25)

Verification 20261025_003703 passed every witness and 226 of 227 project
tests in 315 s; the one failure was
`test_runner_file_outputs_roundtrip[empty-list]` (decision 50): admitting an
implementation whose many-file output is an empty list answered
`internal_error`. `execute_trial_case` read the expected output's StoredValues
with one `read_records` call over the port's refs, and an expected file list
with no files has none, so the query carried an empty identity list, which
`read_records` refuses as malformed by its own validation note.

55. **A caller reads only identities it has.** `read_records` keeps refusing
    an empty identity list: it is a caller defect the store must not hide.
    `deliver_input` and `empty_list_outputs` already said that their reads are
    made only when there is something to name; `execute_trial_case` and
    `show_port_refs`, the other two notes that read a list which can be
    empty, did not. `execute_trial_case` now reads no StoredValue for an input
    or expected output of a file list with no files, and an expected empty
    file list matches an empty output file list; `show_port_refs` shows a
    `SpooledFilesRef` with no files as its port with no item and makes no read.
    A `StoredValuesRef` names exactly one value and is never empty;
    `assemble_mapped_lists` receives only lists of executed elements, an empty
    mapped list taking `empty_list_outputs`. The deployed `surface` had the same
    defect in `show_port_refs`, which no witness reached.

    Measured before export on the Factory's `functions` prompt, ten
    generations each and the whole A04 file (24 tests) run on every
    candidate: the previous notes passed it 6 times of 10. Two further
    readings varied. An expected file list with no files has no ref, so a
    candidate comparing expected outputs per port the refs name lost that
    port; the note now compares per output port of the contract version.
    And `add_captured_trial_case`'s "naming the first failing check" let four
    of eighteen candidates describe the contract mismatch in their own words;
    the refusal now names `contract_version_id` and both identities, as the
    facts-only refusal already named `FileFactsRef`. With the three notes:
    10 of 10 passed the whole A04 file. `surface` with its note: 10 of 10
    showed an empty file list without a read.

    State 7 round 125 then found the representation those notes assumed
    unstated: `add_trial_case` said a trial case "names exactly every output
    port" while storing a many file port as one StoredValuesRef per file, so a
    stored case names an empty list's port by no ref. The sentence now speaks
    of the request, and `add_trial_case` states that the stored case names such
    a port by no ref and that `execute_trial_case` reads every unnamed port of
    the contract version as a file list with no files. `show_port_refs`' field
    projection now reads a SpooledFilesRef only "with at least one file". A
    further measurement, 8 of 10, failed twice on one reading: "otherwise the
    sandbox outcome of the same name" was applied to `succeeded`, which
    `TrialOutcome` does not have; `succeeded` is now never converted by name.
    With every note of this decision: 20 of 20 generations passed the whole
    A04 file.
    Why: A13 rule 6 makes
    an empty list an ordinary value; a value the kernel accepts must not turn
    into an internal error where it is read.

## Decision closed for the store's page reads (2026-10-25)

The store review (code_factory `analysis/cabinet-kernel-store-review`,
REPORT.md, R1) found `page_records` written from prose that enumerated by
example: the twenty (record type, filter field) pairs reached the generator as
"list_run_rows_by_status, list_node_execution_rows_by_run_id, …", and three of
thirty generations missed a pair (`approval.run_id`, `effect_attempt.run_id`,
`grant.flow_version_id`); `handle_list_records` restated the same twenty
pairs and the four unlisted types in its validation note. The owner asked on
2026-10-25 for every part that can be deterministic to be emitted
deterministically. `persistence_backend/v3` now has the query kind
`list_selected` (code_factory #147, SPEC_STANDARD §6.3 "Чтение с выбором
колонки"; spec-workbench #131), a read whose one equality column an enum
argument selects. As in decision 23, the owner does not review fields,
classes or formats: each point below is the agent's and says why.

56. **A page read per record type; the allow-lists are provider tables.**
    - *One page read per listed type.* `StoreRepository` gains
      `page_<row>_rows(field: FilterField | None, value: str | None)` for each
      of the fourteen record types `list_records` lists (decision 20), with
      `query: list_selected`, and loses the whole-type read `list_<row>_rows`
      it replaces. Its selector pairs each `FilterField` member a page of that
      type may filter on with the row column it compares — the State 5 table
      of `list_records` — so the dispatch (record type, filter field) → column
      is emitted, not generated. Why: that dispatch is a correspondence of
      enum members to columns, which SPEC_STANDARD §6.10 calls a backend rule,
      not data and not prose; it is exactly the part the generations got
      wrong. The record-type level (fourteen one-line choices of a method)
      stays in `store`: lifting it into the port would need a union row type,
      a form v3 does not have.
    - *Generated from the one row table.* Each row of
      `experiments/cabinet-kernel/build_store_persistence.py` gains its page
      list (`None` for a type that is never listed); the selector, the
      contracts and the two tables below are expanded from it. Why: one source,
      so the port, its IR and surface's allow-lists cannot disagree.
    - *Equality lists only a relation reads.* The lists that only a page
      filter read are gone: bindings by status and by service_id, runs by
      flow_version_id, node executions by executed_implementation_id and by
      executed_binding_id, approvals by run_id and by status, grants by
      flow_version_id and by status, effect attempts by run_id. Why: the page
      read covers them, and a port operation nobody calls is a promise the
      emitter must keep for nothing. The lookup columns stay: the page read
      compares them.
    - *What stays in `store`.* Which table a record type reads, an `in_set`
      filter as one page read per value merged by store position without
      repeats, reversing, cutting below the token's position, the page size
      and the tokens (decision 23, amended here). A status value is passed as
      the request's text: the emitted read binds it through the column's
      enumeration, and `surface` has refused a non-member before any read.
    - *The allow-lists are `data_provider` tables.* `LISTABLE_RECORD_TYPES`
      (row `RecordTypeListing`: `record_type`, `listable`; key `record_type`,
      total) and `PAGE_FILTERS` (row `PageFilter`: `record_type`, `field`;
      key both fields) are generated from the same page lists.
      `handle_list_records` refuses a type whose row is not listable and a
      (type, field) pair that is no row, naming the imported constants. Why:
      which types are listed (sixteen since decision 100) and which fields each may filter on are
      correspondences over the members of `RecordType` and `FilterField`
      (decision 33, SPEC_STANDARD §6.10 v2); a total table makes a new record
      type a build failure until it is classified. The pair set is also the
      selector's cases: both are expanded from one row table, the IR telling
      the port which column to compare and the table telling `surface` what
      it may ask, so neither is a hand-kept copy of the other.
    - *Not changed.* Which status enumeration a type's `status` value belongs
      to stays in `handle_list_records`' note: it names five `models`
      enumerations, and a member-to-enumeration correspondence has no provider
      form. State 2 and State 5 texts are unchanged; the State 5 table of
      `list_records` is the source the builder restates.

## Decision closed for the store's spool (2026-10-25)

The store review (REPORT.md, R3) found the spool's on-disk layout left to
prose, and four generations each invented a name format and a cleanup that
then had to agree with it: a prefix slice one part too long, a hash of the
whole key so one attempt's files could not be found, keys rebuilt only for
the current port, and a name longer than NAME_MAX. The Factory now has the
emitter `keyed_file_spool` (rule `keyed_file_spool_backend` v1, code_factory
#148, `docs/KEYED_FILE_SPOOL_EMITTER_DESIGN.md`), which the Workbench admits as
a standard backend (spec-workbench #132, admission FA021). The owner asked on
2026-10-25 for every part that can be deterministic to be emitted
deterministically; as in decision 23, each point below is the agent's and says
why.

57. **The spool is an emitted companion of `store`.**
    - *`store_spool`.* A new module, emitted by `keyed_file_spool` with no
      model, from `70_keyed_file_spool_closure.json`. It owns the seven
      required functions of the emitter (`spool_entry_name`,
      `spool_attempt_prefix`, `publish_spool_entry`, `read_spool_entry`,
      `discard_spool_attempt`, `remove_spool_group`,
      `remove_spool_temporaries`) with `<K>` = `SpooledFileKey` and `<A>` =
      `AttemptKey`, and no optional one: the emitter enforces the ceilings
      itself and no caller lists spools of unknown runs. Only `store` calls it;
      it knows `models` and `data_provider` and sits below `store`, next to
      `store_persistence`. Why: the layout and the cleanup must be one
      structure, and an emitter writes whole modules.
    - *The store module.* "The store module" of A18 is `store` with its two
      companions, `store_persistence` and `store_spool`, as decision 23 read
      it for the first; A18's text is unchanged. Why: A18 rules 2–4 speak of
      the module that owns the data directory, not of a file of code.
    - *Layout.* Decision 25 stands: the spool area is the directory named by
      `STORE_SPOOL_AREA_DIRECTORY` directly inside `data_directory`, and a run's
      spool directory is named by its `run_id`. Inside it the emitter's flat
      entry names (`hex_sha256_text_dot_decimal_or_underscore_v1`: the producer
      and the port as SHA-256 hex, indexes as decimals or `_`), so one
      attempt's files share an exact prefix and every name fits NAME_MAX.
      Why: this keeps "one subdirectory per run" of A18 rule 2 without an
      owner amendment; A15 rule 3 (only the refused attempt's files are
      discarded) and A18 rules 2–4 (private modes, no link followed,
      temporary, flush, check, rename, replace at a position, removal) hold by
      the emitter and its focused check instead of by prose.
    - *`run_id` form.* 32 lowercase hexadecimal characters drawn from a
      cryptographically secure source, declared as the spool group's closed
      form (`group`: `lowercase_hex`, length 32). `store` draws it as
      `secrets.token_hex` of the data_provider constant `STORE_RUN_ID_TOKEN_BYTES`
      (16), which its identity note names: generated code receives a constant,
      never a `rules` value (SPEC_STANDARD 15.9), so the closure's length 32 and
      the constant 16 are two homes of one fact, kept equal by this decision and
      caught by the emitted spool refusing any other run directory. Why: the run directory's name is checked
      against a closed form, which closes path traversal, and A01 rule 2 asks
      only that the identity be random; 128 random bits keep collisions out of
      reach, and a collision is drawn again.
    - *Errors.* The emitted module defines `SpoolRefusedError` and
      `SpoolInternalError` (exception taxonomy, `module:store_spool`); `store`
      re-raises the first as `RefusedError` with its reason and the second as
      `StoreInternalError`. Why: `RefusedError` and `StoreInternalError` are
      owned by `store`, which imports the spool, so the spool importing them
      back would be a cycle; moving them below `store` would change the
      taxonomy for every importer. The taxonomy callers see is unchanged.
    - *Ceilings.* `publish_spool_entry` refuses by the existing provider
      constants `RELEASE_CEILING_SPOOL_FILE_BYTES_MAX` and
      `RELEASE_CEILING_SPOOL_RUN_BYTES_MAX`, discarding the attempt's files
      first and raising the internal error when that discard fails. Why: the
      discard must use exactly the emitter's prefix — where generations
      failed — and the accounting (dot names excluded, a file at the same
      position subtracted, `>` not `>=`) is part of the layout.
    - *What stays in `store`.* The check that no SpooledFile record names the
      position, made before publishing (a named file is never overwritten,
      A18 rule 4); attempt numbers; which runs' spools are removed (`runs`);
      `FileFacts` from the returned digest, the content's length and the media
      type; and the reading of a record before its bytes.

58. **The `tools/list` schemas are `data_provider` constants.** Decision 22's
    closed rule for `inputSchema` stood in the `answer_request` note as a table
    of JSON forms, data in prose (SPEC_STANDARD §2, §15.3), and each generation
    wrote its own walk over the request models: ten samples of 2026-11-03 failed
    it in seven, and the first Route B after them failed it on `None`. Nothing
    of this walk needs a choice, so no generator writes it.
    - *The constants.* `MCP_CATALOGUE_OPERATIONS` (`string_tuple`) holds the
      State 5 catalogue order; `MCP_TOOL_INPUT_SCHEMAS` (`string_mapping`) holds
      each operation's schema as JSON text. A mapping is emitted sorted by key,
      so the order needs its own constant.
    - *The rule and its home.* The rule is unchanged and lives in
      `experiments/cabinet-kernel/build_tool_schemas.py`, which builds both
      constants from State 5 and the specification's request models. A changed
      request model needs that script run again.
    - *Drift.* `test_tools_list_serves_every_operation` derives every schema
      from the emitted models by the same rule on its own and compares it with
      the answer, so a model changed without the script fails that witness.

## Decision closed for the runner channel's typed seam (2026-11-21)

59. **The runner channel is read through one typed internal function.**
    Decision 50 made the contract-only transport models the sole source of
    the channel's shape, but named them only in notes: `read_runner_report`
    took `message: bytes` and returned `RunnerReport`, so the typed protocol
    between the two sides stood behind `bytes`, the uncertainty State 6
    forbids. The State 1 → State 6 model-closure transition (Workbench #147)
    found it: `RunnerWireMessage`, `RunnerWireOutput` and their eight
    variants were introduced by no contract. The owner decided on 2026-11-21
    that what crosses the sandbox boundary must be readable from the
    signatures alone, transparent and unambiguous, rather than reconstructed
    from prose.
    - *The seam.* The internal function
      `read_runner_messages(message: bytes) -> tuple[RunnerWireMessage, ...]`
      of `sandbox_runner` owns everything decision 50 says about accepting a
      message: line framing, UTF-8, strict JSON validation against the union,
      base64 validity of the file variants, the second returned message and
      the incomplete final line. It returns the messages accepted before the
      first invalid line and never raises for channel content.
    - *What stays with `read_runner_report`.* Its public signature and its
      `RunnerReport` are unchanged. It projects the accepted messages: trap
      order, resource hit, crashed flag and failure, the returned result, and
      the base64 decoding into `ReturnedOutput`, which cannot fail on text the
      seam has already validated.
    - *What does not change.* Decision 50 in full (the models, the codec,
      the framing, the failure semantics, Pydantic only in the kernel),
      decision 32's ownership, A03 and A20, and the 70 public operations. The
      writing side stays the program text `runner_source` returns: a string
      run by another interpreter cannot be typed by a signature, so its notes
      keep naming the same models, still the one source for both sides.
    - *Closure.* `RunnerWireMessage` in a signature introduces its four
      message variants; `RunnerReturnedMessage.outputs` introduces
      `RunnerWireOutput` and its four output variants. The imports of both
      runner scopes are decided again (`65_imports.json`).

## Decisions closed for processes, labels and flow nodes (2026-12-09)

K-18 to K-21 (A24–A26, K-20) reach State 6 with the contract forms States 1
and 5 carried here.

60. **A node inside a flow node is addressed by its enclosing levels.** Every
    record and value that names a node of a run keeps its own `node_id` and
    `map_index` — the node's own level — and adds `enclosing`, the flow nodes
    above it outermost first, each an `EnclosingLevel` of its `node_id` and
    the element index of that level, `None` when it is not mapped. A record
    of a flow version — a StandingGrant, a pinned implementation, a proof
    failure — adds `enclosing_nodes`, the node ids alone. Both are empty
    outside any flow node, so records of flows without flow nodes keep their
    fields and values and an old record reads as a new one with no
    enclosing level (State 1, Status). Order by node path compares
    `enclosing` node ids and then `node_id` element by element, a prefix
    first; element indexes follow in the same levels (A26 rule 7). The
    alternative, one string path, needs a separator a node id may not hold,
    which no State 2 rule refuses.
61. **`map_over` is a tuple of port names**, empty for a node that is not
    mapped, without repetition and in code-point order, so equal sets have
    one canonical form for the version's identity (A01 rule 1, K-20). The
    same holds for a ProcessStep's `flows` and `after` and for a
    ProcessVersion's `steps`, ordered by `step_id` (M30, M31). A process
    version's id is `content_identity` of a `ProcessVersionContent` — its
    `process_id` and steps in that form —, as a flow version's is of its
    `FlowVersionContent` (A01, M30).
62. **Labels cross as a tuple of texts in the request's order**, repetitions
    kept, so `catalogue.set_labels` refuses a repetition (A25 rule 1); a
    LabelSet holds them in code-point order. `page_flows`, `page_slots` and
    `store.page_records` take `binding_key: str | None`, which `catalogue`
    sets to the label: `store` binds a continuation token to the record type
    and that key instead of the filter, so the id set is derived again for
    each page (State 5, `flows.page_flows`): `continuation_token_content`,
    `encode_continuation_token` and `decode_continuation_token` take the same
    `binding_key`, and a token's `filter_digest` digests the key when one is
    given and the filter otherwise. The `flow_id` and `slot_id` selectors of
    the flow and slot page operations serve these two callers only and are no
    filter of `list_records` (State 5).
63. **`flows.read_flow` answers `FlowSummary`**: the Flow and its versions'
    ids in store order, the last the version recorded last, which
    `catalogue` lists for a flow with no active version (M12).
64. **`runs.runs_of_flows` answers `FlowRunFacts` with `ended_position: int |
    None`**, `None` exactly while the run has not ended; every run of the
    given flows is returned, in the store order of the Run records
    (`RunsOfFlowVersions` over every version of those flows, merged by store
    position without repeats), and no position is made up. It takes
    `flow_ids: tuple[str, ...]`: an empty tuple or a repeated id is
    `invalid_request` before any read, and a flow not held is
    `unknown_reference`, the first such in the given order (State 5,
    round-215 T1). Port digests are per port, a tuple
    for a `many` port.
65. **`run_graph.plan_run` takes `named_versions`**, every flow version a
    flow node of the pinned graph names at any depth, read by `runs` through
    `flows.read_flow_version`; `run_graph` reads no store (State 3).
66. **A process state is a tuple of `StepState`** discriminated by `state`;
    a waiting step names its `StepWaitKind` in A24 rule 6's order, with the
    runs or flow versions that kind carries and the other tuple empty.
    `flows.version_effect_class` is the one internal seam the proof and a
    listing share (M12, A26 rule 11).
67. **The store kept before K-18 to K-21 is read as it is; nothing is
    migrated** (owner, 2026-12-09). A field these decisions add —
    `enclosing`, `enclosing_nodes`, FlowNode's `flow_version_id` — holds
    its empty value, `()` or `None`, in a record written before, and a
    record read without it reads it so. A content identity leaves out such a
    field while it holds its empty value, and gives `map_over` its earlier
    form — `None` when empty, the one port's name as text when it holds one,
    an array in code-point order only when it holds several — so every
    identity computed before is computed again equal (A01 rules 1 and 4) and
    composing a version held already returns it. A Run read without
    positions keeps them `None` as M19 says: `Run.started_position` and
    `FlowRunFacts.started_position` are `int | None`, and `processes` applies
    A24 rule 5's ordering of such runs. The alternatives were a migration at
    start, which would change every flow version's identity, and an empty
    store, which would lose the runs.
    A record is decoded by the persistence backend's codec, never by a note
    (SPEC_STANDARD, codec registry), so the empty value is the field's
    declared default (SPEC_STANDARD 15.7, a compatible addition): every
    `enclosing` and `enclosing_nodes` of a stored record or of a key nested in
    one is typed `... = ()`, and the `| None` fields default to `None`
    (2026-12-10). Three readings the models cannot express are the
    backend's, open until its emitter carries them (owner, 2026-12-10: an
    emitter, not a migration): `map_over` stored in its earlier form, `null`
    or one port's name; the key columns `element`, `attempt` and `file`,
    compared as stored JSON text, which a key with an empty `enclosing` must
    still equal in its earlier form; and the `enclosing_nodes` column a
    `standing_grant_rows` table created before lacks.

## Decisions closed by the three-model reading of `runs` (2026-12-11)

Three models wrote `runs` from one Factory prompt of spec `16d41d87` and each
listed where the prompt made it guess (spec-workbench#265). Two of the places
are gaps of this state; the rest were decided and are now said where `runs`
reads them.

68. **A function element is given its whole address, and one operation writes
    an array's schema** (owner, 2026-12-11).
    - *Was.* `execute_function_element(run, node, map_index, inputs)` came
      with decision 32, before K-21; decision 60 gave every record and key of
      an element its `enclosing` but left this contract without it, while its
      notes read the pin by `enclosing_nodes`, count attempts through an
      `ElementKey`, spool under a `SpooledFileKey` and return a draft that
      all carry `enclosing`. The three models rebuilt the path from the pins,
      wrong inside a mapped flow node, or passed it around the contract.
      "The canonical array schema" (M21) was written by `flows`, `functions`,
      `effects`, `run_values` and `runs` and owned by none: the generated
      kernel built it by string concatenation in two modules and by
      `json.dumps` in three, so one list could get two `value_schema` texts
      and two `value_id`s, and a constant's declared schema could fail the
      proof against a text the run would store.
    - *Became.* `execute_function_element(run, node, element: ElementRef,
      inputs)` takes the element as `reach_operation_element` already does:
      its `enclosing`, `node_id` and `map_index`, `node` being the FlowNode
      of that `node_id`. `canonical_values.array_schema(items_schema: str) ->
      str` returns the canonical JSON text (A01 rule 1) of the object whose
      `items` is the given schema and whose `type` is `"array"`; a `many`
      port's stored schema is `array_schema` of its `value_schema`, a mapped
      node's list's is `array_schema` of its port's stored schema, and every
      module that writes or compares one calls it (A05 rule 2: the same
      schema is equal canonical JSON).
    - The owner's readings of the same list, for `runs`: the Run record is
      read once per advance, since a progress change alters neither its
      waiting points nor its outputs; a ready node's elements are all taken,
      one change each, before `plan_run` is asked again; every source of an
      element is delivered, and a misfit's NodeExecution has `detail_code`
      None and as `failure_detail` the reason of the first misfit in port
      name order; a run that recovery derives as ended is advanced, so
      `advance_run` writes its final change, and counts as advanced. `runs`
      never sees the SandboxResult, only the draft `execute_function_element`
      builds from it: the stop after a function execution is that draft's
      status `crashed` with `detail_code` `cleanup_failed`, which
      `judge_execution` gives exactly when cleanup was not confirmed (A03
      rule 4), the case in which the SandboxResult reports `stop_required`.

## Decisions closed by the three-model reading of `run_graph` and `effects` (2026-12-11)

The same three models wrote `run_graph` and `effects` from the Factory's
prompts of spec `16d41d87` (spec-workbench#265, the additions of
2026-12-11). No rule, model, contract, ceiling or outcome changes: each place
was decided by an earlier state or by the owner's readings below, and the
notes now say it where these modules read them.

69. **`plan_run` and `effects` say what their prompts made the models guess**
    (owner, 2026-12-11).
    - *Was.* `plan_run` did not say that an output of a mapped flow node an
      edge takes is, in every element, an inner node's recorded output: the
      `prove_version` note of phase `CARDINALITY` refuses any other path, but
      `run_graph` never sees it, and the models found no `PortRef` for a
      flow input passed through. A node over lists of unequal length was
      "ready with no element", against "a node none of whose elements can
      execute is not ready", its draft took "inputs as delivered" though a
      delivered list may be an `AssembledList` not yet written and the draft
      holds only `PortRef`s, and its `failure_detail` had no form (three
      models, three texts). `ElementState` had no conclusion for an element
      of a flow node, the guard of an edge from an unmapped flow node did not
      say which value it reads, and "delivered list over the ceiling" read
      as an input while the signal is `assemble_mapped_lists`' answer.
      In `effects`, "the record store wrote" did not name the record of the
      `RecordSet` `record_change` returns; "store order" did not say it is
      the order `read_records` answers in; `input_digests` had no source, the
      `StaleBinding` failure no `failure_detail`, a pre-send failure and a
      read send no moment for `started_at`, recovery no single time, and the
      re-raise as `StoreInternalError` no reach beyond direct calls.
    - *Became.* `plan_run` trusts the proof for a mapped flow node's taken
      outputs; a node over lists of unequal length is not ready and has no
      element, its draft has no inputs and as `failure_detail` the text of
      `canonical_bytes` of the JSON object of each `map_over` port's list
      length, keyed by port name (round-208: a string micro-syntax in a note
      is refused by the standard, so the owner's `a=2, b=3` became that
      object), and the readiness rule names it as never ready;
      no `ElementState` is given for an element of a flow node or for a
      mapped node whose list has not been delivered; a guard from an
      unmapped flow node reads the value feeding the named version's flow
      output; the ceiling signal is `ListsOverCeiling` from the assembly.
      `effects` returns the one record of its model in the `RecordSet`;
      store order is the order `read_records` answers in; `ActiveGrantOfNode`
      answers only an active grant; at most one requested approval counts;
      the key fields are taken in `idempotency_key_fields` order, which
      `content_identity` keeps from changing the key (decision 3);
      `input_digests` are `content_identity` of the bytes read for the
      payloads; a `StaleBinding`'s `reason` is the `failure_detail`; a
      pre-send failure starts at one `kernel_now` reading, the first step of
      the order `reach_operation_element` runs in and a read send at the reading
      `send_under_authority` takes when called; recovery takes one reading
      for every attempt; an output value has `media_type` None and a file
      output is spooled with its port's `media_type`, as in `runs`
      (decision 68); inputs are never a `FileFactsRef`, the invariant of
      `deliver_input`; a `RefusedError` or `UnknownReferenceError` of another
      module is re-raised as `StoreInternalError` whether
      `reach_operation_element` calls it itself or through its own module's
      functions.
    - Left to the Factory: exception constructor signatures and the types of
      helper annotations missing from a module's import list are the
      prompt's, not the spec's.

## Decision closed by the Route B stop on `canonical_values` (2026-12-11)

Route B of the spec with decisions 68 and 69 stopped on `canonical_values`:
the linker found the generated type check comparing a type name with the
text `"array"`, the value of `ARRAY_SCHEMA_TYPE_NAME`, and asked for the
provider symbol instead. Exempting the rule was refused; the cause is in the
spec.

70. **A schema type name is a row that names its value kind; no type name is
    a constant of its own** (owner, 2026-12-11; amends decision 68).
    - *Was.* The type names had three homes: `SCHEMA_TYPE_NAMES`, a tuple of
      strings; `ARRAY_SCHEMA_TYPE_NAME`, one of those strings again
      (decision 68); and `QUERY_SCALAR_SCHEMA_TYPES`, five of them again
      (A09). The note of `check_request_shape` named the placeholder types
      "string or integer" in prose, and no note said which value fits which
      name: a check that tells a value's type must name every type, and the
      only names the spec gave it were strings, so the models wrote them as
      literals.
    - *Became.* The enumeration `JsonValueKind` (`none`, `bool`, `int`,
      `real`, `str`, `list`, `dict`) names what a JSON value parsed by
      `parse_json_text` is; its values are not type names. The table
      `SCHEMA_TYPE_KINDS` (row `SchemaTypeKind`, key `type_name`) gives every
      type name of the supported schema subset its kind, one row per kind,
      `path_placeable`, whether A09 accepts a port of that type for a path
      placeholder, and `query_scalar`, whether A09 places a value of that
      kind as one query parameter; it replaces the three constants, as
      `SCHEMA_KEYWORD_FORMS` gives every keyword its `SchemaValueForm`.
      `schema_within_subset` accepts a type name a row holds;
      `fit_port_value` reads the row of a declared type and judges the value
      by the kind; `array_schema` writes the type name of the row whose kind
      is `LIST`; `check_request_shape` reads the `path_placeable` column for
      a placeholder and the `query_scalar` column for a query port. Code
      selects a row by its member and never writes a type name.
      `prepare_request` judges values, not declared types: it places a query
      value by its shape (null, list, mapping, anything else), the binding
      having been accepted by `check_request_shape` against `query_scalar`,
      so the rule of which value is of which kind stays in the one note of
      `fit_port_value`.
    - Decision 68 stands: `array_schema` is still the one writer of an
      array's schema; only where it takes the name from changes.
    - Not chosen: an enumeration whose values are the type names. It would
      hold the same strings as the table's keys, two homes in one closure
      (SPEC_STANDARD 15.4), or, without the table, depart from the form
      `SCHEMA_KEYWORD_FORMS` gives the keywords next to it.

## Decision closed by the Route B stop on `store` (2026-12-11)

Route B of the spec with decision 70 stopped on `store`: the draft gate
refused `hasattr`, which the generated module used to tell a model from a
plain value when it wrote a page filter as canonical JSON. `service_invoker`
had stopped the same way on 2026-12-10, and the accepted `service_invoker`
carries its own RFC 8785 writer. Regenerating was refused; the cause is in
the spec (`tools/owned_ops_scan.py`: the notes that ask for canonical JSON
without an operation that gives it).

71. **One operation reads a kernel value as JSON** (owner, 2026-12-11).
    - *Was.* `content_identity` held, in its note, the one reading of a model
      as a JSON value — fields under their names, nested models as objects,
      tuples as arrays, enumeration members as their value, None as null —
      but only for an `IdentitySubject`. `canonical_bytes` takes JSON text.
      `store.continuation_token_content` asked for "the SHA-256 of the
      canonical JSON" of a key or a filter, and `service_invoker.prepare_request`
      for the canonical JSON of a request description and of a body object,
      and neither module had an operation that gives it: each generation
      walked the model by its own means, and the gate refuses the walk the
      models wrote (`hasattr`, values typed `object`).
    - *Became.* `canonical_values` has the public operation
      `canonical_value_bytes(value: object) -> bytes`: the canonical bytes of
      the JSON value a model, an enumeration member, a tuple, a mapping keyed
      by text, bytes holding a value's canonical JSON, or a plain value reads
      as, by the reading `content_identity`
      already used, which now calls it. `store` writes a token's
      `filter_digest` as `content_identity` of the `BytesContent` of those
      bytes; `service_invoker` writes the body object, the query values and
      the description with it, and the request digest is `content_identity`
      of the bytes of the description. A model enters as its own JSON form,
      which the model writes with a union's tag, so no code reads a tag (the
      prompt's rule); bytes enter as the JSON value their text holds, the form
      a value's canonical JSON travels in, so the body is that object over
      each port's `canonical_json` (State 7 rounds 214–218). The bytes are
      those A01 rule 1 gave before — the accepted page tokens and every
      identity already held the tag: no digest, token or body changes.
    - Decision 1 stands: `canonical_bytes` still takes JSON text and is the
      one place JCS is written; the new operation writes the text and hands
      it over.
    - Not chosen: `canonical_bytes` taking a value. It is called with texts
      received from outside (decision 45), where the text, not a model, is
      what is judged.
    - Not chosen in this decision: the other notes that write "canonical JSON
      of" in prose (`plan_run`, `send_under_authority`,
      `handle_get_repair_view`) did not stop a generation; they are named for
      a later round.

## Decision closed by the Route B stop on `runs` (2026-12-11)

Route B of the spec with decision 71 stopped on `runs`, four of five
generations of the day: the model annotated `execute_function_element`'s
`inputs` as `tuple[StoredValuesRef | SpooledFilesRef, ...]` against the
contract's `tuple[PortRef, ...]`. Round 171 (2026-12-05) had answered the same
narrowing, three of ten then, with a note: trust the writer invariant, never
narrow the signature. A note that names the variants and forbids naming them
in the type is read as the type (`tools/owned_ops_scan.py
--variant-exclusions`: the two notes saying "never a FileFactsRef").

72. **A reference to a port's content has the type of its domain** (owner,
    2026-12-11).
    - *Was.* One union `PortRef` (`StoredValuesRef`, `SpooledFilesRef`,
      `FileFactsRef`) typed every record and contract that names a port's
      content, while two domains never meet in it: a run's records name
      stored values and spooled files, never facts only; a trial case names
      stored values only (`add_trial_case` is its writer), and a trial
      execution's outputs stored values or facts only (decision 12), never a
      spool. The notes held the difference in prose — `execute_function_element`
      and `reach_operation_element` "never a FileFactsRef", `execute_trial_case`
      "trust the writer invariant … is a StoredValuesRef" — and the models
      wrote that prose as the type the contract did not declare.
    - *Became.* `RunPortRef` (`StoredValuesRef`, `SpooledFilesRef`) types
      every record of a run — `Run`, `NodeExecution` and its draft,
      `EffectAttempt`, `ApprovalPreview`, `ElementSucceeded`, `MappedList`,
      `RecordedSource`, `DeliveredInput`, `InputMisfit`, `EmptyListOutputs`
      and the run's store changes — and the contracts of the run:
      `execute_function_element`, `reach_operation_element`,
      `send_under_authority`, `empty_list_outputs`, `record_flow_output`.
      A trial case's `inputs` and `expected_outputs` are
      `tuple[StoredValuesRef, ...]` in `TrialCase`, `TrialCaseContent` and
      `AddTrialCaseChange`; `TrialOutputRef` (`StoredValuesRef`,
      `FileFactsRef`) types a trial execution's outputs. The three notes no
      longer state what the types now hold.
    - `PortRef` stays where the kernel judges a reference instead of trusting
      it, or shows either domain: `add_captured_trial_case` takes any
      `PortRef` and refuses a `FileFactsRef` (A04 rule 7, R11, owner
      2026-10-23, required test 9), and `show_port_refs` shows the refs of
      runs and of trial cases alike. A narrower union is accepted wherever
      `PortRef` is.
    - Round 171's choice — the invariant is trusted where a member is read,
      not restated in the function's own annotation — stands: the
      restatement is now the spec's declared type, not the generator's.
    - Nothing stored or hashed changes: the discriminator `ref_kind` and every
      variant's fields are as before.
    - Not chosen: narrowing only `execute_function_element`. Its sibling
      `reach_operation_element` is called with `NodeExecution.inputs` and
      `ApprovalPreview.inputs`, so its narrowing reaches the records, and a
      contract narrower than the records it is fed from is the defect moved
      one module on. Not chosen: a table of reference kinds per record. The
      code looks nothing up: which references a record holds is its field's
      type, and a table would be a second home beside it.

## Decision closed by reading `send_under_authority` (2026-12-11)

After decision 72 the owner asked whether the one note left that names a
union's variants only to exclude one — `send_under_authority`'s "never a
FileListPayload" — hid wrong code because it had not stopped a generation.
The accepted `effects` is right: `send_prepared_request` writes only
`JsonPayload` and `FilePayload`, and `check_request_shape` refuses a binding
whose file output is not its only output or not `one` (A09 rule 3). But it
carries a branch for a `FileListPayload` that cannot arrive, raised as an
internal error against a note that says to trust, and no witness test sends
a file through an operation.

73. **What a service answers has its own type** (owner, 2026-12-11).
    - *Was.* `SendResult.outputs` was `tuple[PortPayload, ...]`, the union
      the kernel hands into a request and a sandbox, where a `many` file
      port is a `FileListPayload`. A service answers a JSON object or one
      file (A09 rule 3), and the note of `send_under_authority` held that in
      prose.
    - *Became.* `ServiceOutputPayload` (`JsonPayload`, `FilePayload`) types
      `SendResult.outputs`; the note no longer states it. `PortPayload`
      stays for what is handed in: `prepare_request`, `execute_function`,
      `add_trial_case`, `start_run`, and a sandbox's `SandboxResult`, whose
      function may answer a file list.
    - A09 required test 10 sends a file through a `read` and into a
      function, and a wrong `Content-Type` into `contract_violation`.
    - Nothing stored or hashed changes: `payload_kind` and every variant's
      fields are as before.
    - Not chosen: leaving the branch to the generator. Decision 72's reason
      holds: a fact of the domain belongs in the type, not in a note that
      names the variants.

## Decision closed by the Factory return on flow nodes (2026-12-12)

Route B run `cabinet_kernel-route-b-20261211T204152Z` over spec `4213268f`
(decision 73) stopped at `verify`, run `20261211_222411`: ten witness
failures. Three were faults of the witness tests against decisions 61 and A02
and were repaired in the Factory (`map_over` given as text, a function
output given a disclosure class). Seven are the generated `run_graph` and
`flows` against A13 required test 16 and A26 required tests 1, 2, 3, 5, 6
and 7. A26 and A13 already decide each case; this decision records which
notes let the generator read them otherwise.

74. **`plan_run` says where a flow node's ports come from, and
    `prove_version` that the inner failure keeps its phase.**
    - *Was.* `plan_run` took "a node's ports" from the `NodePorts` `runs`
      passes, "one per function or operation node", and nowhere said what
      the ports of a flow node are; `prove_version` says it for the proof
      (A26 rule 1) and `advance_run` for a flow node over an empty list. The
      generated `plan_run` looked up a `NodePorts` for every node and raised
      on the first flow node; it gave an unmapped flow node no inputs, so
      nothing inside it received a value. Two sentences apart, `NodePorts`
      were "matched … element indexes not compared" and "every element and
      record is matched on enclosing, node_id and map_index compared whole";
      the generated code compared a `NodePorts`' `enclosing` whole, so a
      node inside a mapped flow node, whose `enclosing` holds the element
      index, found none. In `prove_version` the parent "MUST fail in the
      NODES member … with the inner ProofFailure's phase": two phases in one
      sentence, and the generated proof answered `nodes` with the inner
      phase written into `reason`.
    - *Became.* `plan_run`: a function or operation node's ports are its
      `NodePorts`, found by node ids alone, since a `NodePorts` holds every
      level with `map_index` None and serves its node in every element; no
      `NodePorts` is passed for a flow node, whose input ports are the flow
      inputs and whose output ports are the flow outputs, by name, of the
      version it names in `named_versions` (A26 rule 1); the note on node
      path order says that only `NodePorts` are found without the element
      indexes. `prove_version`: the parent's check, made in phase `NODES`,
      returns a ProofFailure whose phase, port, edge and reason are the
      inner failure's, unchanged (A26 rule 2, A05 rule 1).
    - No rule, model, contract, ceiling or outcome changes. `runs` passes
      what it passed (decision 60, `advance_run`).
    - The third `flows` failure, a loop in the `CARDINALITY` phase that
      unpacks a node's input ports as a pair, is against no text: the note
      is right and is left as it is; the module is generated again with the
      note above.
    - Not chosen: passing a `NodePorts` for a flow node. `runs` would read
      what `plan_run` already holds in `named_versions`, and the two could
      differ.

## Decision closed by the second Factory return on flow nodes (2026-12-12)

Route B run `cabinet_kernel-route-b-20261212T001114Z` over spec `0434e7cf`
(decision 74) generated `flows` and `run_graph` again and stopped at
`verify`, run `20261212_011850`: ten witness failures. The witnesses decision
74 was made for pass. Eight of the ten are one reading of one `prove_version`
note; this decision repairs that note. The other two are the generated
`run_graph` and are left open here: `plan_run` is the largest operation of
the kernel by its notes (15 950 characters, above both operations decision 32
split), and the owner decides its shape after `flows` is clear.

75. **A closed set is a schema with `enum` or `const`, and nothing else is
    asked of it.**
    - *Was.* The `prove_version` note of phase `GUARDS` said the guard port's
      "schema is a closed set with enum or const". Decision 2 defines a closed
      set as a schema with `enum` or `const`, but the note did not say that
      this is the whole test, and "closed" is also what JSON Schema calls an
      object schema with `additionalProperties` false. The generated proof
      required that keyword and refused `{"enum": [...]}`, the guard schema
      of A05 (decision 30 item 7), in phase `GUARDS`; every flow with a
      guarded edge was unproven. The generation before read the same note
      the other way.
    - *Became.* The note says the port's `value_schema` has one of two
      keywords, which alone makes it a closed set whatever other keywords
      it has or lacks, and names the two by their rows of
      `SCHEMA_KEYWORD_FORMS`, the forms `distinct_scalars` and `scalar` of
      `SchemaValueForm` (State 7 round 224: the keywords have that home, so
      the note may not write them). `flows` imports the table and the
      enumeration.
    - No rule, model, contract, ceiling or outcome changes: A05 rule 1
      phase 4 and decision 2 stand as written.
    - Witnesses: `kernel_a05_exclusive_guards_share_input_port`,
      `kernel_a05_same_guard_value_edges_refused`, three A13 guard
      witnesses, `kernel_a14_cancel_with_unproduced_output`,
      `kernel_a15_one_record_per_conclusion` and
      `kernel_a26_mapped_flow_node_one_value_per_output`.

## Decision closed by the third Factory return on flow nodes (2026-12-12)

Route B run `cabinet_kernel-route-b-20261212T071846Z` over spec `b88fd3c0`
(decision 75) stopped at `verify`, run `20261212_082036`: every witness of
decision 75 passes and two fail, both on the `run_graph` generated for
decision 74 and reused since (its `plan_run` is held byte for byte in
code-factory#366). The owner chose to repair the two notes before deciding
whether `plan_run` is split (2026-12-12).

76. **`plan_run` derives the unequal-lists draft once, and finds a mapped
    flow node's element outputs by the flow output they feed.**
    - *Was.* Decision 69 has `plan_run` derive one `contract_violation`
      draft for a node mapped over lists of unequal length, and "that record
      concludes the node failed". The note did not say that the draft is
      derived only until the record stands. The generated `plan_run`
      derived it on every plan; `advance_run` wrote it and planned again,
      without end (`kernel_a13_unequal_lists_refuse_node`, a timeout).
      For a mapped flow node the notes said that an element succeeded "when
      every flow output of the version was produced" and that "a recorded
      ref keeps the port it was recorded under", and nowhere which ref is
      an element's value of the flow node's output port. The generated
      `plan_run` looked among an element's refs for one whose port is the
      name of the flow node's output; a ref carries the inner node's port,
      so none was found, the node succeeded with a `MappedList` of no
      elements and `assemble_mapped_lists` read no identity
      (`kernel_a26_node_path_order`, `internal_error`).
    - *Became.* The draft is derived only while no record with that status
      and no `map_index` stands in the trace for the node; once it stands
      the node has concluded failed, no draft is derived again and the node
      is never ready. A succeeded element's value of a mapped flow node's
      output port of a name is the output ref of the source that feeds the
      named version's flow output of that name in that element; it is found
      by the flow output its source feeds, never by its port's name, and the
      `MappedList` of an output an edge takes holds one ref per element in
      list order, never none.
    - The same draft's `detail_code` and `resources_used` are written "no
      detail_code, no resources_used" as its other absent fields are; they
      stay None.
    - *A group's conclusion is a table* (owner, 2026-12-12: a table written
      as prose is a defect, the models break on it). `plan_run` said in two
      notes how a mapped node concludes from its elements ("succeeded only
      when all succeeded, and one with a waiting element among failed ones
      waits") and an element of a mapped flow node from its inner nodes
      ("succeeded when every inner node succeeded or concluded
      skipped_by_guard"); the generated code wrote a chain of six tests in
      an order the notes gave only in part. `GROUP_CONCLUSION_RULES` (row
      `GroupConclusionRule`, key `conclusion`, total over `NodeConclusion`)
      gives every member conclusion a `rank` and the `group_conclusion` a
      group takes from it: `succeeded` 1 and `skipped_by_guard` 2 give
      `succeeded`, `upstream_failed` 3 and `failed` 4 give `failed`,
      `waiting` 5 gives `waiting`, `refused` 6 gives `refused`. A group
      concludes as the row of greatest rank among its members' conclusions;
      a group with a member not yet concluded has no conclusion unless a
      member waits. The rows restate A13 rules 5, 6 and 8 and A26 rule 8;
      `refused` stands above all because a run with a refused record is
      refused whatever else holds (A10, A13 rule 7). Both notes now read the
      table; `run_graph` imports it.
    - *Two more tables of `plan_run`.* `WAIT_REASON_RANKS` (row
      `WaitReasonRank`, key `reason`, total): `owner_approval` 2,
      `service_unreachable` 1, `outcome_unknown` 1; the run rests in the
      resting status of a waiting reason of greatest rank (A13 rule 8), where
      the note said "awaiting_approval winning over pending".
      `MISSING_OUTPUT_REASONS` (row `MissingOutputReason`, key
      `closed_by_guards`, total): true gives `skipped_by_guard`, false
      `not_produced` (A13 rule 7), where the note wrote both cases out.
      Neither had failed a generation; they are moved by the same rule.
    - No rule, contract, ceiling or outcome changes: decision 69, A13 and
      A26 rule 4 stand as written. Three row models and three tables are
      new.
    - Left open: whether `plan_run` is split. Its notes are 14, the largest
      of the kernel, and this is the third return on them in two days.

## Decision closed by the fourth Factory return (2026-12-12)

Decision 76 added three row models, so `models` changed and Route B run
`cabinet_kernel-route-b-20261212T091047Z` generated every module again. Its
rerun `…T095125Z` over spec `77da7619` reached `verify`, run
`20261212_105725`: the kernel did not start, and 179 of 186 command checks
failed on that alone.

77. **The code of an execution is written under one fixed name.**
    - *Was.* `execute_function` writes "the runner_source text, the code,
      and every input" into the exchange directory. The runner's file is
      named by `SANDBOX_RUNNER_FILE_NAME`; the code's file had no name. The
      earlier generations called it `implementation.py`; the generation of
      2026-12-12 wrote it under a temporary name without a suffix. The
      runner loads the code file with `spec_from_file_location`
      (`runner_source`, decision 30), which finds no loader for a name
      without a source suffix: every execution answered `crashed`
      ("unable to load code module"), `probe_sandbox` refused, and the
      kernel did not start.
    - *Became.* `SANDBOX_CODE_FILE_NAME` (`implementation.py`) is the name of
      the code file in the exchange directory; `execute_function` writes the
      code there and gives its path inside the environment as the
      `RunnerLaunch`'s `code_file`. `sandbox` imports the constant.
    - No rule, model, contract, ceiling or outcome changes (A03).
    - Not chosen: a rule in `runner_source` to load a file of any name. The
      loader would be chosen by hand in the runner, against decision 30's
      load "as by import".

78. **An answer is written as JSON by `canonical_value_bytes`, not by the
    surface's own walk** (owner, 2026-12-12).
    - *Was.* Decision 71 gave `store` and `service_invoker` the one reading
      of a kernel value as JSON and named three other notes for a later
      round; `answer_request` was in neither list. Its notes wrote the
      encoding of an answer in prose — "values as JSON text", "every field
      of an answer model", "a tuple … each written by the same rule" — and
      said nothing of an enumeration member. Each generation wrote its own
      recursive walk over an answer; the first run of
      `cabinet_kernel-route-b-20261212T091047Z` told an enumeration member
      by `hasattr(value, "value")` and the draft gate
      `reflective_attribute_access` refused the module. It is the fourth
      stop of this class (`store` 2026-10-24, `service_invoker` 2026-12-10,
      `store` 2026-12-11). `tools/owned_ops_scan.py`, written for the third,
      marks these three notes; its branch was not merged, so it was not run
      (spec-workbench#273).
    - *Became.* The JSON text of an answer is `canonical_value_bytes` of the
      handler's answer, handed over whole; `answer_request` walks no model.
      `SpooledFileContent` and `FixtureFileContent` are written as
      `canonical_value_bytes` of a mapping of the model field's JSON and the
      base64 text of the content, since the operation reads bytes as the
      JSON value their text holds. `surface` imports the operation.
    - The answer's JSON value is unchanged; its text is now canonical
      (members sorted, no whitespace). No rule, model, contract, ceiling or
      outcome changes.
    - Still prose, named here so they are not lost again:
      `handle_get_repair_view`'s continuation token ("the canonical JSON of
      the slot_id, the implementation set … and the store token") has no
      model for its content, and `plan_run` builds the JSON object of its
      unequal-lists `failure_detail` as text. Neither stopped a generation.
      `send_under_authority`'s "canonical bytes exceed" only measures bytes
      it holds and is no such step.

## Decision closed by the fifth Factory return (2026-12-12)

Route B run `cabinet_kernel-route-b-20261212T110819Z` over spec `3f988a18`
(decisions 77 and 78) reached `verify`, run `20261212_121917`: the kernel
starts, 106 of 187 command checks pass. 320 of 328 kernel tracebacks are one
`NameError` in the regenerated `surface`.

79. **A variant a note tells apart is a direct import of the module.**
    - *Was.* `handle_start_run` says "each ProducedOutput becomes
      ShownProducedOutput … each MissingOutput is kept as it is": the
      handler tells two variants apart, which SPEC_STANDARD 7 calls a
      checked type and a direct import. The imports table held
      `MissingOutput` in `uses` and `ProducedOutput` in `rejected`, "the code
      handles it without naming ProducedOutput": true of the code accepted
      then, which told the variants another way. `handle_list_records` must
      read a status value from a filter of either variant and its note said
      "an in_set filter" without naming the variants. The `surface`
      generated on 2026-12-12 wrote `isinstance` against `ProducedOutput`
      and `EqualsFilter`; the Factory completes a module's imports from
      `module_internal` alone, so both names were undefined and every run
      that is shown failed.
    - *Became.* `ProducedOutput` is a use of `surface.handle_start_run` and
      `EqualsFilter` of `surface.handle_list_records`, both `inspects` on the
      note that tells the variants apart; the `handle_list_records` note
      names `EqualsFilter` and `InSetFilter` and the `STATUS` member of
      `FilterField`.
    - No rule, model, contract, ceiling or outcome changes.
    - *The class, left open.* The gate `imports_code_unused` asks every use
      to be named by the committed code, so a symbol the accepted
      generation happened not to name is pushed into `rejected`; the table
      holds 161 rejected note mentions of models on that ground, 37 of them
      in `surface`. Each is true of one generation and unchecked for the
      next. The Factory's `tools.slicer report --code-dir` names the two
      symbols above ("undeclared imports the code uses") and is run by no
      route. Reviewing the 161 rows and wiring that report are the owner's
      decisions.

80. **The runner leaves standard output and error as it received them.**
    - *Was.* The `runner_source` note on the returned message ended "It
      writes nothing to standard output or standard error": a property of
      the program's own writing, said in a sentence that also reads as a
      step. The `sandbox_runner` generated on 2026-12-12 took the step and
      closed descriptors 1 and 2 before loading the code. A function that
      prints then raises `OSError` (bad file descriptor) from its `print`,
      before its own exception: the execution is `crashed` with the wrong
      failure, and a function that prints and returns is `crashed` instead
      of succeeding. Verify run `20261212_143325`, check
      `kernel_a15_failure_detail_bounded_no_secret` (cause D of the
      handoff of 2026-12-12). A03 rule 6 already says the kernel does not
      interpret what the code prints and keeps none of it; no note said
      that printing is allowed.
    - *Became.* The sentence leaves that note; a note of its own says the
      program gives the loaded code standard output and standard error open
      as the environment received them — neither closed, replaced nor
      redirected — so what the code prints is discarded outside the program
      and never makes an execution `crashed`, while the program's own
      messages go to the channel alone. State 7 round 235 found the first
      wording ("the program MUST write only to the channel, never to
      standard output") forbade the code's print too, the code running
      inside the program, and read as a prohibition under `[BEHAVIOR]`.
    - No rule, model, contract, ceiling or outcome changes (A03, decision 32).
    - *Left as it is.* Where the two streams lead is `sandbox`'s: the
      generated `execute_function` starts bubblewrap with both on the null
      device, which no `execute_function` note states. It is correct in the
      accepted code; stating it would regenerate `sandbox` and is not part
      of this decision.

81. **The audit hook judges an open by the path it names.**
    - *Was.* The trap note says the audit hook raises "on opening any path
      outside the exchange directory and the readable_paths" (A03 rule 4)
      and says nothing of an open event whose first argument is a descriptor
      number. Route B `cabinet_kernel-route-b-20261212T163736Z`, the first
      after decision 80, regenerated only `sandbox_runner`; its hook passed
      every first argument to the path check, which raised `TypeError` on
      the number. Loading the code makes such an event: the interpreter
      caches the module's bytecode in the exchange directory, opening the
      path — judged and allowed — and then wrapping the descriptor it got.
      Every execution, `probe_sandbox`'s included, was `crashed`; the kernel
      did not start and verify run `20261212_174131` failed 182 checks. The
      accepted runner before it skipped a number: a choice of that
      generation, not of the specification.
    - *Became.* A note of its own: the hook judges only an open that names
      a path; an open event whose first argument is a descriptor number
      names no path and is neither judged nor a trap hit.
    - No rule, model, contract, ceiling or outcome changes. A03 rule 4 names
      paths, and its traps classify ordinary attempts; the isolation of rule
      1 is the security boundary.
    - Measured on a scratch copy of the product tree with only that skip
      added to the generated runner: 239 semantic tests pass, 18 fail — the
      16 of causes A–C and two that fail only in the scratch directory (a
      socket path too long, a spec file the copy does not hold).

82. **`plan_run`: a node's conclusion decides the run, a closing conclusion is a
    table, a source keeps its variant.** Verify runs `20261212_143325` and
    `20261212_184721` fail sixteen checks on three defects of the generated
    `plan_run`, each read in the code (causes A–C of the handoff of
    2026-12-12).
    - *Was, A.* The note on the status says "succeeded when every node's
      conclusion has lets_run_succeed" (decision 33). The generated status
      took the root group's conclusion and, besides, tested
      `lets_run_succeed` of the conclusion of every NodeExecution of the
      trace, so an operation retried after `service_unreachable`, or an
      unknown outcome resolved by the owner, ended the run `failed` (ten
      checks: A09, A10 ×2, A11 ×5, A13 resolved unknown, A14 resume).
    - *Became, A.* The same note says the conclusion is one per node, the
      one derived from its elements, never one per NodeExecution: a record a
      later attempt of its element superseded concludes nothing. The run's
      rule stays decision 33's (`lets_run_succeed`); a group's stays
      decision 76's (`GROUP_CONCLUSION_RULES`). The two agree on every
      member today; the run is not a group, and no third rule is written.
    - *Was, B.* A13 rule 4: a port that can no longer receive a value
      because every edge into it is disabled "or comes from a skipped node"
      skips its node. Two notes named the member `skipped_by_guard` in prose
      — a subset of `NodeConclusion` that sets a category, an allow-list
      SPEC_STANDARD 2 asks as a table. The generated `incoming` let an
      edge from a skipped node, whose delivery is `undecided` by
      `EDGE_DELIVERY_RULES`, reopen the port: a node behind it was never
      skipped and the flow output stayed `not_produced` (four checks, A13).
    - *Became, B.* `PORT_CLOSING_CONCLUSIONS` (row `PortClosingConclusion`,
      key `conclusion`, total over `NodeConclusion`; `closes_port` true for
      `skipped_by_guard` alone), written by the data room. The skip note and
      the missing-output note read it; the skip note says such an edge
      closes the port whatever its delivery, undecided included.
    - *Was, C.* The helper that gives a source the port it reaches knew
      `RecordedSource` and `MappedListSource` and turned every other source
      into the second: a `ListElementSource` passed through an unmapped flow
      node inside a mapped one lost its `map_index` (two checks, A26). No
      note said what such a source keeps.
    - *Became, C.* The sources note says a source that reaches another port,
      along an edge or through an unmapped flow node planned as wiring,
      keeps its variant and every field but its port.
    - The first sentence of the edge note loses its list of kinds of
      fallback ("no fallback status, delivery or effect exists" → "has no
      fallback"); the lint read the list as data, and its earlier
      `not_data` judgement belongs to the old text.
    - No rule, contract, ceiling or outcome changes; one row model and one
      table are new. Not chosen: splitting `plan_run` (the owner's open
      question 1 of the handoff); this repairs the three defects in its
      notes.

83. **`advance_run` finds the next node's ports by node ids, as `plan_run`
    does.** Verify run `20261212_205134`, after decision 82: two checks fail
    (A26 required tests 3 and 6), each with `internal_error` from `runs`,
    read by replaying them on a copy.
    - *Was.* Decision 74 said for `plan_run` that a `NodePorts` is found by
      node ids alone, since it holds every level with `map_index` None and
      serves its node in every element. `advance_run` says that `runs`
      passes such `NodePorts` and checks a node's inputs and outputs against
      its ports, but not how it finds the ports of `plan_run`'s next node,
      whose `enclosing` holds the element index inside a mapped flow node.
      The generated `runs` compared the `enclosing` whole and raised "node
      is absent from pinned graph" on the first inner node of a mapped flow
      node. Decision 82's earlier defect (cause C) had hidden it: the run
      never reached such a node.
    - *Became.* The `advance_run` ports note says the ports of `plan_run`'s
      next node are those of the one `NodePorts` whose node ids of
      `enclosing` and `node_id` equal the next node's, its element indexes
      not compared. Matching on node ids alone, a copy of the generated
      `runs` passes both checks.
    - No rule, model, contract, ceiling or outcome changes; decision 74
      stands and is extended to `runs`' own lookup.

## Decision for the four planning operations (2026-12-13)

84. **One plan, four typed decisions.** State 3 round 212, State 4 rounds
    186–188 and State 5 round 227 keep the signature and answer of
    `run_graph.plan_run`. Only that facade calls the companions. The new
    records in the operations closure are contract-only values. They are
    compared by content within a derivation and have no identity, clock or
    lifetime of their own outside it. None is a stored record, a new product
    object or a wire format. The supplied `now` is shared by all drafts.

    - **Wiring.** `derive_run_delivery` takes one `DeliveryQuery` per
      receiving node or graph output set. A node target is its full
      `ElementRef` without a local index. No target means the outputs of
      this graph instance, never a draft. Ports are the receiving declarations.
      The facade gives every incoming `EdgeEvidence` in original edge order
      with its source port’s `PortDelivery` and the recorded guard source
      only for a guarded successful source. State 7 exposed a missing fact
      in this contract. Pass the producing node’s `origin_conclusion` when
      known so that delivery alone can apply both provider tables to it.
      For wiring and graph inputs leave that conclusion absent and carry
      the individual port facts through.
      incoming availability. Constants name the receiving port. A present
      source keeps its variant and original reference (decision 82).
      Without a source, failure and guard closure are distinct, mutually
      exclusive facts. With neither, the port is still open. The
      `DeliveryResult` associates each edge state with its edge, each
      port state with its receiving name and at most one draft with the
      whole node. The facade uses port facts for discovery and takes
      drafts only with settlement known from this history. A settled
      target yields none. Drafts never become evidence within this plan.
    - **Positions and selection.** `choose_run_node` has two calls with
      different evidence and results. The `ReadinessQuery` and
      `ReadinessResult` tags must match. A `PositionQuery` supplies all
      received inputs of one `PlanningNode` (the node and its indexed
      enclosing path). Its `NodePositions` gives one `ReadyElement` per
      candidate position before selection applies the history (decision 85). An unmapped leaf
      or a mapped empty case has one without an index, distinguished by
      the node's mapping. Unequal lists give no positions and one
      `LengthMismatch` with a `MappedPortLength` per mapped port.
      An unavailable ordinary input precludes discovery, hence also
      length refusal. Unmapped flow wiring needs no position.
      A `SelectionQuery` supplies discovered candidates and node results
      across expanded instances, matched by full node address. The
      enclosing positions identify the sibling sets and the inner choices
      of each mapped flow. A nonempty mapped flow competes through its
      runnable descendants. Selection compares sibling names and, within
      a selected mapped flow, positions before inner names. Only the
      global winner may yield a length draft (A13 rules 2 and 10).
      `SelectionResult` holds either that draft or the next node, neither
      when no work remains. It never holds both. A refusal candidate is
      never an executable node. A recorded refusal settles it (decision 76).
    - **Conclusions.** `conclude_run_node` takes the run context for
      operation evidence (A11) and one `NodeEvidence`. Its trace preserves
      store order. Positions absent means discovery has not supplied them.
      Whole-node evidence remains visible even then. The `NodeResult`
      carries the addressed node, its own function or operation element
      states, the conclusion when known and available output sources.
      An absent conclusion is unsettled. The facade collects inner states
      separately, once. For a mapped flow, pass one `FlowMember` per
      actual index in list order with the inner node results and port
      deliveries at the named version's outputs. Unmapped wiring passes
      individual ports through. An empty mapped flow has no inner members.
      Its successful whole-node record supplies its lists and excludes
      reselection. Only output declarations taken by edges enter assembly.
      A flow output name locates a source, whose recorded port can have
      another name. A ceiling failure withholds the entire group of lists.
    - **Rest.** `summarize_run` receives a `SummaryQuery` with refusal
      evidence, effective node results (each mapped group once, unmapped
      wiring expanded), waits from all addressed elements, draft and work
      availability, and root output port states. The facade uses the
      `PlanSummary` status, waits and produced and missing outputs in
      `RunPlan`. Its suppression flag removes both drafts and selected work
      on owner refusal. Decisions 33 and 43 keep the existing provider
      tables authoritative and ended runs free of waits.

    Carry to State 7 the call order and reporting order of State 4.
    In particular replace the older unconditional length draft in the
    planning notes. With a ready sibling a and mismatched z, a goes first.
    With a closed ordinary input, z receives only the propagation draft.
    An unreachable read records an attempt and leaves the element waiting.
    Exercise those cases and the empty-flow replay before release.

85. **Settlement is a table, element states are total, and only selection
    reads the history.**
    - *Was.* Route B `20261214_001347` over spec `ce52bfe8` stopped at
      verify; 24 tests of A10, A11, A13 and A26 failed. Three models
      (Opus, Sonnet, Haiku) then generated `run_graph`, `run_conclusions`
      and `run_readiness` from the Factory's own prompts of that spec. All
      nine candidates passed the static gates; they diverged where the texts
      left a choice open:
      1. `choose_run_node` excluded "terminal nodes" — prose, with
         `NodeConclusion` not among its imports. Every model excluded a
         waiting node, so a group with one waiting element lost its other
         positions (A26: 8 waits of 16 before resume). After the Factory
         printed the enum values the models read "terminal" as "not
         waiting", still guessing at the other members.
      2. `conclude_run_node` reported a state "per reached or pending
         element"; `choose_run_node` offered "only elements with
         ElementNotReached". Whether an unreached position has a state was
         said nowhere. In 4 of the 9 writer × reader pairs a leaf with any
         result was never selected again: an operation element resolved
         `not_applied` (A11 rule 3, not reached) stayed unsent.
      3. `plan_run` used positions "before filtering by history" (also in
         decision 84), a rule written nowhere. One model dropped every
         element with a trace record, another filtered nothing.
      4. "SelectionQuery supplies discovered candidates" named none. Two of
         three facades did not pass an empty mapped flow, whose single
         action then never ran and the run ended without its record.
      5. Each model defined "settled" its own way, and one found the order
         circular: delivery needed settlement, settlement a conclusion, the
         conclusion positions, and positions delivery.
    - *Became.*
      1. `NODE_CONCLUSION_SETTLES` (row `NodeConclusionSettlement`, key
         `conclusion`, total over `NodeConclusion`): every conclusion
         settles a node except `waiting`. A settled node takes no further
         work, receives no propagation draft and is never a selection
         candidate. An absent conclusion is no row and does not settle.
         The rows restate A13 rules 5–7, A10 and A14 (only people end a
         wait) and A26 rule 8 (a wait cannot block later positions).
         `run_readiness` and `run_delivery` read it; `data_provider` owns it.
         Not chosen: a column of `NODE_CONCLUSION_EFFECTS`. Decision 33 put
         two readings in one table because both are asked together of
         every conclusion; this one is asked by other modules, and a new
         column would change a row model `runs`, `store` and `surface` read.
      2. `DeliveryQuery.settled: bool` becomes `target_conclusion:
         NodeConclusion | None`. The facade passes the receiving node's
         conclusion from its whole-node records; delivery applies the table,
         as `origin_conclusion` lets it apply the other two (decision 84).
         The facade interprets no conclusion (State 3). This breaks the
         cycle: a propagation draft arises only when an input can no longer
         arrive, so the node has no positions and whole-node records are all
         that can settle it.
      3. For a function or operation node with positions, `NodeResult`
         holds exactly one `ElementState` per position, in index order,
         `ElementNotReached` where nothing is recorded; without positions it
         holds none. `choose_run_node` offers at such a node only elements
         whose state is `ElementNotReached`, and never meets a position
         without one. A flow has no element states; the single action of an
         empty mapped flow competes while the node is unsettled.
      4. The facade filters nothing by history. `SelectionQuery.candidates`
         holds every `NodePositions` the facade obtained in this plan, of
         every node kind — leaf, empty or nonempty mapped flow, length
         mismatch — and `results` every `NodeResult`. Only `choose_run_node`
         applies the history, through 1 and 3. Decision 84's "before
         filtering by history" now reads "before selection applies the
         history".
    - Decisions 33, 76, 82 and 84 stand: no product rule, table value,
      operation signature or caller-facing answer changes. One row model and
      one table are new; one field of a contract-only query is retyped.
    - Not decided here: whether the Factory prompt assembler prints the
      values of an enumeration seen only through a field (a Factory task,
      2026-12-14), and the 16 failures of `fit_port_value` (A02, A08), which
      lie outside these modules.

## Decision closed by the Route B stop of 2026-12-14

Route B run `cabinet_kernel-route-b-20261214T172145Z` over spec `8b0411a3`
stopped at the draft gate of `canonical_values`: the candidate's
`_parse_json` wrote `getattr(error, 'pos', 0)` and
`reflective_attribute_access` refused it, without repair.

86. **A refusal of a JSON text names the condition and a position, and
    `parse_json_text` refuses as `canonical_bytes` does, depth first.**
    - *Was.* `canonical_bytes` asked for "a reason naming the first
      offending item in text order" and said nothing of what naming an item
      is. The candidate named a position: it caught `ValueError`,
      `TypeError` and `RecursionError` together and probed the caught
      exception for `pos`, which only `JSONDecodeError` holds. The accepted
      generation named items by quoting them (`repeated object member
      {key!r}`, `non-finite number {value!r}`); `translate_failure` hands
      that reason to the caller as the reason of `invalid_request`, and its
      security note says a kernel message holds no stored value.
      `parse_json_text` refused "exactly the texts canonical_bytes refuses
      after its depth check": read as written, a well-formed text nested
      deeper than `json_depth_max` is not refused and is parsed by
      recursion, which decision 42 forbids. Two accepted generations
      differ here: one checks the depth in `parse_json_text`, the other
      does not; the refused candidate caught `RecursionError` instead.
      This is the fifth stop of the class decision 78 counts.
    - *Became.* A reason of `canonical_bytes` names the condition the first
      offending item breaks and quotes no part of the text; for a text that
      is not well-formed JSON it names the character position at which the
      parser found it malformed. How the code obtains the position is left
      to the static gates (State 7 round 259: a note states behaviour, not
      the mechanism).
      `parse_json_text` refuses exactly the texts `canonical_bytes` refuses,
      its depth check included and first, with the reason `canonical_bytes`
      gives.
    - Decisions 42 and 70 stand. No rule, model, contract, ceiling or
      outcome changes: a text reaches `parse_json_text` only after its depth
      was checked where it entered (decision 42), so the same texts are
      refused with the same code; only the text of a reason and the place of
      the depth check are fixed.
    - Not chosen: an enumeration of refusal conditions as the reason's
      home. No model carries the reason; the caller sees it only as
      bounded text (`translate_failure`), and no rule reads it.

## Decision closed by the Route B stop of 2026-12-14, evening

Route B run `cabinet_kernel-route-b-20261214T203351Z` over spec `cca6ca23`
stopped at the draft gate of `run_conclusions`: the candidate's
`conclude_run_node` read `member.conclusion` of each `FlowMember`, and
`model_attribute_unknown` refused it, without repair. `FlowMember` has
`map_index`, `members` and `outputs` only.

87. **A position of a mapped flow concludes as the group of its members'
    conclusions.**
    - *Was.* The grouping note of `conclude_run_node` said "for a mapped
      flow first group each FlowMember's effective inner results". It
      named neither the field that holds those results nor that a position
      has no conclusion until it is grouped. Decision 76 had made the group
      a table and decision 84 had `plan_run` pass one `FlowMember` per
      position "with the inner node results"; neither said in the note
      where a position's conclusion comes from. The accepted generation of
      export `d44a64a0` grouped `member.members` in a helper of its own;
      the refused candidate took the conclusion for a field. This is the
      sixth stop of the class decision 78 counts.
    - *Became.* Each `FlowMember` is one position. It concludes as the
      group, by `GROUP_CONCLUSION_RULES`, of the `conclusion` of every
      `NodeResult` in its `members`; a successful position with a named
      output that has no source among its `outputs` concludes failed. The
      node then groups the conclusions of its positions by the same table.
      The note names that conclusion as the `FAILED` member of
      `models.NodeConclusion` (State 7 round 261, SPEC_STANDARD 15.3.1).
    - Decisions 76, 82, 84 and 85 stand. No rule, model, table, contract or
      outcome changes; only the note names where a position's conclusion
      comes from.
    - Not chosen: a `conclusion` field on `FlowMember`. The position's
      conclusion is derived from evidence the facade already passes;
      storing it would let the facade and `conclude_run_node` disagree.

## Decision closed by the Route B stop of 2026-12-15

Route B run `cabinet_kernel-route-b-20261214T232339Z` over spec `0d762ba9`
stopped at the draft gate of `store`: the candidate built every `RecordSet`
with the one field of a record type, `RecordSet(activations=records)`, and
`model_constructor_missing_required_field` refused 81 such constructions,
without repair.

88. **An empty field of a record set is an empty tuple, given.**
    - *Was.* `read_records` answered a `RecordSet` "with every other field
      empty" and "an empty RecordSet"; `page_records` and `record_change`
      named the fields they fill and nothing of the rest; `handle_list_records`
      answered `ShownRecords` "whose other fields are empty". Every field of
      both models is a tuple with no default (22 and 14 fields), so "empty"
      left open whether a field is given empty or left out. The generations
      read it three ways: export `d44a64a0` gave every field; export
      `abe1c7ba` called `RecordSet()` with no field, which the draft gates
      did not refuse and which fails when it runs; this run gave one field.
      Seventh stop of the class decision 78 counts.
    - *Became.* The four notes say that every field holding no record is an
      empty tuple and that each field is given, none having a default; an
      empty answer is a `RecordSet` whose every field is an empty tuple.
      The four notes state it with `MUST return` (State 7 round 263,
      SPEC_STANDARD 2).
    - Decisions 20, 24, 28 (store T6) and 69 stand. No model, contract or
      outcome changes; the answer each note describes is the same value.
    - Not chosen: a default `()` on every field of both models, as
      `enclosing` has. It would change 36 fields for a reading the notes can
      state, and a reader of either model would no longer see that a field
      left out is a choice. Owner, 2026-12-15: the requirement is stated in
      the notes.
    - Found by scanning every generated draft of the Factory exports against
      its own spec for a model built without a required field: only these
      two models, the record sets keyed by type, are built partly filled.

## Decision closed by the verification of 2026-12-15

Route B run `cabinet_kernel-route-b-20261215T002238Z` over spec `733daeab`
generated, built and deployed every module and stopped at verify: 114
blocking checks, 106 of them one failure. The generated `prove_version`
refused every edge into a flow output, "edge target does not exist", so no
flow with an output was proven.

89. **An edge's flow endpoint port is found in the version's inputs or
    outputs, whatever its direction.**
    - *Was.* The EDGES note said the source "exists as an output port of a
      node or an input port of the flow, then the target as an input port of
      a node or an output port of the flow, a port of the other direction
      not counting". The generated helper looked for the target of an edge
      at the flow endpoint among the version's `outputs` and then kept only
      ports whose `direction` is `input`: a flow output's direction is
      `output`, so every edge into a flow output failed. Earlier
      generations found the endpoint port by its field and passed. Eighth
      stop of the class decision 78 counts, the first at verify.
    - *Became.* At a node the source is a port of direction `OUTPUT` and the
      target one of direction `INPUT` (`models.PortDirection`); at the flow
      endpoint the source is a port in the version's `inputs` and the target
      one in its `outputs`, found by the field that holds it, whatever its
      direction. A node port of the other direction does not count.
    - A05 rule 1 phase 3 stands: "a port of the other direction does not
      count" keeps its meaning, a flow input never being a target nor a flow
      output a source. No rule, model, contract or outcome changes.
    - Not chosen: requiring the stored direction of a flow endpoint port.
      No rule fixes it, and the field already says which end it is.

## Decision closed by the verification of 2026-12-15, morning

Route B run `cabinet_kernel-route-b-20261215T010815Z` over spec `b106ef54`
generated, built and deployed every module and stopped at verify: 71
blocking checks. Each cause was confirmed by replaying the failing checks
on a copy of the deployed kernel with the one defect changed: five causes
cover 70 checks, the seventy-first being the focused run of the same tests.

90. **Five readings the verify of `b106ef54` exposed.**
    - *Was, A (58 checks, `internal_error`).* The `plan_run` note said "use
      the resulting conclusion and output sources for downstream delivery".
      A `NodeResult`'s `outputs` hold `InputSource` values, each the source
      itself with its port; a `FlowMember`'s `outputs` hold `PortDelivery`
      values that carry a source. The generated `plan_run` read every
      node's outputs as deliveries and asked a `RecordedSource` for its
      `source`, so every run with a node feeding another failed at start.
      Ninth stop of the class decision 78 counts.
    - *Became, A.* The source of an output port is the value among the
      `NodeResult` outputs with that port, itself a source and never a
      `PortDelivery`, unlike a `FlowMember`'s outputs. The note does not
      name the union `InputSource`, which `run_graph` does not import
      (State 7 round 266).
    - *Was, B (5 checks, A13).* `conclude_run_node`: "Before execution leave
      the node unconcluded" for an empty-list action, while its return note
      gives such an action's one unindexed `ElementState` holding
      `ElementNotReached`. The generated module returned no element state;
      `choose_run_node`, which offers only `ElementNotReached` elements,
      found no work and the run ended `failed` without a record.
    - *Became, B.* Before execution a function node's conclusion is absent
      and it still gives its one unindexed `ElementState` holding
      `ElementNotReached`; an operation node gives one holding the answer of
      `operation_element_conclusion` and concludes from it as any operation
      element does, `ElementNotReached` leaving it absent; a flow node's
      conclusion is absent (decision 85, 2; State 7 round 266).
    - *Was, C (5 checks, A13 and A26).* Decision 84 gives `summarize_run`
      "effective node results (each mapped group once, unmapped wiring
      expanded)"; the note said "effective root results" without saying
      what they are. The generated `plan_run` passed an unmapped flow node's
      own result, whose conclusion is always absent, so a run through one
      ended `failed` with its outputs produced.
    - *Became, C.* The effective root results are the `NodeResult` of every
      root node, an unmapped flow node replaced at every depth by the
      effective results of the graph it names, a mapped flow node given once
      by its own result: decision 84's words, now in the note.
    - *Was, D (1 check, A26 required test 4).* The CYCLES note says every
      walk of one version's nodes and edges in any phase completes for a
      chain as long as `RELEASE_CEILING_FLOW_EXPANDED_NODES_MAX` allows; the
      generated DISCLOSURE phase found the class that can reach a source by
      recursion and a chain of 4096 nodes ended on the recursion limit.
    - *Became, D.* The note that defines the class that can reach a source
      says that finding it is such a walk and repeats the requirement.
    - *Was, E (1 check, A09 required test 7).* The outcome order makes a 2xx
      whose body holds the credential `contract_violation` and a 4xx
      `operation_refused`. The generated `send_prepared_request` tested the
      credential before the status, so a 401 echoing the key became
      `contract_violation`.
    - *Became, E.* The `failure_detail` note says the credential bytes make
      `contract_violation` only of a 2xx answer and in any other answer
      leave the outcome as the order gives it, deciding only the text; the
      member is named `CONTRACT_VIOLATION` of `models.ServiceOutcome`.
    - D and E were against texts that already decided them; each requirement
      now also stands where the generator reads the step it governs.
    - Decisions 69, 82, 84 and 85 and A09 rules 5 and 7 stand. No rule,
      model, contract, table, ceiling or outcome changes.

## Decision closed by the Route B stop of 2026-12-15, morning

Route B run over spec `9dd92ed0` stopped at the draft gate of `runs`: the
candidate's `derive_run_answer` asked `hasattr(conclusion, "approval_id")`
of the answer of `operation_element_conclusion`, and
`reflective_attribute_access` refused it.

91. **A wait's approval id is read from an `ElementWaiting` answer.**
    - *Was.* The `derive_run_answer` note carried, for a wait on the
      owner's approval, "the approval_id that operation_element_conclusion
      gives". That operation answers the union `ElementConclusion`; only its
      `ElementWaiting` variant has `approval_id`. The note named no variant,
      and the candidate probed the answer for the field. Tenth stop of the
      class decision 78 counts.
    - *Became.* The approval id is that of the answer when it is an
      `ElementWaiting`, the only variant with the field; any other variant
      gives none. The note's two other sentences of the function state
      their requirement with MUST (SPEC_STANDARD 2, as round 263 asked of
      `store`).
    - A10 and A14 stand; no rule, model, contract or outcome changes.

92. **An edge takes the output its guard is read from.**
    - *Was.* The `plan_run` note gave `conclude_run_node` "exactly the
      output declarations taken by outgoing edges" and said nowhere what an
      edge takes. The generated `plan_run` took the `from_port` of each
      outgoing edge alone, and `conclude_run_node` gives a leaf's outputs
      for its taken declarations only, so a guard port that no edge leaves
      by had no source. The `plan_run` note then promised that "the flow
      proof guarantees a recorded stored value there"; the proof (phase
      `GUARDS`) guarantees only that the guard port is an output of one
      cardinality of the edge's own source node, whose `map_over` is
      empty. `guard_source` was omitted, and the `derive_run_delivery`
      note read every guarded edge without it as a mismatch ("Otherwise
      guard_matches is false"), against State 5, which makes a missing
      recorded guard value `internal_error`. Every guarded edge from such
      a port was disabled: both branches concluded `skipped_by_guard` and
      the run ended `succeeded`. Operator scenario S5 (accepted kernel of
      code-factory#396, spec `bea80890`): at a sum of 700 the invoice
      was not sent to Billing and the run ended without an error. The
      witness of A13 required test 2 wires its guard port to a flow output
      as well, so the verify passed. The class decision 78 counts, found
      after acceptance by operator scenarios rather than by a stop.
    - *Became.* An outgoing edge takes its `from_port` and, when it has a
      guard, its `guard_port`; a guard port is taken even when no edge
      leaves by it. Because the guard port is taken, the origin's success
      gives its recorded source and `plan_run` supplies it as
      `guard_source`. A successful guarded source without a `guard_source`
      holding a `StoredValuesRef` is a missing recorded guard value:
      `derive_run_delivery` raises it as `StoreInternalError`, the
      broken-invariant form `empty_list_outputs` uses, and never reads it as
      a mismatch. A13 required test 17 is witnessed with a guard port that
      no edge leaves by.
    - *Was, the flow node (2026-12-15, after the probe).* The `GUARDS` note
      checked the guard port against the edge's source node as written, so
      an edge from a flow node was proven whenever the flow output was a
      closed set, though the named version may feed the data output and
      the guard output from different inner nodes. A probe on the same
      kernel (flow node `f`, its `amount` fed by `s`, its `verdict` by `p`,
      `bill` guarded on `verdict`) was proven and, at 700, concluded `bill`
      `skipped_by_guard` when `amount` arrived, before `p` had run. K-21
      and A26 already decide it: the parent is proven as if the named graph
      stood in the node's place, and A05 phase 4 asks the guard port to be
      an output of the edge's own source node. Under substitution `s` and
      `p` are two nodes, so the flow must be refused. The State 7 notes
      read the graph as written.
    - *Became, the flow node.* The `GUARDS` note applies the substitution:
      for a flow node the source node and the guard's producing node are
      the inner nodes at which the one edge feeding each flow output
      starts, followed through nested flow nodes, and they must be one
      function or operation node with an empty `map_over`; an output fed
      by several edges or by a flow input, and a guard output fed through
      a guarded edge, which can leave it unproduced (State 2 round 234),
      have no producing node and fail at phase 4's first condition.
      `plan_run` takes the guard source through the same wiring as the
      data source (decision 69: "the value feeding the named version's flow
      output"), which by the proof starts at the same origin. Hence the
      `derive_run_delivery` invariant holds for every guard. No rule of
      State 0, 1 or 2 changes: the refusal is A05 phase 4's under A26. A26
      required test 8 shows it, since no witness reached a guard on a flow
      node's output: two producers, or a guard output behind a guarded
      edge, refused at the edge by phase 4's first condition, one producer
      proven and branching by its guard value. `ProofFailure.reason` is
      text, so no reason code is chosen.
    - Decision 32 (the guard is read from the `guard_port` of the edge's
      own source node, M15) and A13 rule 4 are now carried out for such a
      port. Decision 84 stands: only taken outputs enter assembly, and
      since the proof gives a guard only from a node whose `map_over` is
      empty, a guard port never enters a mapped list. The `REACH` phase
      already counts a guard port output. State 4 and State 5 ("outputs
      taken by edges") read the same under this meaning and do not change.
      No model, contract, ceiling or outcome changes: the `internal_error`
      is State 5's.
    - Not chosen: a field of `NodeEvidence` for guard ports apart from
      `taken_outputs`. It would change a contract to pass a fact `plan_run`
      already holds, and `conclude_run_node` would still have to give the
      port's source.
    - Not chosen either (owner, 2026-12-15): refusing every guard from a
      flow node in A05 and K-21. That would add a product rule and an
      exception to K-21's substitution for what is a reading of the graph,
      the mechanics of State 7.

## Decision closed by the verification of 2026-12-15, evening

Route B over spec `a9d592a1` (decision 92) regenerated every module and
verify run `20261215_192459` blocked: 162 runtime witnesses ended in
`WireClosed` and 18 more in its consequence. The kernel answered every
request with `internal_error` and then failed to write that answer, since
`canonical_values._value_json_text` raised `NonCanonicalValueError` ("value
contains an unsupported item") for an answer model.

93. **A model is any model of the case, told by the JSON form it writes.**
    - *Was.* The `canonical_value_bytes` note read "a model the object of
      the model's own JSON form" and did not say which models. The
      generation of `20261215_192459` read "a model" as the models the
      module imports and told one by membership in a tuple of fifteen
      model types; an answer of `surface` (decision 78) is none of them,
      so every answer was refused. The accepted generation of `d958f654`
      had read any value with its own JSON form as a model. The note
      allowed both; the class decision 78 counts, found by verify.
    - *Became.* A model is any model of the case, whichever module hands it
      over, an answer model of `surface` as much as a model `canonical_values`
      imports; the code tells a model by the JSON form it writes itself and
      never by a list of model types. A module cannot name a type it does
      not import, so the reading by kind is the only one that reaches every
      model decisions 71 and 78 send it.
    - Decisions 71 and 78 stand: one operation writes a kernel value as
      JSON, by the model's own form, its tag included. No rule, model,
      contract, ceiling or outcome changes; the bytes of every value are
      the ones `d958f654` wrote.
    - Not chosen: importing every answer model into `canonical_values`. It
      would invert the module order (`surface` depends on it) and grow the
      list each time an answer is added.
    - *Withdrawn* the same day by decision 94, before any generation ran on it.

## Decision closed by the owner's review of decision 93 (2026-12-15)

The owner refused decision 93 before Route B ran on it: telling a model by
the JSON form it writes is again a guess at a shape, only made another way.
The accepted generation of `d958f654` did exactly that — it called
`value.model_dump` and took an `AttributeError` for "not a model" — and passed
the `reflective_attribute_access` gate only because it caught the error
instead of asking `hasattr`; decision 78 counts that class. A universal
writer need not import every model: it needs the one type every model
conforms to, named and imported.

94. **A model is an instance of `BaseModel`; decision 93 is withdrawn.**
    - *Was.* Decision 93: "the code tells a model by the JSON form it writes
      itself and never by a list of model types", on the ground that "a
      module cannot name a type it does not import". The note named no type
      for a model or an enumeration member, and `canonical_value_bytes` had
      no import from which either kind could be recognised.
    - *Became.* `canonical_values` declares `from pydantic import BaseModel`
      (`imports.third_party_by_module`), the base every model of the case is
      emitted on (decision 25), and `from enum import Enum` and
      `from collections.abc import Mapping` (`imports.stdlib_by_module`, both
      bound in `imports.stdlib`, SPEC_STANDARD §7 and §12), so every type the
      note tells a kind by reaches the module's local spec as an import and
      not as prose. The `canonical_value_bytes` note knows each kind only
      by the one imported type it is a value of: a model by `BaseModel`, read
      as the JSON object pydantic writes for it in JSON mode, its tag
      included as decisions 71 and 78 require; an enumeration member by
      `Enum`; a mapping by `Mapping`. No kind is known by a list of model
      types or by an attribute the value has or lacks. The note states the
      behaviour and names the types; the code's means of telling them is not
      prescribed (SPEC_STANDARD §2, State 7 round 274).
    - Decision 27 is widened, not reversed: its reason — a model class is
      recognised by naming `BaseModel`, never by reflection — is the reason
      here. Two generated modules now name pydantic, `surface` and
      `canonical_values`; every other module still reaches it only through
      the models it imports. Decision 25's pin is unchanged, and so is the
      module order: `BaseModel` comes from the pinned package, not from a
      module that depends on `canonical_values`.
    - Decisions 71 and 78 stand. No rule, model, contract, ceiling or outcome
      changes; the bytes of every value are the ones `d958f654` wrote.
    - Not chosen: decision 93's reading by form, for the reason above; and
      importing every answer model, for the reason decision 93 gave.

## Decision closed by the operator probes of the sandbox (2026-12-18)

95. **The environment has a session of its own, inside its PID namespace.**
    - *Was.* `SANDBOX_UNSHARE_OPTIONS` gave the environment its own user, PID,
      IPC, UTS and network namespaces and left it in the kernel's session and
      process group. A PID namespace hides the kernel process but does not
      take the runner out of its group: inside, `getppid()` and `getpgrp()`
      answer 0, and `kill(0, SIGKILL)` reaches every process of the group the
      kernel started bubblewrap in, the kernel process with them. An agent
      with `may_author` could stop the kernel by submitting a function: the
      operator probes of 2026-12-15 (Factory PR #401, defect 2), reproduced
      on 2026-12-18 on the accepted code of `be68ffd0` (exit 137 and 143).
      The store keeps its records; a run in progress is recovered as after any
      stop.
    - *Became.* The constant holds bubblewrap's `--new-session` as well, so the
      runner is the leader of a new session and group made inside the
      namespace (`getpgrp()` and `getsid(0)` answer 1). A03 rule 1 says it;
      required test 14 witnesses it. The constant keeps its name: both
      callers, `execute_function` and `probe_sandbox`, start bubblewrap with
      exactly its options, and a second constant would be a second list both
      must remember.
    - Not chosen: starting bubblewrap in a new session from the parent
      (`start_new_session`), which the probes proposed. It saves the kernel
      process, but bubblewrap's own process stays in the code's group and is
      killed with it; its exit then no longer says that the environment is
      reaped, which A03 rule 7 and the cleanup note rest on. Measured on
      2026-12-18 with code that forks three busy children and then signals
      its group: in 5 of 25 executions the namespace's init was still alive
      when bubblewrap had been reaped; with `--new-session`, in 0 of 25.
    - Not chosen: a trap on signals in the audit hook. The traps classify
      ordinary attempts; the isolation of rule 1 is the boundary (A03 rule 4).
    - No model, contract, ceiling or outcome changes. A signal to the
      environment's own group is no violation: it is delivered inside the
      environment and the execution concludes by what the code then does
      (owner, 2026-12-18; State 2 rounds 237 and 238, T1). The process that
      runs the code is the PID namespace's init, which no signal from inside
      ends: measured on 2026-12-18 with bubblewrap 0.9.0, it goes on after
      SIGKILL and SIGTERM to itself, to its group and to its parent. Not chosen: refusing the
      signals before delivery, a trap that would say nothing about isolation.
    - Required test 14 also looks from outside (owner, 2026-12-18; round 237,
      T3): a process that shares the kernel process's group is not signalled. The
      kernel process, bubblewrap and that process are the three kinds a signal
      to the kernel's group would reach (round 238, T2); `passed` needs
      bubblewrap's normal exit (rule 7).
      In the witness it is the fixture's observer of bubblewrap, which the
      kernel starts in its own group and which records each execution only if
      it lives to the execution's end.

## Decisions closed by the server request on numbers below one (2026-12-18)

The change was worked out and verified in the execution-kernel experiment
(issue #6, PR #7, its `MIGRATION.md`); it is authored here again, not copied
as code.

96. **Canonical spellings of nonzero numbers below one in magnitude parse back to the same IEEE double.**
    The `canonical_bytes` note required the ECMAScript shortest round-trip
    form. The generated writer dropped leading zeros without moving the
    decimal point to account for them. It wrote `0.98` as `9.8`, giving
    different doubles the same bytes to hash. A01 required test 9 included
    `1.5` but no fraction below one in magnitude. Even a second pass over
    `9.8` gives `9.8`, so a fixed point alone cannot catch the error.
    The behaviour note now says that the spelling must recover the same
    double at every depth and retain the leading fractional zeros in fixed
    notation. A01 required test 10 checks the copy flow against ECMAScript
    spellings and the switch of notation in RFC 8785 Appendix B.
    A01 rule 1 and decisions 1, 28, 30, 41, 42, 45, 46, 69, 71 and 86 stand.
    Admission, byte counting and the identity procedure are unchanged.
    A01 already requires the RFC 8785 bytes of the facts, and shifting a
    decimal point changes the facts before the kernel hashes them.

97. **Remove five unused model imports from `canonical_values`**.
    - *Was.* In `65_imports.json`, `canonical_values` recorded inspections of
      `ContractVersionContent`, `CorpusContent`, `ImplementationContent` and
      `StoredValueContent`. `canonical_values.content_identity` recorded
      `FlowNode` as an annotation. All five records cited the code. The Factory
      report found no direct use of any of the five. Their names appear only
      in the generated import list, which repeats the declarations.
      `content_identity` works with nodes as dictionaries from `model_dump`
      and needs no `FlowNode` annotation.
    - *Rule.* SPEC_STANDARD §7 makes `imports.module_internal` the authoritative,
      complete and minimal graph of direct consumer imports. A provider export
      or a type reached through a union or field alone creates no dependency.
    - *Became.* Drop just these five `uses` entries from their respective
      scopes. Keep the `models` exports and all other uses, including
      `ProcessVersionContent`, `IdentitySubject` and `Port`. No requirement
      calls for the missing inspections or annotation, so there is no reason
      to mark the code `code_outdated`.
    - No rule, model, contract or note changes. Refresh the projected
      `canonical_values` → `models` imports through Factory regeneration and
      rerun the gate. The generated code is never edited by hand.

98. **A request's own unrepresentable JSON text is the caller's to fix (owner, 2026-12-18).**
    - *Was.* The closed set of refusal codes answers a JSON text JCS cannot
      represent with `invalid_request` (A01 rule 1, A16 rule 1), while the
      rule between modules returned every refusal unchanged except
      `internal_error` and `stop_required`, and `canonical_bytes` documents
      `refused` for such a value. The two rules gave the caller different
      codes for the same request (State 5 question round, round-232, T2).
    - *Decided by the owner.* At request entry `module:surface` answers a
      `refused` of `canonical_values.canonical_bytes` for a JSON text the
      request carries as `invalid_request`, with the same reason: the caller
      fixes the request. The generated surface already answers so; no code
      changes. Every other caller keeps its stated failure rule.

99. **Give the bounds for canonical number notation one home.**
    - *Was.* Decision 96 required the spelling to recover the same double,
      but the notes left the generator to recall when to use fixed notation.
      In the Factory measurement with gpt-5.6-sol, five of ten generations
      wrote `0.98` as `9.8`. With the table and notes naming it, one of ten
      did so. Defining n alone gave the same score, but every generation
      given the table read the bounds from it.
    - *Rule.* A01 rule 1 and decision 1 adopt RFC 8785. Section 3.2.2.3
      uses ECMA-262 `Number::toString` for decimal numbers. SPEC_STANDARD
      §15 gives the data of the rule one home in a typed constant.
    - *Became.* `data_provider.NUMBER_NOTATION_RULES` now holds the bounds
      and digit-count condition in ordered `NumberNotationRule` rows keyed
      by `NumberNotation`. The notes of `canonical_bytes` define the digits
      and the decimal exponent and give each member its spelling. The first matching row
      selects fixed notation. Exponent notation has no row and applies
      when none matches. Admission and the required bytes are unchanged.
      The owner removed the example "so a number written 1.0 becomes 1"
      from the accepted note (2026-12-17): an input spelling and its output
      are data, and the DIGITS_THEN_ZEROS row and note now state the case.
    - *Wording.* The experiment's notes gave a recipe in k and n; State 7 round
      276 refused it as an inline expression (SPEC_STANDARD §2). The notes here
      state the result and say that leading fractional zeros count in the
      exponent, the step every wrong generation missed.

## Decision closed by the server request on activating a process (2026-12-31)

100. **Processes and their versions are listed; `get_process` answers the active one.**
    - *Was.* Decision 20 let the types `list_records` does not page be read
      through the operations State 5 names for them. State 5 closed its list
      on 2026-10-03; K-18 added Process, ProcessVersion and ProcessActivation on
      2026-12-09 and State 5 named no operation for them. A version could be
      composed and activated only by someone who already held its id, and
      `read_process_state` answers nothing before an activation
      (server requests 20261217-owner-console-activate-process and
      20261217-workplace-owner-review). No decision kept them hidden.
    - *Agreed by the owner (2026-12-31).* `list_records` pages `process` and
      `process_version`, the latter with the filter `process_id`;
      `get_process` answers one process with its active version and activation.
      A ProcessActivation is not listed, as an Activation and a FlowActivation
      are not: `get_slot`, `get_flow` and `get_process` answer the current one.
    - *Who decides what is active.* `processes.read_process`, as
      `flows.active_flow_version` does for a flow (State 3, "Reading
      records"): `surface` never derives it from listed records. It answers
      `ActiveProcess`, which `handle_get_process` returns unchanged: a process
      holds names, no value, so nothing is masked and no shown copy is needed.
    - *Generated from the one row table.* `Process` and `ProcessVersion` gain a
      page list in `experiments/cabinet-kernel/build_store_persistence.py`; the
      page and find operations, `PAGE_FILTERS` and `LISTABLE_RECORD_TYPES`
      follow (decision 56), and the tool schemas from
      `build_tool_schemas.py` (decision 58). `ShownRecords` gains `processes`
      and `process_versions`, `FilterField` gains `process_id`.
    - *Amends.* Decisions 20, 28 (store T1, T4, T9) and 56 counted fourteen
      listed types; there are sixteen. Their rules stand.
    - *Not changed.* A24 rules 1 to 8, the tables and the stored records: the
      new operations are reads over rows the store already holds, so nothing is
      migrated. Which runs count for a step is A24 rule 5's and untouched.
    - *The store reads State 5 left out (round 233, T1).* K-18 and K-19 gave
      `processes` and `catalogue` reads and changes through `store` and
      `RecordQuery` five relations, and State 5 kept its lists of 2026-10-03.
      It now names both modules as callers of `store.read_records` and
      `store.record_change`, and the four relations something asks. The fifth,
      `VersionsOfProcess`, is asked by nothing; it stays in the contracts,
      unused, and State 5 grants it to nobody. No contract changes.
    - *Imports of `canonical_values`.* The build of 2026-12-18 tells four
      variants of `IdentitySubject` apart by `isinstance`
      (`ContractVersionContent`, `CorpusContent`, `ImplementationContent`,
      `StoredValueContent`). No note asks for it, so each is rejected in
      `65_imports.json` as `FlowVersionContent` already is (decision 79);
      decision 97 stands.

## Decisions closed by running the sandbox modules (2027-01-01)

`sandbox` and `sandbox_runner` were written again by an agent that could run
them (Factory PRs #482 to #484); what it measured stands in the Factory beside
the candidates.

101. **Memory is bounded for the execution as a whole, by a watcher; a limit that was hit decides.**
    - *Was.* A03 rule 5 named `setrlimit` as the means for memory. It bounds
      the address space of one process, so several processes, or memory files,
      could together hold several times `memory_bytes`. The peak the execution
      reported was bubblewrap's `ru_maxrss`, into which Linux carries the size
      of the process that started it, the kernel. A23 rule 2 rested on the
      parent-death signal alone. The note of `runner_source` judged code that
      caught a memory or scratch error by what it returned, against the order
      of A03 rule 5.
    - *Became (owner, 2027-01-01).* `execute_function` starts one small watcher
      process, the parent of bubblewrap. It measures the memory of the whole
      environment from outside, kills the environment over the bound, and
      outlives the kernel process until the environment is gone; when the
      watcher is lost, the kernel process ends the environment itself. The
      reported peak is the execution's own. A caught limit is a hit.
    - *Soft bound, accepted by the owner.* Measured on a four-core machine, fast
      code passed 128 MiB by 8 to 121 MiB for an instant. An execution takes
      about 50 ms where it took 34 ms. A hard bound needs a control group
      delegated to the kernel's service.
    - Not chosen: a control group now. It asks a right of the host that the
      kernel's user does not have, and A20 rule 3 names Linux alone.
    - *One hit of each kind.* `read_runner_report` keeps the first trap hit and
      no later one: the outcome asks only whether there is one.
      `RunnerReport.trap_hits` keeps its type and holds at most one name.
    - *The start check.* A03 rule 8 named the presence of bubblewrap and one
      probe, while A20 rule 3 pins versions and `probe_sandbox` compared them
      (decision 25). Rule 8 now names the versions too; the code does not change.
    - *Five named values (State 7 rounds 280 and 281).* The pause between two measures,
      the measures that confirm one over the bound, the most measures taken
      before the smallest decides, and the bubblewrap options of its two
      reports are constants of `data_provider`
      (`SANDBOX_MEMORY_MEASURE_PAUSE_MS`, `SANDBOX_MEMORY_MEASURES_TO_CONFIRM`,
      `SANDBOX_MEMORY_MEASURES_MAX`, `BWRAP_INFO_OPTION`, `BWRAP_STATUS_OPTION`) with the values the
      measured candidate has: a threshold or a fixed name is not written in
      prose (SPEC_STANDARD 15.3.1).
    - *Wording.* A measure that cannot be taken is an abnormal exit and a
      channel over its bound a limit hit, each at its place in the order of
      A03 rule 5; a watcher lost without its report leaves `memory_bytes` zero
      beside the unconfirmed cleanup.
    - No model, contract, ceiling or outcome changes.

## Texts of earlier states changed by State 6

- State 2 (2027-01-01, decision 101): A03 rules 5 and 8, required tests 15 and
  16. State 4: the start's probe step. State 5: the same three operations,
  `execute_function`, `read_runner_report` and `probe_sandbox`. Reopens the
  rounds of States 2, 4 and 5.

- States 0, 2, 3, 4 and 5 (2026-12-31, decision 100): the inspect action and
  K-18 name processes, their versions and the active one (State 0); A24
  rule 9, A24-7 and required test 9 (State 2); `processes` owns which
  version is active and gains `read_process` (State 3); the process flow
  gains the step "Find" (State 4); `get_process`, the two listed types and
  `public_op:processes.read_process` (State 5). Reopens their rounds.

- State 2 (2026-12-18, decision 96): A01 required test 10, numbers below one
  in magnitude. State 3 (decision 99): `data_provider` owns
  `NUMBER_NOTATION_RULES`. State 5 (decision 98): the refusal of a request's
  own JSON text. Reopens the rounds of States 2, 3 and 5.
  State 4 (round 194, T1): the flows' general sentence on `canonical_values`
  now names writing canonical JSON, which decision 71 gave it.

- State 2 (2026-12-15, decision 92): A13 required test 17, a guard port
  that no edge leaves by, and A26 required test 8, a guard on a flow node's
  output with one producer. Reopens the rounds of State 2.

- States 1, 3, 4 and 5 (2026-12-14, decision 85): the row model
  `NodeConclusionSettlement` (State 1); `data_provider` owns
  `NODE_CONCLUSION_SETTLES`, `run_readiness` and `run_delivery` know it,
  element states are total over positions, and the facade filters nothing
  by history (State 3); the `plan_run` steps pass the receiving node's
  whole-node conclusion to delivery and every set of positions to selection
  (State 4); the descriptions of `conclude_run_node`, `derive_run_delivery`
  and `choose_run_node` (State 5). Reopens the rounds of States 1, 3, 4
  and 5.

- States 1 and 3 (2026-12-12, decision 82): the row model
  `PortClosingConclusion` (State 1); `data_provider` owns
  `PORT_CLOSING_CONCLUSIONS` (State 3). Reopens the rounds of States 1 and 3.

- State 3 (2026-12-12, decision 77): `data_provider` owns
  `SANDBOX_CODE_FILE_NAME`. Reopens the rounds of State 3.

- States 1 and 3 (2026-12-12, decision 76): the row models
  `GroupConclusionRule`, `WaitReasonRank` and `MissingOutputReason`
  (State 1); `data_provider` owns `GROUP_CONCLUSION_RULES`,
  `WAIT_REASON_RANKS` and `MISSING_OUTPUT_REASONS` (State 3). Reopens the
  rounds of States 1 and 3.

- States 3, 4 and 5 (2026-12-11, decision 71): `canonical_values` gains the
  capability `canonical_value_bytes` (State 3); the flows that run a flow,
  run an effect, repair a slot and list targets name
  `capability:canonical_values.canonical_value_bytes`, and the listing flow
  names `module:canonical_values` (State 4);
  `public_op:canonical_values.canonical_value_bytes` (State 5). Reopens the
  rounds of States 3–5.
- State 1 (2026-12-11, decision 70): the enumeration `JsonValueKind` and the
  row model `SchemaTypeKind`. Reopens the rounds of State 1.

- States 3, 4 and 5 (2026-12-11, decision 68): `canonical_values` gains the
  capability `array_schema` (State 3); the flows that author and capture a
  trial case, compose a flow and run one name
  `capability:canonical_values.array_schema` (State 4);
  `public_op:canonical_values.array_schema` (State 5). Reopens the rounds of
  States 3–5.
- State 4 (2026-10-22, decision 45 completed): the reviewed flows
  `propose_and_accept_binding`, `run_read_only_flow`,
  `run_effect_with_approval` and `start_and_recover_kernel` now name
  `capability:canonical_values.json_depth` where a manifest record, a service
  answer and the configuration file are measured, and
  `start_and_recover_kernel` names `module:canonical_values`; decision 45 had
  changed only `40_flow_plan.json`, so `design_stage4.py --lint` reported five
  plan mismatches. Reopens the rounds of State 4.
- States 3, 4 and 5 (2026-10-22, decision 45): `canonical_values` gains the
  capability `json_depth` and `installation` knows `canonical_values` (State
  3); the flows that bind, run and start name
  `capability:canonical_values.json_depth` (State 4);
  `public_op:canonical_values.json_depth` (State 5). Reopens the rounds of
  States 3–5.
- State 2 (2026-10-21, decisions 41–44): A20 — the row `json_depth_max`
  (64, owner), the depth of a JSON value defined, its formal invariant and
  required test 5; required tests A01 9, A04 8 and A14 11. State 3: the A20
  row and `30_trace.json` name `canonical_values` a consumer of A20 (it reads
  `RELEASE_CEILING_JSON_DEPTH_MAX`; it already knew `data_provider`). Reopens
  the rounds of States 2–3.
- State 1 (2026-10-19, decision 35): M02 and M12 name the source of
  `created_by`/`created_at`; M11, M24, M25 and M26 say when their decision,
  revocation and conclusion fields are present. Reopens the rounds of State 1.
- State 2 (2026-10-18, decision 34): A20 rule 3 and its formal invariants —
  the host is Linux; A17 rule 1 — an absolute configuration path, each
  component opened with `O_NOFOLLOW`, never tested for; State 5: the
  configuration path's input and checks name it absolute; State 4: in the
  start flow `serve_kernel` requires exactly one argument and
  `load_installation` first checks that it is absolute (rounds 111, 150,
  152).
  Reopens the rounds of States 2–5.
- State 1 (2026-10-18, decision 33): the enumeration `NodeConclusion` and the
  row models `StatusConclusion`, `ConclusionEffect`, `WaitReasonRestingStatus`
  and `HttpMethodBody`. Reopens the rounds of State 1.
- State 3 (2026-10-18, decision 33): `data_provider` owns the correspondences
  over enumeration members and knows `models`, so it moves to its own line of
  the dependency list, above `models` (the order `module_order` already has); `run_graph` knows
  `data_provider`; the A13 row and `30_trace.json` name `data_provider` a
  consumer of A13, and the trace no longer names `run_graph` for A19.
  Reopens the rounds of States 3–5.
- State 2 (2026-10-11, decision 30 item 2): A03 rule 5 — the process count
  and every other `setrlimit` limit are set by the runner inside the
  environment's user namespace before the code loads, the process count at
  `process_count` plus one; the parent keeps the deadline, the scratch total
  and the output count. Reopens the rounds of States 2–5.
- State 5 (2026-10-11, decision 30 item 5): "Relations of
  `store.read_records`" and the Errors of `public_op:store.read_records` — a
  read by identity answers a missing identity as its call names
  (`when_missing`); a relation's missing record is `unknown_reference`.
  Reopens the rounds of State 5.
- State 1 (2026-10-11, decision 30 items 6, 11 and 15): M15 names a flow
  endpoint by the empty node and makes a guard skip per input port (A05 rule
  2, A13 rule 4); M16's `value` is the value_id of a StoredValue.
- State 6 (2026-10-11, decision 30 items 7 and 17): decisions 1 and 2 —
  canonical bytes parse again to themselves; every schema keyword is
  optional.
- States 3, 4 and 5 (2026-10-10, decision 26): `clock`'s capabilities are
  `kernel_now` and `monotonic_ns`; the flows that bound a wait name
  `capability:clock.monotonic_ns`; `public_op:clock.monotonic_deadline` is
  replaced by `public_op:clock.monotonic_ns`.
- Semantic test documents (2026-10-10, decision 25):
  `tests/semantic/RUNTIME_SURFACE.md` corrected; no test file changed.
- State 5 (2026-10-10, decision 24): the relation "runs by status" answers
  the runs of any of the given statuses, oldest first in store order.
- State 5 (2026-10-10, Stage 9 FA018): eight names of "Named store changes"
  and their "State impact" lines name the event, not the operation —
  `contract_version_issued`, `trial_case_added`, `binding_proposed`,
  `binding_accepted`, `flow_version_composed`, `flow_version_activated`,
  `run_started`, `run_released`. Each was the discriminator value of its
  StoreChange variant and the name of an exported function, so the Factory's
  slice of `models` had to import that function (SPEC_STANDARD 6, `imports`:
  a whole word in a module's text that names another module's export is an
  import; a module that does not call the function does not name it). The
  operations keep their names; only the change values moved.
- State 3 (2026-10-10, decision 23): the companion module `store_persistence`
  on the second line of the dependency list, `store` knowing it, and the record
  port paragraph of `store`; `30_trace.json` names it a consumer of A01 and A18.
- State 5: the relation "executions of an element", asked by `effects`, which
  reads an operation element's conclusion from its NodeExecution and
  EffectAttempt together (State 5, `operation_element_conclusion`) and spools a
  `read` send's file under the element's next attempt number; and `surface` as
  a caller of `canonical_bytes`, with the convention "Values enter canonical".
- State 1: one punctuation change in ProofResult M17, so that `read`, a value of
  `highest_effect_class`, is not read as a fact of the model. The State 1
  rounds 21–25 then asked for what State 2 had already decided but State 1 did
  not say; each is now said in State 1 with its State 2 source: how an
  EffectAttempt names its authority (a flow activation by store position, M26),
  how a TrialCase names the NodeExecution it was captured from (M06), that a
  grant for a `read` or `draft-write` node is given and never used, that a
  grant moves no run (M25), and that an element has at most one `requested`
  approval (M24).
- State 5, from its rounds 36–38: `effects.operation_element_conclusion`, like
  `reach_operation_element`, trusts the run and element `runs` passes down and
  has no refusal of its own; `read_spooled_file` takes only the lookup
  identity, looked up whole.
- State 4, from its round 7: resume names the `draft-write` authority (the
  flow activation, A14 rule 2), and the unknown-reference refusal of the reads
  `surface` assembles is `surface`'s (State 3).
- State 0: K-08 says, as the action table does, that a proven read-only flow
  is activated by the kernel when the owner or an agent asks for it (State 1
  round 22 read "once proven" as activation at proof time; A06 rule 2).

## Not applicable here

- **HTTP router.** The kernel has no HTTP API of its own (K-11): every State 5
  operation is `internal-only` in `50_exposure_plan.json`, and no router
  handler is planned. The MCP entrance is `surface`'s.

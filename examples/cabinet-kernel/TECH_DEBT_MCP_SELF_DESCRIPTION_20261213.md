# Technical debt — the kernel's MCP does not describe its own tools (2026-12-13)

Recorded by the owner's decision of 2026-12-13 as technical debt, beside
`TECH_DEBT_DEPTH_20261212.md`. No design state of this case is changed by
this note; the debt enters State 0 as a question round when the owner opens
it. Code references are to `projects/cabinet_kernel` at code-factory `main`
a94d4585 (OTK `20261212_222450`, accepted spec `fbe77ed3`).

## What the kernel says about itself

- `initialize` answers `protocolVersion`, `capabilities` and `serverInfo`;
  it carries no `instructions`.
- `tools/list` answers one tool per name of `MCP_CATALOGUE_OPERATIONS` (36)
  with its `name` and `inputSchema` and nothing else, as the
  `answer_request` FIELD_PROJECTION note says; no tool has a `description`.

No note, decision or waiver of this case refuses descriptions or
instructions: they were never written.

## Where the knowledge lives instead

`platform/home_server/workspace/AGENTS.md`, the home server agent's
instruction, installed into `/srv/cabinet-agent/`. Until 2026-12-12 it named
13 of the 36 tools, all for building scenarios; code-factory#380 added runs
(`start_run`, `get_run`, `resume_run`, `release_run`) and processes
(`compose_process_version`, `read_process_state`), each statement taken from
this case's notes, and listed the owner-only tools.

## Why it is debt

- Any other client of the kernel — another agent, another session, the
  owner's tooling — sees 36 bare names with schemas: not what a tool does,
  in which order to call them, which are the owner's, or which wait reason
  a call answers.
- The description of the kernel's tools lives outside the kernel and outside
  this case's lineage. A tool added or changed by a release reaches
  `AGENTS.md` only if someone remembers it; the processes of 2026-12-09
  reached it four days late.
- `OPERATION_ACTORS` already says who may call each tool; nothing tells the
  caller before a refusal.

## To close

- The kernel describes itself: `instructions` in the `initialize` answer
  (how the tools compose: contract → implementation → trial → binding →
  flow → proof → run; who decides what) and a `description` per tool in
  `tools/list`. Both are fields of the MCP protocol.
- By SPEC_STANDARD 2 these are data, not prose in a note: a `data_provider`
  table total over `MCP_CATALOGUE_OPERATIONS` (a row model with the
  operation and its description) and a constant for the instructions; the
  `answer_request` note on `tools/list` gains one field, the note on
  `initialize` one field. Each description is checked against the notes of
  its operation and `OPERATION_ACTORS`, not written from memory; the rounds
  judge them.
- Then `AGENTS.md` keeps only the owner's rules that do not depend on the
  kernel's version — confirmations, repair requests, personal data, the
  WhatsApp link — and points to the kernel's own instructions for the tools.

Route B would regenerate `surface` (and emit `models` and `data_provider`).

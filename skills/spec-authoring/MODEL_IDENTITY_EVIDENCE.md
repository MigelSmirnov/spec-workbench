# Model identity evidence

Use this procedure for every State 1 runtime model. Identity is a product
meaning decision, not a persistence or implementation guess.

## Closure sequence

For one model, record the following in order:

```text
State 1 model
↓
Meaning
↓
Substitution test
↓
Continuity test
↓
identity = value | entity
↓
Source of truth
↓
Lifecycle candidate
↓
Persistence candidate
↓
Open question / BLOCK
```

### Meaning

State what the model represents in product language and why the runtime needs
it. Do not justify identity from a database key, DTO shape, class name, or an
existing implementation.

### Substitution test

Ask whether one equal instance can replace another everywhere without changing
product meaning, provenance, or obligations.

- If yes, `value` is a candidate.
- If no because the system must still distinguish the instances, `entity` is a
  candidate.

### Continuity test

Ask whether the same logical thing remains the same thing while its allowed
state changes over time.

- If no independent continuity matters, `value` is a candidate.
- If product behavior follows one continuing thing across change, `entity` is
  a candidate and requires stable identity.

### Identity

Record exactly one classification in the model's `Identity` section:

```text
value
```

or:

```text
entity
```

Record the product evidence from both tests in `Identity evidence`. The lint
checks only that the classification and evidence are explicit; a human decides
whether the evidence supports the choice.

If the product requirements do not determine `value` or `entity`, write
`UNRESOLVED` explicitly and add a concrete `BLOCK:` question under `Open
questions`. Do not continue to State 2 until the question is answered and the
model is classified.

### Source of truth

Name the authority for the model's meaning and identity. Distinguish an
external authority, a Backend-owned record, an immutable observation, and a
calculated projection. Mirroring data does not transfer authority.

### Lifecycle candidate

Record only lifecycle states or transitions already implied by product
requirements. A value normally has no independent lifecycle. Keep uncertain
policy for State 2 rather than inventing it here.

### Persistence candidate

Record whether the model is a candidate for durable persistence, temporary
runtime use, or calculation on demand. Persistence does not prove entity
identity, and lack of persistence does not prove value identity.

### Open question / BLOCK

Use `None.` only when identity closure has no remaining product question. Use
`BLOCK: <question>` when the answer can change `value` versus `entity`, its
identity source, or continuity. Prose containing `UNRESOLVED` is never closure.

## State 2 consequences

State 2 must preserve these consequences and verify their rules and
invariants:

```text
value
→ no independent identity, history, or mutation

entity
→ stable identity

mirrored
→ entity

issued
→ snapshot semantics
```

`mirrored` means the runtime keeps a local representative of an externally
identified thing while the external system remains authoritative. `issued`
means a fact was emitted for a particular observation or version; later source
changes produce another snapshot rather than mutating the issued fact.

## State 1 card authoring

When the project's PROJECT_INDEX entry declares `state1_format: cards`,
the authoring response carries `model_cards`. Work in the editable checkout.
For a new model use `python tools/design_model_cards.py create CASE M01 > draft.json`.
For edits use `revise CASE M01` instead. Use a fresh draft path outside CASE.
Keep its base, question list and operation intact. Fill the model name and
all 18 answers. S1-03 maps F01, F02, ... to individual facts. S1-04 uses the
same keys. Each basis is {"decision":"R0-01"} or {"inference":"reason from requirements"}.
Check that a decision still applies. Never turn observations, superseded decisions
or future policy into requirements. Leave calculation and refusal rules to State 2.
S1-09 takes value, entity or UNRESOLVED. S1-18 accepts {"status":"resolved"}
or {"status":"blocked","impact":"source","question":"Who assigns identity?"}.
Impact is classification, source or continuity. UNRESOLVED requires blocked.
Other topics do not belong here. The renderer includes the design checks
S1-05, S1-06 and S1-11 in identity evidence for the round to read.
Version 1 cards need manual re-authoring in a separate copy. Preserve the originals.

For existing 01_models.md, `migrate CASE` opens a blank batch for all current
IDs. Review the old text including its preamble, preserve the original in Git,
and transfer supported facts into answers before submission. No automatic
approval of legacy prose. Preview a migration in a disposable copy first.

Run `python tools/design_model_cards.py submit CASE draft.json`. Review the diff
and commit 01_model_cards.json with generated 01_models.md. Use `verify CASE`
to compare them. After reviewing any manual drift, `render CASE` replaces
the Markdown from cards. Run State 1 lint on the result. Unresolved identity
still blocks progression. Verification checks completeness and exact rendering,
not whether a claim follows from a requirement.

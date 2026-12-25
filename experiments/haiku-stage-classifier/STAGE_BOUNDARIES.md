# Границы ответственности State 0–7

Компактный пересказ действующей методологии. Новых правил нет: каждая строка
опирается на указанный источник. DM = `skills/spec-authoring/decision_map.json`,
AS = `skills/spec-authoring/authoring_sequence.json` (поля purpose,
question_scope, later, layer.owns), TP = `TRANSITION_PROTOCOL.md`,
MI = `MODEL_IDENTITY_EVIDENCE.md`, SS = `SPEC_STANDARD.md`.
Источники прочитаны в main на коммите d1fa2e29.

Текст между метками BRIEF получает классификатор в режимах B и C дословно.

<!-- BRIEF:START -->
STATE 0 — product frame
- Owns: the goal; human and machine actors; trust boundaries (authentication, network, files, secrets) and who crosses them; external systems; primary actions with their actor, input, observable output and observable failure; which facts are stored persistently; constraints and exclusions (what the product will not do, where it runs); numbered open questions. [DM S0-01..S0-13]
- Not here: what a model carries, its identity and statuses (1); calculation rules, limits, precedence, retries, who may do what in detail (2); modules (3); order of steps (4); operations one by one with inputs (5). [DM 0.must_not_contain]

STATE 1 — models
- Owns: what each model means and why it is needed; which product action creates, changes and reads it and by whom; the facts it carries, by name; value or entity; who mints its identity and from what; what preserves identity through change; its source of truth; its status vocabulary and transitions already implied by requirements; what is written once; relations to other models; whether it is durable, temporary or calculated on demand. [DM S1-01..S1-18; MI]
- May use: decisions of State 0.
- Not here: rules, limits and refusals (2); algorithms, orders, encodings, formats, error mappings (2 or later); which module holds a model (3); field types, defaults, optionality (6). [DM 1.must_not_contain; AS state1.later]

STATE 2 — rules and accepted decisions
- Owns: required results; refusals and their guarantees; limits and policy values; invariants; which status transitions are allowed and which refused; precedence when two rules or records conflict; enforceable permissions; calculation and rounding rules; source and meaning of time; security review. [DM S2-01..S2-18; AS state2.layer.owns]
- May use: States 0-1.
- Not here: which module enforces a rule (3); the steps by which it is enforced (4); signatures, tables, libraries, and mechanisms such as a lock, a queue or a retry (6). [DM 2.must_not_contain]

STATE 3 — module responsibilities
- Owns: which modules exist inside the product, which module owns which rule, record or knowledge, direction of dependencies between modules. [AS state3]
- Not here: steps of a flow (4); what an operation takes and answers (5); signatures and imports (6).

STATE 4 — reviewed flows
- Owns: end-to-end flows: the order of steps, who triggers and executes each step, what crosses each boundary, what happens when a step fails, cleanup. [AS state4; TP Flow execution]
- Not here: what each operation promises its callers (5); signatures and field shapes (6).

STATE 5 — public module operations
- Owns: the public operations: owner and callers, meaning of inputs, required results, refusals and effects callers may rely on. [AS state5]
- Not here: exact signatures, types, field shapes, serialization (6); how an operation does its work (7).

STATE 6 — exact contracts
- Owns: exact signatures; typed field lists, types, defaults, optionality; storage tables and formats; HTTP routes and codes; libraries; mechanisms such as transactions and locks. [AS state6; DM 2.must_not_contain; SS 6]

STATE 7 — notes
- Owns: behaviour of a function that its signature does not state: hidden procedure, forbidden shortcuts, calls it must make. [AS state7]

BOUNDARY CASES [DM boundary_cases]
- status vocabulary of a model: 1
- which event moves a record between statuses: 1 names statuses and transitions already implied by requirements; what is allowed and refused is 2
- who may perform an action: 0 names the actor of a product action; 1 records who creates, reads, modifies a model; the enforceable permission and its refusal are 2
- which of two conflicting records prevails: 2
- whether a fact may be edited after some event: 1 names what is written once; the prohibition is 2
- what happens to dependent records on deletion: 2
- initial value of a fact: a field default is 6; an initial status belongs to the lifecycle (1); a value set by policy is 2
<!-- BRIEF:END -->

## Что в источниках не определено однозначно

- Наблюдаемый отказ главного действия принадлежит State 0 (DM S0-11), а
  гарантия отказа — State 2 (DM S2-02). Одна и та же фраза «чужая правка
  отклоняется» законна в обоих этапах.
- Для State 3–7 нет перечня вопросов и пограничных случаев, какой есть у
  State 0–2 в `decision_map.json`; границы 4/5/6/7 описаны только полями
  `later` и `owns`.
- «Коды и форматы ошибок» DM относит из State 1 в State 2, а точные формы —
  к State 6. HTTP-код поэтому пограничный.

# Technical debt — two leaks of personal data to the agent (2026-12-01)

Recorded by the owner's decision of 2026-12-01 as technical debt, not as a
change: the running Cabinet must not be disturbed now. No design state of this
case is changed by this note; the debt enters State 0 as a question round when
the owner opens it.

## Why it matters now

The owner decided (Client Portal Q32, 2026-12-01) that the portal stops reading
Registry itself: the agent, through Kernel, delivers to the portal what it
needs of a project, the name and address included, because one client (an
investor) has several objects and must tell them apart. That makes Kernel a
carrier of Registry's `personal_data`, which Registry R0-74 forbids today; the
Registry change is the owner's to make when this debt is closed. Until both
leaks below are closed, personal data from Registry does not travel through
Kernel.

## What holds (code review of `projects/cabinet_kernel/build`, 2026-12-01)

- Agent code runs in bubblewrap with user, pid, ipc, uts and network
  namespaces unshared, only `/usr` read-only, resource limits and an audit hook
  refusing sockets (`sandbox.py`, `sandbox_runner.py`).
- A function's output takes the highest class of the values that reached it
  (`flows.py` `source_class`, `functions.py` `expected_class`): agent code
  cannot lower a class.
- A flow is refused when a source's class exceeds its target input's class
  (proof phase `disclosure`).
- A non-owner sees a `personal_data` value only as its digest, and a failure
  text with non-open inputs only as its length (`surface.py`).

## Leak 1 — the agent states the class of a binding's ports

`propose_binding` takes each port's `disclosure_class` from the agent; the
owner's `review` is the only check. A binding that declares a service output
`open` where the service returns personal data shows it in clear, and a value
written into one service field and read back through a binding that declares
that field lower moves it down a class.

To close: the kernel refuses a binding whose port class is lower than the
class the service's manifest record declares for that port
(`platform/manifest/<service>.json`, section `ports`, introduced 2026-12-01 for
PresuPro). This needs every service whose personal data the kernel carries to
describe its ports first (completeness of description). Portal access
secrets (`viewer.issue_credential`) count as personal data.

## Leak 2 — a digest confirms a guess

The digest shown for a `personal_data` value is an unkeyed SHA-256 of its
canonical content. A value with few possibilities (a tax id: about 10^8) is
found by hashing every candidate; any value can be confirmed by a guess.

To close: the digest shown to a non-owner is keyed with a secret of the
installation (HMAC), so equal values still compare equal and no value can be
recomputed outside the kernel.

## Until closed

The owner's `review` is the guard: every port that carries a name, an address,
a tax id or a portal access secret is accepted only as `personal_data`.

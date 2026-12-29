# Tests of A10 and A24 — a draft for the next release (2026-12-30)

Written and judged in the tests' room (`skills/spec-authoring/TESTS_ROOM.md` on `main`) on a copy of the
case, from this branch's States 2, 5 and 6. Nothing here is in force: the tests of the case, its States and the
kernel's code are as they were. Whether the next release takes them is the owner's decision.

| | before | here |
|---|---|---|
| A10: cases | 11 | 105 |
| A10: faults noticed, of 24 | 12 | 17 |
| A24: cases | 8 | 62 |
| A24: faults noticed, of 24 | 14 | 21 |

The faults were made on copies of the accepted build. On the unbroken one all of A24's cases pass and 104 of A10's.

- `test_a10_approvals.py.txt`: one case fails, `test_pre_send_failure_preserves_approved_authority[selection]`. It takes
  back the selection of a service with `select_instance(SERVICE, None)`, and the list gives no way to do that.
- `test_a24_processes.py.txt`: four of the old tests are renamed as their witnesses.
- `RUNTIME_SURFACE.md.txt`: the list both were written against. New are the column `enters`, the calls of an object
  one by one, `KernelRefusal`, the parameters of `issue_contract_version`, and two rows made clear: who turns a manifest record into the
  platform's form, and that a stub's route is matched without its query.

It needs this section in `60_contracts.md`:

```text
## Test seams

- **`clock`** The module as a whole, replaced before any other module is imported (State 5, `clock.kernel_now`).
- **`store.record_change`** Wrapped before any other module imports it; a due fault raises StoreInternalError with nothing written.
```

## Rules still without a sufficient test

- A24 rule 4: a run that rests with its carrying output already produced does not count. Found by reading the fault
  no test noticed (`read_process_state` +115).
- A24 rule 5: the value a predecessor carries on is read at that predecessor's own `carrying_port`, not at the
  first step's (`accepts` +15).
- A10: two in `effects.find_send_authority` (+29, +49) and one in `service_invoker.prepare_request` (+358).

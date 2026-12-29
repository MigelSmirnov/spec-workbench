# Cabinet Kernel — what a measure of its tests found, for the next release (2026-12-29)

A list, not a change: no State, note, test or line of code is touched by it.
Found on a copy of the accepted build. Which items the next release takes is the
owner's decision.

## How it was found

`deliberate_faults.py` of the Factory made 30 of 1627 possible small faults, one
a copy, and ran the semantic tests that reach the line. 19 were noticed, one of
them (`effects.operation_element_conclusion` +56) only because the run did not
end in time. The other 11 were read against the rules by hand: 6 break a rule no
test holds the code to, 5 change nothing. In the six places the code follows the
rule; a later mistake there would pass unseen. The six were read, not shown with
a new test. 30 of 1627 is a small sample: there are more such places.

## Rules without a sufficient test

1. **A10 rule 7, the headers the owner is shown** (`service_invoker.prepare_request`
   +358). The preview shows `content-type` as it is sent, and drops the `boundary`
   of `multipart/form-data` only. The A10 tests read a required header and the
   credential header of the preview, never its `content-type`: an effect with a
   JSON body could be shown to the owner as `multipart/form-data`.
2. **A26 rule 5, reach of a flow node** (`flows.prove_version` +694). A flow node
   whose version has no operation node needs an output that reaches a flow output
   or an operation node. No test proves a version with such a node that reaches
   nothing: it would be proven.
3. **A24 rule 4.4, a version without the carrying port** (`processes.read_process_state`
   +159). `test_executed_version_decides_not_active_one` renames the subject port.
   No version lacks `carrying_port` alone.
4. **M06, one file for a `many` port** (`canonical_values.fit_port_value` +15). Such a
   port holds a list of files. No test gives it a single one, which has to be
   refused.
5. **M21, the stored schema of a list in an authored trial case**
   (`functions.add_trial_case` +136): for a `many` port it is the array schema. No
   test compares it, or the id of the value it enters into.
6. **The same for a captured case** (`functions.add_captured_trial_case` +123).

## Faults that change nothing

- `run_delivery.derive_run_delivery` +90: its caller already gives it the constants
  of the one node.
- `store.read_records` +402: the query already selects active grants.
- `bindings.read_service_record` +21: git reads `./name` at the root as `name`.
- `run_values._array_element` +23: only a broken stored list ends there.
- `sandbox.execute_function` +278: only descriptor 0 tells the two apart.

## The bench

- `RUNTIME_SURFACE.md` has no column `enters`, so the tests room stops on 32
  capabilities; `KernelRefusal` is in no table, and `issue_contract_version` is
  called with other parameters than the list gives it.
- `test_unconfirmed_cleanup_stops_kernel` and `test_unremovable_leftover_stops_start`
  take a right away from a directory and fail when the tests run as root, as in a
  user namespace. Without one both pass.

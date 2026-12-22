# Kernel Shadow Workbench

Runs the registered assembly checks twice on one snapshot, directly and as a
graph of [Execution Kernel](https://github.com/MigelSmirnov/execution-kernel),
and compares the results. It is a diagnostic: the direct result decides, no
phase or gate reads this report, and nothing is written into the case.

```bash
python tools/design_kernel_shadow.py <project>            # the canonical ref
python tools/design_kernel_shadow.py --case examples/<case> --check identity --json
```

Exit code 0 means both sides agree, 1 that they differ, 2 that the comparison
did not run. Readiness of the case is the `ready` field, not the exit code.

## Requirements

Linux, Python 3.12, `pydantic` 2.12.5, git, loopback, and a checkout of the
private `execution-kernel` repository: `--kernel-root`,
`SPEC_WORKBENCH_KERNEL_ROOT`, or beside this repository. None of its code is
copied here. Without it the kernel tests are skipped, CI included.

## Boundaries

- `assembly_workbench` owns the checks and `CHECK_ORDER`. A check added there
  becomes a graph node with no change here.
- `kernel_workbench/worker.py` is the only place that imports `cabinet_kernel`,
  in a process of its own, on a disposable data directory, manifest and key.
- `kernel_workbench/model.py` owns the comparison. A finished run is not a
  result: it must have succeeded on the composed flow version, with every
  output produced and bound to the digests of the case and of `tools/**/*.py`.
- The graph carries the verdict, the counts and the SHA-256 of the report, not
  the findings. Read those with `design_assembly.py --check <name>`.

## Limits

The kernel bounds one service call by 60 s; a slower check fails the run and
shows as a difference. Checks run one after another inside the graph. Both
sides read one Factory checkout (`--factory-root`, `SPEC_WORKBENCH_FACTORY_ROOT`
or the sibling); its commit is reported, but it is not part of the snapshot.

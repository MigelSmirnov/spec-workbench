#!/usr/bin/env python3
"""Compare Workbench checks with the same checks run as an Execution Kernel graph.

``--graph assembly`` takes the registered assembly checks, ``--graph notes`` the
three steps before a State 7 question round and names the next action.

Exit codes: 0 both sides agree, 1 they differ, 2 the comparison did not run.
Whether the case is ready is a field of the report, never the exit code.
"""
from __future__ import annotations

import argparse
import contextlib
import json
import sys
from pathlib import Path

import authoring_pipeline
import project_navigation
from assembly_workbench.model import CHECK_ORDER
from kernel_workbench import shadow
from kernel_workbench.graphs import GRAPHS
from kernel_workbench.model import KernelWorkbenchError


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("project", nargs="?", help="indexed project, read at its canonical ref")
    parser.add_argument("--case", type=Path, help="a case directory as it is on disk, instead of a project")
    parser.add_argument("--graph", choices=sorted(GRAPHS), default="assembly")
    parser.add_argument("--check", action="append", default=[], choices=CHECK_ORDER,
                        help="only this assembly check; repeat for several")
    parser.add_argument("--kernel-root", type=Path)
    parser.add_argument("--factory-root", type=Path)
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    if bool(args.project) == bool(args.case):
        parser.error("name one project or one --case")
    try:
        with contextlib.ExitStack() as stack:
            ref, case = None, args.case
            if args.project:
                view, case = stack.enter_context(authoring_pipeline.materialized_project(
                    authoring_pipeline.find_repo_root(), args.project))
                ref = view.resolved_ref
            report = shadow(case, graph=args.graph, checks=args.check, kernel_root=args.kernel_root,
                            factory_root=args.factory_root)
        report["resolved_ref"] = ref
    except (KernelWorkbenchError, authoring_pipeline.AuthoringPipelineError, project_navigation.NavigationError,
            OSError) as error:
        print(f"design_kernel_shadow: error: {error}", file=sys.stderr)
        return 2
    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True))
    else:
        print(f"Kernel shadow: agree={str(report['agree']).lower()} ready={str(report['ready']).lower()} (direct) "
              f"checks={len(report['checks'])} complete={str(report['complete']).lower()} "
              f"scenario={','.join(report['scenarios']) or 'none'} run={report['run']['status']}")
        for item in report["checks"]:
            print(f"{item['check']}: {item['outcome']} ready={str(item['ready']).lower()} errors={item['errors']} "
                  f"{item['seconds']}s")
        if report["next"]:
            print(f"next: {report['next']['action']} {report['next']['step']} {report['next']['codes'] or ''}")
        for item in report["differences"]:
            print(f"DIFFERS {item['check'] or 'run'}: {item['code']}: {item['message']}")
    return 0 if report["agree"] else 1


if __name__ == "__main__":
    raise SystemExit(main())

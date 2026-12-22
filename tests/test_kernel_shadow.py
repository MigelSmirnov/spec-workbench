from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

import design_kernel_shadow
from assembly_workbench import inspect_check
from kernel_workbench import service, shadow
from kernel_workbench.model import KernelWorkbenchError, check_result, compare, tree_digest

ROOT = Path(__file__).resolve().parents[1]
CASE = ROOT / "examples" / "cabinet-backend"
FAST = ("language", "identity", "closure_gaps")


def _kernel() -> Path | None:
    try:
        return service.find_kernel_root()
    except KernelWorkbenchError:
        return None


needs_kernel = pytest.mark.skipif(_kernel() is None, reason="no Execution Kernel checkout (private repository)")


def _result(name: str, **changes: object) -> dict[str, object]:
    return {"check": name, "snapshot": "s", "tools": "t", "outcome": "reported", "ready": True, "errors": 0,
            "warnings": 0, "report_sha256": "a", **changes}


def _answer(**changes: object) -> dict[str, object]:
    return {"status": "succeeded", "flow_version_id": "v", "composed_version_id": "v",
            "results": {"language": _result("language"), "notes": _result("notes")}, **changes}


def _codes(answer: dict[str, object]) -> list[str]:
    direct = {"language": _result("language"), "notes": _result("notes")}
    return [item["code"] for item in compare(direct, answer, snapshot="s", tools="t")]


def test_equal_results_agree() -> None:
    assert _codes(_answer()) == []


@pytest.mark.parametrize(("answer", "code"), [
    (_answer(status="failed"), "kernel_run_not_succeeded"),
    (_answer(flow_version_id="older"), "flow_version_mismatch"),
    (_answer(flow_version_id=None, composed_version_id=None), "flow_version_mismatch"),
    (_answer(results={"language": _result("language")}), "missing_result"),
    (_answer(results={"language": _result("language"), "notes": {"ready": True}}), "malformed_result"),
    (_answer(results={"language": _result("language"), "notes": _result("notes", snapshot="old")}), "stale_result"),
    (_answer(results={"language": _result("language"), "notes": _result("notes", tools="old")}), "stale_result"),
    (_answer(results={"language": _result("language"), "notes": _result("notes", report_sha256="b")}),
     "result_differs"),
    (_answer(results={**_answer()["results"], "flows": _result("flows")}), "unexpected_result"),
])
def test_anything_short_of_the_full_bound_result_differs(answer: dict[str, object], code: str) -> None:
    assert _codes(answer) == [code]


def test_a_check_that_cannot_run_is_not_a_clean_result(tmp_path: Path) -> None:
    result = check_result(tmp_path / "absent", "language", factory_root=None, snapshot="s", tools="t")
    assert result["outcome"] == "error" and result["ready"] is False


def test_the_digest_follows_names_and_bytes(tmp_path: Path) -> None:
    (tmp_path / "a").write_text("1")
    first = tree_digest(tmp_path)
    (tmp_path / "a").write_text("2")
    second = tree_digest(tmp_path)
    (tmp_path / "a").rename(tmp_path / "b")
    assert len({first, second, tree_digest(tmp_path)}) == 3


def test_an_explicit_kernel_root_is_never_replaced_by_the_sibling(tmp_path: Path) -> None:
    with pytest.raises(KernelWorkbenchError, match="No Execution Kernel checkout"):
        shadow(CASE, checks=FAST, kernel_root=tmp_path)
    assert design_kernel_shadow.main(["--case", str(CASE), "--kernel-root", str(tmp_path)]) == 2


@needs_kernel
def test_the_graph_reproduces_ready_and_blocked_checks(tmp_path: Path) -> None:
    case = tmp_path / "cabinet-backend"
    shutil.copytree(CASE, case)
    before = tree_digest(case)
    report = shadow(case, checks=FAST)
    assert report["agree"] is True and report["differences"] == []
    assert report["authority"] == "direct" and report["complete"] is False
    ready = {item["check"]: item["ready"] for item in report["checks"]}
    assert ready == {name: inspect_check(case, name)["check"]["ready"] for name in FAST}
    assert ready["language"] is True and ready["closure_gaps"] is False and report["ready"] is False
    assert tree_digest(case) == before


@needs_kernel
def test_a_request_for_another_snapshot_yields_no_result() -> None:
    request = {"case": str(CASE), "checks": ["language"], "snapshot": "0" * 64,
               "tools": tree_digest(ROOT / "tools", "*.py"), "tools_root": str(ROOT / "tools"), "factory_root": None,
               "kernel_package": str(_kernel() / "projects/cabinet_kernel")}
    proc = subprocess.run([sys.executable, "-m", "kernel_workbench.worker"], input=json.dumps(request), text=True,
                          capture_output=True, env={**os.environ, "PYTHONPATH": str(ROOT / "tools"),
                                                    "PYTHONDONTWRITEBYTECODE": "1"})
    assert proc.returncode == 0, proc.stderr
    answer = json.loads(proc.stdout)
    assert answer["status"] == "failed" and answer["results"] == {}

"""Explicit target checkout binding for author-facing operations.

An unbound Factory is not a rejected specification. No discovery of sibling
checkouts in the local authoring UI; legacy lower-level callers retain their
own defaults until migrated.
"""
from __future__ import annotations

import contextlib
import os
import subprocess
from pathlib import Path

ENV = "SPEC_WORKBENCH_FACTORY_ROOT"


def selected(explicit=None):
    value = explicit if explicit is not None else os.environ.get(ENV)
    return Path(value).expanduser().resolve() if value else None


def describe(explicit=None):
    root = selected(explicit)
    result = {"root": str(root) if root else None,
              "source": "argument" if explicit is not None else ENV if root else None,
              "status": "unbound" if root is None else "invalid",
              "branch": None, "head": None}
    if root is None or not (root / "tools" / "validate_spec.py").is_file():
        return result
    result["status"] = "bound"
    for key, args in (("branch", ["branch", "--show-current"]), ("head", ["rev-parse", "HEAD"])):
        done = subprocess.run(["git", "-C", str(root), *args], capture_output=True, text=True)
        if done.returncode == 0:
            result[key] = done.stdout.strip() or None
    return result


def require(explicit=None):
    binding = describe(explicit)
    if binding["status"] != "bound":
        raise ValueError(f"Factory {binding['status']}: {binding['root'] or 'no checkout selected'}; "
                         f"pass --factory-root or set {ENV} to the intended checkout (tools/validate_spec.py required)")
    return Path(binding["root"])


@contextlib.contextmanager
def local_selection(binding):
    """Prevent lower-level fallback during this synchronous local CLI call."""
    previous = os.environ.get(ENV)
    # Explicit unavailable root disables fallback in the existing check APIs.
    # A non-existent child of the tool file cannot accidentally name a checkout.
    os.environ[ENV] = binding["root"] or str(Path(__file__).resolve() / "UNBOUND_FACTORY")
    try:
        yield
    finally:
        if previous is None:
            os.environ.pop(ENV, None)
        else:
            os.environ[ENV] = previous

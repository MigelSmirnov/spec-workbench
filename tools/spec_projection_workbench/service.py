from __future__ import annotations

import ast
import copy
import difflib
import json
import os
import stat
import tempfile
from pathlib import Path
from typing import Any

import design_record_construction
import design_router_ir
import design_stage6_contracts
import design_stage6_data
import model_closure_validation
from persistence_workbench import authoring as persistence_authoring
from project_extensions import declared_backends
from standard_backends import standard_backends

from spec_projection_workbench.model import (
    PLAN_SCHEMA,
    VERIFY_SCHEMA,
    SpecProjectionError,
)


# SPEC_STANDARD 15.7: the envelope of config, models and rules, never a member of them
RESERVED_SECTION_NAMES = ("role", "schema_version")


def _read_json(path: Path, label: str) -> dict[str, Any]:
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError as exc:
        raise SpecProjectionError(f"missing {label}: {path}") from exc
    except (OSError, json.JSONDecodeError) as exc:
        raise SpecProjectionError(f"invalid {label}: {exc}") from exc
    if not isinstance(payload, dict):
        raise SpecProjectionError(f"{label} must be a JSON object")
    return payload


def _repo_root(project: Path) -> Path:
    project = project.resolve()
    for candidate in (project, *project.parents):
        sequence = candidate / "skills" / "spec-authoring" / "authoring_sequence.json"
        if sequence.is_file():
            return candidate
    raise SpecProjectionError(
        "could not locate skills/spec-authoring/authoring_sequence.json above project"
    )


def _load_sequence(project: Path) -> dict[str, Any]:
    sequence = _read_json(
        _repo_root(project) / "skills" / "spec-authoring" / "authoring_sequence.json",
        "authoring sequence",
    )
    if sequence.get("schema_version") != "spec_workbench_authoring_sequence.v2":
        raise SpecProjectionError("unsupported authoring_sequence.json schema")
    invariants = sequence.get("invariants")
    if not isinstance(invariants, dict):
        raise SpecProjectionError("authoring_sequence.json lacks invariants")
    if invariants.get("persistence_final_ir_is_deterministic_projection") is not True:
        raise SpecProjectionError(
            "authoring sequence does not authorize deterministic persistence projection"
        )
    if invariants.get("router_final_ir_is_deterministic_projection") is not True:
        raise SpecProjectionError(
            "authoring sequence does not authorize deterministic router projection"
        )
    return sequence


def _phase_artifacts(sequence: dict[str, Any], phase_id: str) -> tuple[str, ...]:
    phases = sequence.get("phases")
    if not isinstance(phases, list):
        raise SpecProjectionError("authoring_sequence.json lacks phases")
    for row in phases:
        if isinstance(row, dict) and row.get("id") == phase_id:
            values = row.get("compatibility_artifacts", [])
            if not isinstance(values, list) or not all(isinstance(v, str) and v for v in values):
                raise SpecProjectionError(
                    f"authoring phase {phase_id!r} has invalid compatibility_artifacts"
                )
            return tuple(values)
    raise SpecProjectionError(f"authoring phase not declared: {phase_id}")


def _source_present(project: Path, artifacts: tuple[str, ...]) -> bool:
    return any((project / artifact).is_file() for artifact in artifacts)


def _contract_symbol(contract_name: str) -> str:
    return contract_name.split(".", 1)[0]


def _handoff_modules(handoff_contracts: dict[str, Any]) -> list[str]:
    modules: list[str] = []
    seen: set[str] = set()
    for name, entry in handoff_contracts.items():
        if not isinstance(name, str) or not name:
            raise SpecProjectionError("State 6 handoff contains an invalid contract name")
        if not isinstance(entry, dict):
            raise SpecProjectionError(f"State 6 handoff contract {name!r} is invalid")
        raw_module = entry.get("module")
        if not isinstance(raw_module, str) or not raw_module.startswith("module:"):
            raise SpecProjectionError(
                f"State 6 handoff contract {name!r} has invalid module ownership"
            )
        module = raw_module.removeprefix("module:")
        if not module:
            raise SpecProjectionError(
                f"State 6 handoff contract {name!r} has empty module ownership"
            )
        if module not in seen:
            seen.add(module)
            modules.append(module)
    return modules


def _sync_module_topology(
    current_order: Any,
    current_paths: Any,
    handoff_contracts: dict[str, Any],
    backend_placed: frozenset[str] = frozenset(),
) -> tuple[list[str] | None, dict[str, str] | None]:
    order_present = current_order is not None
    paths_present = current_paths is not None
    if not order_present and not paths_present:
        return None, None
    if order_present != paths_present:
        raise SpecProjectionError(
            "global_spec.module_order and global_spec.module_paths must either both exist or both be absent"
        )
    if not isinstance(current_order, list) or not current_order or not all(
        isinstance(module, str) and module for module in current_order
    ):
        raise SpecProjectionError(
            "global_spec.module_order must be a non-empty string list"
        )
    if len(set(current_order)) != len(current_order):
        raise SpecProjectionError("global_spec.module_order contains duplicate modules")
    if not isinstance(current_paths, dict):
        raise SpecProjectionError("global_spec.module_paths must be an object")
    if set(current_paths) != set(current_order):
        raise SpecProjectionError(
            "global_spec.module_paths keys must match global_spec.module_order exactly"
        )

    result_paths: dict[str, str] = {}
    for module in current_order:
        path = current_paths.get(module)
        if not isinstance(path, str) or not path:
            raise SpecProjectionError(
                f"global_spec.module_paths[{module!r}] must be a non-empty string"
            )
        result_paths[module] = path

    # Existing paths are taken as given (SPEC_STANDARD §10 allows several
    # roots, root-level modules and a leaf that differs from the module name).
    # A deterministic root is needed only to place a module the handoff adds.
    # A module a standard backend's wiring names (``backend_placed``) is placed
    # by that backend from its IR, after the contracts are synced.
    new_modules = [
        m for m in _handoff_modules(handoff_contracts)
        if m not in result_paths and m not in backend_placed
    ]
    result_order = list(current_order)
    if not new_modules:
        return result_order, result_paths
    parents: set[str] = set()
    for module, path in result_paths.items():
        parent, separator, leaf = path.rpartition("/")
        if not separator or not parent or leaf != module:
            raise SpecProjectionError(
                f"global_spec.module_paths[{module!r}] must end with '/{module}' "
                f"before new modules ({', '.join(new_modules)}) can be projected"
            )
        parents.add(parent)
    if len(parents) != 1:
        raise SpecProjectionError(
            "global_spec.module_paths must share one deterministic module root before new modules can be projected"
        )
    module_root = next(iter(parents))
    for module in new_modules:
        result_order.append(module)
        result_paths[module] = f"{module_root}/{module}"
    return result_order, result_paths


def _sync_module_functions(
    current: Any,
    current_contracts: dict[str, Any],
    handoff_contracts: dict[str, Any],
) -> dict[str, list[str]]:
    if not isinstance(current, dict):
        raise SpecProjectionError("global_spec.module_functions must be an object")
    result: dict[str, list[str]] = {}
    for module, symbols in current.items():
        if not isinstance(module, str) or not isinstance(symbols, list) or not all(
            isinstance(symbol, str) for symbol in symbols
        ):
            raise SpecProjectionError(
                "global_spec.module_functions must map module names to string lists"
            )
        result[module] = list(symbols)

    old_symbols = {
        _contract_symbol(name)
        for name in current_contracts
        if isinstance(name, str) and name
    }
    target_owner: dict[str, str] = {}
    target_order: list[str] = []
    for name, entry in handoff_contracts.items():
        if not isinstance(name, str) or not name:
            raise SpecProjectionError("State 6 handoff contains an invalid contract name")
        if not isinstance(entry, dict):
            raise SpecProjectionError(f"State 6 handoff contract {name!r} is invalid")
        raw_module = entry.get("module")
        if not isinstance(raw_module, str) or not raw_module.startswith("module:"):
            raise SpecProjectionError(
                f"State 6 handoff contract {name!r} has invalid module ownership"
            )
        module = raw_module.removeprefix("module:")
        symbol = _contract_symbol(name)
        previous = target_owner.get(symbol)
        if previous is not None and previous != module:
            raise SpecProjectionError(
                f"State 6 assigns symbol {symbol!r} to both {previous!r} and {module!r}"
            )
        if previous is None:
            target_owner[symbol] = module
            target_order.append(symbol)

    contract_symbols = old_symbols | set(target_owner)
    for module, symbols in result.items():
        result[module] = [
            symbol
            for symbol in symbols
            if symbol not in contract_symbols or target_owner.get(symbol) == module
        ]

    for symbol in target_order:
        module = target_owner[symbol]
        if module not in result:
            result[module] = []
        if symbol not in result[module]:
            result[module].append(symbol)
    return result


def _sync_model_ownership(
    module_functions: dict[str, list[str]], models: Any
) -> dict[str, list[str]]:
    if not isinstance(models, dict):
        raise SpecProjectionError("global_spec.models must be an object")
    result = copy.deepcopy(module_functions)
    owned = result.setdefault("models", [])
    for name in models:
        if not isinstance(name, str) or not name:
            raise SpecProjectionError("global_spec.models contains an invalid model name")
        if name in RESERVED_SECTION_NAMES:
            continue
        if name not in owned:
            owned.append(name)
    return result


def _sync_model_exports(imports: Any, models: dict[str, Any]) -> dict[str, Any]:
    if not isinstance(imports, dict):
        raise SpecProjectionError("global_spec.imports must be an object")
    result = copy.deepcopy(imports)
    internal = result.get("internal")
    if not isinstance(internal, dict):
        raise SpecProjectionError("global_spec.imports.internal must be an object")
    exports = internal.setdefault("models", [])
    if not isinstance(exports, list) or not all(
        isinstance(symbol, str) for symbol in exports
    ):
        raise SpecProjectionError(
            "global_spec.imports.internal.models must be a string list"
        )
    for name in models:
        if name in RESERVED_SECTION_NAMES:
            continue
        if name not in exports:
            exports.append(name)
    return result


def _sync_exception_ownership(
    module_functions: dict[str, list[str]], imports: Any, taxonomy: dict[str, Any]
) -> tuple[dict[str, list[str]], dict[str, Any]]:
    if not isinstance(imports, dict):
        raise SpecProjectionError("global_spec.imports must be an object")
    result_functions = copy.deepcopy(module_functions)
    result_imports = copy.deepcopy(imports)
    internal = result_imports.get("internal")
    if not isinstance(internal, dict):
        raise SpecProjectionError("global_spec.imports.internal must be an object")

    owned: list[tuple[str, str]] = []
    for index, entry in enumerate(taxonomy.get("exceptions", [])):
        if not isinstance(entry, dict):
            raise SpecProjectionError(
                f"60_exception_taxonomy.json exceptions[{index}] must be an object"
            )
        symbol = entry.get("symbol")
        raw_module = entry.get("module")
        if not isinstance(symbol, str) or not symbol:
            raise SpecProjectionError(
                f"60_exception_taxonomy.json exceptions[{index}] lacks symbol"
            )
        if not isinstance(raw_module, str) or not raw_module.startswith("module:"):
            raise SpecProjectionError(
                f"60_exception_taxonomy.json exception {symbol!r} has invalid module"
            )
        owned.append((symbol, raw_module.removeprefix("module:")))

    owners = dict(owned)
    for module, exports in result_functions.items():
        result_functions[module] = [
            symbol for symbol in exports
            if symbol not in owners or owners[symbol] == module
        ]
    for module, exports in internal.items():
        if not isinstance(exports, list) or not all(isinstance(symbol, str) for symbol in exports):
            raise SpecProjectionError(
                f"global_spec.imports.internal.{module} must be a string list"
            )
        internal[module] = [
            symbol for symbol in exports
            if symbol not in owners or owners[symbol] == module
        ]

    for symbol, module in owned:
        module_symbols = result_functions.setdefault(module, [])
        if symbol not in module_symbols:
            module_symbols.append(symbol)
        module_exports = internal.setdefault(module, [])
        if not isinstance(module_exports, list):
            raise SpecProjectionError(
                f"global_spec.imports.internal.{module} must be a string list"
            )
        if symbol not in module_exports:
            module_exports.append(symbol)
    return result_functions, result_imports


def _finding(
    severity: str,
    code: str,
    message: str,
    *,
    source: str | None = None,
) -> dict[str, Any]:
    row: dict[str, Any] = {
        "severity": severity,
        "code": code,
        "message": message,
    }
    if source is not None:
        row["source"] = source
    return row


def _change(address: str, before: Any, after: Any) -> dict[str, Any] | None:
    if before == after:
        return None
    if before is None:
        action = "add"
    elif after is None:
        action = "remove"
    else:
        action = "replace"
    return {"address": address, "action": action}


def _set(projected: dict[str, Any], address: str, value: Any) -> None:
    parts = address.split(".")
    current: dict[str, Any] = projected
    for part in parts[:-1]:
        child = current.get(part)
        if not isinstance(child, dict):
            child = {}
            current[part] = child
        current = child
    current[parts[-1]] = copy.deepcopy(value)


def _get(root: dict[str, Any], address: str) -> Any:
    current: Any = root
    for part in address.split("."):
        if not isinstance(current, dict) or part not in current:
            return None
        current = current[part]
    return current


def _source_check(
    source: str,
    *,
    enabled: bool,
    ready: bool,
    status: str | None = None,
    errors: int = 0,
) -> dict[str, Any]:
    return {
        "source": source,
        "enabled": enabled,
        "ready": ready,
        "status": status,
        "errors": errors,
    }


DATA_PROVIDER_BACKEND_ID = "data_provider"


def _insert_in_order(mapping: dict[str, Any], key: str, value: Any, order: list[str]) -> dict[str, Any]:
    """``mapping`` with ``key`` set to ``value``: in place when present, else
    right after the nearest module before ``key`` in ``order`` that the mapping
    holds (first when none does; last when ``key`` is not in the order). The
    other keys keep their order."""
    if key in mapping or key not in order:
        result = dict(mapping)
        result[key] = value
        return result
    preceding = order[: order.index(key)]
    anchor = next((module for module in reversed(preceding) if module in mapping), None)
    result: dict[str, Any] = {}
    if anchor is None:
        result[key] = value
    for existing, item in mapping.items():
        result[existing] = item
        if existing == anchor:
            result[key] = value
    return result


def _place_data_provider_module(
    projected: dict[str, Any],
    backend: dict[str, Any],
    findings: list[dict[str, Any]],
    source: str,
) -> None:
    """Place the data provider's module, which has no State 6 contracts.

    The module owns exactly the closure's constants (SPEC_STANDARD 6.10): they
    are its module_functions and its imports.internal. It imports only the row
    models and enumerations of ``wiring.models_module``, which equals the path
    of the models module (6.10, version 2), so a module new to the order is
    placed right after that module and beside it under the same root. A module
    already in the order keeps its place and path (SPEC_STANDARD §10).
    """
    wiring = backend.get("wiring")
    module = wiring.get("module") if isinstance(wiring, dict) else None
    constants = backend.get("constants")
    if not isinstance(module, str) or not module or not isinstance(constants, dict):
        findings.append(_finding(
            "block", "data_provider_module_unplaceable",
            f"{source} backend_ir names no wiring.module or carries no constants object",
            source=source,
        ))
        return
    symbols = sorted(str(name) for name in constants)

    order = projected.get("module_order")
    paths = projected.get("module_paths")
    if isinstance(order, list) and isinstance(paths, dict) and module not in order:
        models_module = wiring.get("models_module")
        anchor = next(
            (name for name in order
             if isinstance(paths.get(name), str) and paths[name].replace("/", ".") == models_module),
            None,
        )
        if anchor is None:
            findings.append(_finding(
                "block", "data_provider_module_unplaceable",
                f"{source} wiring.models_module {models_module!r} is the path of no module in "
                "global_spec.module_paths, so the data-provider module has no place in the order",
                source=source,
            ))
            return
        parent, separator, _ = paths[anchor].rpartition("/")
        order = list(order)
        order.insert(order.index(anchor) + 1, module)
        paths = {**paths, module: f"{parent}/{module}" if separator else module}
        _set(projected, "module_order", order)
        _set(projected, "module_paths", {name: paths[name] for name in order})
    order = projected.get("module_order") if isinstance(projected.get("module_order"), list) else []

    module_functions = projected.get("module_functions")
    if isinstance(module_functions, dict):
        projected["module_functions"] = _insert_in_order(module_functions, module, symbols, order)
    imports = projected.get("imports")
    internal = imports.get("internal") if isinstance(imports, dict) else None
    if isinstance(internal, dict):
        # a new export surface is appended, as every other owner's is
        internal[module] = list(symbols)


RECORD_CONSTRUCTION_BACKEND_ID = "record_construction"
# standard backends whose wiring.module the projector places from the IR
FIELD_PROJECTION_BACKEND_ID = "field_projection"
FORM_READING_BACKEND_ID = "form_reading"
HTML_PAGES_BACKEND_ID = "html_pages"
BACKEND_PLACED_MODULES = (DATA_PROVIDER_BACKEND_ID, RECORD_CONSTRUCTION_BACKEND_ID, FIELD_PROJECTION_BACKEND_ID,
                          FORM_READING_BACKEND_ID, HTML_PAGES_BACKEND_ID)


def _backend_placed_modules(project: Path, exclude_ids: set[str]) -> frozenset[str]:
    """The modules closed standard-backend closures place (their wiring.module)."""
    modules: set[str] = set()
    for standard in standard_backends(exclude_ids=exclude_ids):
        if standard.id not in BACKEND_PLACED_MODULES:
            continue
        authored = standard.authored_backend(project)
        wiring = authored.get("wiring") if isinstance(authored, dict) else None
        module = wiring.get("module") if isinstance(wiring, dict) else None
        if isinstance(module, str) and module:
            modules.add(module)
    return frozenset(modules)


def _construction_refs(row: dict[str, Any]):
    """Every ref of a construction row: over, fields, and the parts' over and fields."""
    for owner in [row, *(row.get("parts") or {}).values()]:
        if not isinstance(owner, dict):
            continue
        if isinstance(owner.get("over"), dict):
            yield owner["over"]
        fields = owner.get("fields")
        if isinstance(fields, dict):
            yield from (ref for ref in fields.values() if isinstance(ref, dict))


def _record_builder_edges(backend: dict[str, Any], projected: dict[str, Any]) -> dict[str, list[str]]:
    """imports.module_internal of the builders module, from the IR alone.

    SPEC_STANDARD 6.13 names the builders module's edges exactly: to the data
    provider with each ``constant`` symbol, and to the owner of each ``call``ed
    function that is not a builder of the same IR, with its name. Types named
    by the builders' contracts are imported structurally (§7), and the emitter
    imports models from ``wiring.models_module`` itself, so no models edge is
    derived. A call whose owner is not exactly one other module derives no edge:
    RC012/RC014 report it. Providers follow module_order, symbols are sorted.
    """
    module = backend["wiring"]["module"]
    constructions = backend.get("constructions") if isinstance(backend.get("constructions"), dict) else {}
    rules = projected.get("rules") if isinstance(projected.get("rules"), dict) else {}
    provider_backend = rules.get("data_provider_backend")
    provider_wiring = provider_backend.get("wiring") if isinstance(provider_backend, dict) else None
    provider = provider_wiring.get("module") if isinstance(provider_wiring, dict) else None
    functions = projected.get("module_functions") if isinstance(projected.get("module_functions"), dict) else {}
    owners: dict[str, list[str]] = {}
    for owner, names in functions.items():
        for name in names if isinstance(names, list) else []:
            owners.setdefault(str(name), []).append(str(owner))

    edges: dict[str, set[str]] = {}
    for row in constructions.values():
        if not isinstance(row, dict):
            continue
        for ref in _construction_refs(row):
            if ref.get("ref") == "constant" and isinstance(provider, str) and isinstance(ref.get("symbol"), str):
                edges.setdefault(provider, set()).add(ref["symbol"])
            elif ref.get("ref") == "call" and isinstance(ref.get("function"), str) \
                    and ref["function"] not in constructions:
                found = [name for name in owners.get(ref["function"], []) if name != module]
                if len(found) == 1:
                    edges.setdefault(found[0], set()).add(ref["function"])
    order = [str(name) for name in projected.get("module_order") or []]
    ranked = sorted(edges, key=lambda name: (order.index(name) if name in order else len(order), name))
    return {name: sorted(edges[name]) for name in ranked}


def _place_record_builders_module(
    projected: dict[str, Any],
    backend: dict[str, Any],
    findings: list[dict[str, Any]],
    source: str,
) -> dict[str, dict[str, list[str]]]:
    """Place the builders module and return its import edges (SPEC_STANDARD 6.13).

    The module imports only the models module (``wiring.models_module``, the
    path of ``module_paths.models``) and the providers its IR names
    (``_record_builder_edges``); every builder's consumer imports it. A module
    new to the order is therefore placed right after the last of its providers,
    beside the models module under the same root, and it is unplaceable when a
    consumer does not come after that point. A module already in the order keeps
    its place and path (SPEC_STANDARD §10).
    """
    wiring = backend.get("wiring")
    module = wiring.get("module") if isinstance(wiring, dict) else None
    constructions = backend.get("constructions")
    if not isinstance(module, str) or not module or not isinstance(constructions, dict):
        findings.append(_finding(
            "block", "record_builders_module_unplaceable",
            f"{source} backend_ir names no wiring.module or carries no constructions object",
            source=source,
        ))
        return {}
    edges = _record_builder_edges(backend, projected)

    order = projected.get("module_order")
    paths = projected.get("module_paths")
    if isinstance(order, list) and isinstance(paths, dict) and module not in order:
        models_module = wiring.get("models_module")
        models = next(
            (name for name in order
             if isinstance(paths.get(name), str) and paths[name].replace("/", ".") == models_module),
            None,
        )
        if models is None:
            findings.append(_finding(
                "block", "record_builders_module_unplaceable",
                f"{source} wiring.models_module {models_module!r} is the path of no module in "
                "global_spec.module_paths, so the builders module has no place in the order",
                source=source,
            ))
            return edges
        missing = [name for name in edges if name not in order]
        if missing:
            findings.append(_finding(
                "block", "record_builders_module_unplaceable",
                f"{source}: the builders module imports {missing}, which global_spec.module_order "
                "does not hold",
                source=source,
            ))
            return edges
        anchor = max([models, *edges], key=order.index)
        consumers = sorted({
            str(name) for row in constructions.values() if isinstance(row, dict)
            for name in row.get("consumers") or [] if name in order
        })
        early = [name for name in consumers if order.index(name) <= order.index(anchor)]
        if early:
            findings.append(_finding(
                "block", "record_builders_module_unplaceable",
                f"{source}: consumers {early} come before {anchor!r}, the builders module's last "
                "provider in global_spec.module_order",
                source=source,
            ))
            return edges
        parent, separator, _ = paths[models].rpartition("/")
        order = list(order)
        order.insert(order.index(anchor) + 1, module)
        paths = {**paths, module: f"{parent}/{module}" if separator else module}
        _set(projected, "module_order", order)
        _set(projected, "module_paths", {name: paths[name] for name in order})
    _project_builders_imports(projected, module, constructions)
    return {module: edges}


_FIELD_PROJECTION_PROVIDER_SYMBOLS = (("codecs", "constant"), ("action_fields", "constant"), ("path", "separator"),
                                     ("path", "marker"))
# the form-reading emitter (Factory tools/generate_form_reading_draft.py) reads one table
_FORM_READING_PROVIDER_SYMBOLS = (("codecs", "constant"), ("path", "separator"), ("path", "marker"))


def _field_projection_edges(backend: dict[str, Any], projected: dict[str, Any]) -> dict[str, list[str]]:
    """imports.module_internal of a field-projection module (see _wired_module_edges)."""
    return _wired_module_edges(backend, projected, _FIELD_PROJECTION_PROVIDER_SYMBOLS, "record_items")


def _form_reading_edges(backend: dict[str, Any], projected: dict[str, Any]) -> dict[str, list[str]]:
    """imports.module_internal of a form-reading module: from the data provider its
    one table and the two path constants, from the owner of
    ``wiring.integer_text.function`` that one function (see _wired_module_edges)."""
    return _wired_module_edges(backend, projected, _FORM_READING_PROVIDER_SYMBOLS, "integer_text")


def _html_pages_edges(backend: dict[str, Any], projected: dict[str, Any]) -> dict[str, list[str]]:
    """imports.module_internal of an html-pages module, from the IR alone.

    The emitter (Factory ``tools/generate_html_pages_draft.py``) imports from
    the data provider the constant of each label table its templates use and
    that table's two position constants, from the owner of
    ``wiring.record_items.function`` that one function, and from each port's
    owner the port's function. The edges are derived from every declared label
    table and port, used or not: an emitted module is not judged against its
    code (imports_workbench), and a declared table or port is a dependency the
    page may take. Models come from ``wiring.models_module`` itself, so no
    models edge is derived; a function whose owner is not exactly one other
    module derives no edge (see _wired_module_edges).
    """
    module = backend["wiring"]["module"]
    rules = projected.get("rules") if isinstance(projected.get("rules"), dict) else {}
    provider_backend = rules.get("data_provider_backend")
    provider_wiring = provider_backend.get("wiring") if isinstance(provider_backend, dict) else None
    provider = provider_wiring.get("module") if isinstance(provider_wiring, dict) else None
    edges: dict[str, set[str]] = {}
    labels = backend.get("labels") if isinstance(backend.get("labels"), dict) else {}
    symbols: set[str] = set()
    for table in labels.values():
        if not isinstance(table, dict):
            continue
        positions = table.get("positions") if isinstance(table.get("positions"), dict) else {}
        for value in (table.get("constant"), positions.get("separator"), positions.get("marker")):
            if isinstance(value, str) and value:
                symbols.add(value)
    if isinstance(provider, str) and provider and symbols:
        edges[provider] = symbols
    functions = projected.get("module_functions") if isinstance(projected.get("module_functions"), dict) else {}
    ports = backend.get("ports") if isinstance(backend.get("ports"), dict) else {}
    wired = [backend["wiring"].get("record_items"), *ports.values()]
    for port in wired:
        function = port.get("function") if isinstance(port, dict) else None
        if not isinstance(function, str) or not function:
            continue
        owners = [str(owner) for owner, names in functions.items()
                  if isinstance(names, list) and function in names and owner != module]
        if len(owners) == 1:
            edges.setdefault(owners[0], set()).add(function)
    order = [str(name) for name in projected.get("module_order") or []]
    ranked = sorted(edges, key=lambda name: (order.index(name) if name in order else len(order), name))
    return {name: sorted(edges[name]) for name in ranked}


def _wired_module_edges(
    backend: dict[str, Any],
    projected: dict[str, Any],
    provider_symbols: tuple[tuple[str, str], ...],
    port_key: str,
) -> dict[str, list[str]]:
    """imports.module_internal of a module emitted from a table-walking IR, from the IR alone.

    The emitter (Factory ``tools/generate_field_projection_draft.py``) imports
    from the data provider the two tables and the two path constants the IR
    names, and from the owner of ``wiring.record_items.function`` that one
    function. The form-reading emitter has the same shape with its own table
    set and ``wiring.integer_text`` as its port. Types its contract names are
    imported structurally (§7) and the models it reads come from
    ``wiring.models_module`` itself, so no models edge is derived. A port whose
    owner is not exactly one other module derives no edge. Providers follow
    module_order, symbols are sorted.
    """
    module = backend["wiring"]["module"]
    rules = projected.get("rules") if isinstance(projected.get("rules"), dict) else {}
    provider_backend = rules.get("data_provider_backend")
    provider_wiring = provider_backend.get("wiring") if isinstance(provider_backend, dict) else None
    provider = provider_wiring.get("module") if isinstance(provider_wiring, dict) else None
    edges: dict[str, set[str]] = {}
    if isinstance(provider, str) and provider:
        symbols = []
        for section, key in provider_symbols:
            part = backend.get(section)
            value = part.get(key) if isinstance(part, dict) else None
            if isinstance(value, str) and value:
                symbols.append(value)
        if symbols:
            edges[provider] = set(symbols)
    record = backend["wiring"].get(port_key)
    function = record.get("function") if isinstance(record, dict) else None
    functions = projected.get("module_functions") if isinstance(projected.get("module_functions"), dict) else {}
    if isinstance(function, str) and function:
        owners = [str(owner) for owner, names in functions.items()
                  if isinstance(names, list) and function in names and owner != module]
        if len(owners) == 1:
            edges.setdefault(owners[0], set()).add(function)
    order = [str(name) for name in projected.get("module_order") or []]
    ranked = sorted(edges, key=lambda name: (order.index(name) if name in order else len(order), name))
    return {name: sorted(edges[name]) for name in ranked}


def _place_field_projection_module(
    projected: dict[str, Any],
    backend: dict[str, Any],
    findings: list[dict[str, Any]],
    source: str,
    backend_id: str = FIELD_PROJECTION_BACKEND_ID,
) -> dict[str, dict[str, list[str]]]:
    """Place a field-projection, form-reading or html-pages module and return its import edges.

    The module imports only the data provider, the port's owner and the
    models module (``wiring.models_module``); a module new to the order is
    placed right after the last of these, beside the models module under the
    same root, and it is unplaceable when a module that imports it comes
    before that point. Its export surface is its one function. A module
    already in the order keeps its place and path (SPEC_STANDARD §10).
    """
    code = f"{backend_id}_module_unplaceable"
    label = backend_id.replace("_", "-") + " module"
    edges_of = {FORM_READING_BACKEND_ID: _form_reading_edges,
                HTML_PAGES_BACKEND_ID: _html_pages_edges}.get(backend_id, _field_projection_edges)
    wiring = backend.get("wiring")
    module = wiring.get("module") if isinstance(wiring, dict) else None
    function = wiring.get("function") if isinstance(wiring, dict) else None
    if not isinstance(module, str) or not module or not isinstance(function, str) or not function:
        findings.append(_finding(
            "block", code,
            f"{source} backend_ir names no wiring.module or wiring.function",
            source=source,
        ))
        return {}
    edges = edges_of(backend, projected)
    order = projected.get("module_order")
    paths = projected.get("module_paths")
    if isinstance(order, list) and isinstance(paths, dict) and module not in order:
        models_module = wiring.get("models_module")
        models = next(
            (name for name in order
             if isinstance(paths.get(name), str) and paths[name].replace("/", ".") == models_module),
            None,
        )
        if models is None:
            findings.append(_finding(
                "block", code,
                f"{source} wiring.models_module {models_module!r} is the path of no module in "
                "global_spec.module_paths, so the " + label + " has no place in the order",
                source=source,
            ))
            return {module: edges}
        missing = [name for name in edges if name not in order]
        if missing:
            findings.append(_finding(
                "block", code,
                f"{source}: the {label} imports {missing}, which global_spec.module_order "
                "does not hold",
                source=source,
            ))
            return {module: edges}
        anchor = max([models, *edges], key=order.index)
        internal = ((projected.get("imports") or {}).get("module_internal") or {})
        consumers = sorted(str(name) for name, providers in internal.items()
                           if isinstance(providers, dict) and module in providers and name in order)
        early = [name for name in consumers if order.index(name) <= order.index(anchor)]
        if early:
            findings.append(_finding(
                "block", code,
                f"{source}: modules {early} import the {label} but come before {anchor!r}, "
                "its last provider in global_spec.module_order",
                source=source,
            ))
            return {module: edges}
        parent, separator, _ = paths[models].rpartition("/")
        order = list(order)
        order.insert(order.index(anchor) + 1, module)
        paths = {**paths, module: f"{parent}/{module}" if separator else module}
        _set(projected, "module_order", order)
        _set(projected, "module_paths", {name: paths[name] for name in order})
    imports = projected.get("imports")
    if isinstance(imports, dict):
        internal_surface = imports.get("internal")
        if isinstance(internal_surface, dict):
            internal_surface[module] = [function]
    return {module: edges}


def _stdlib_bound_names(lines: Any) -> set[str]:
    """The names ``from <module> import ...`` lines bind. A bare module name or an
    ``import <module>`` line binds no type name (SPEC_STANDARD §7)."""
    bound: set[str] = set()
    for line in lines if isinstance(lines, list) else []:
        try:
            tree = ast.parse(str(line))
        except SyntaxError:
            continue
        for node in tree.body:
            if isinstance(node, ast.ImportFrom) and node.module != "__future__":
                bound.update(alias.asname or alias.name for alias in node.names)
    return bound


def _project_builders_imports(projected: dict[str, Any], module: str, constructions: dict[str, Any]) -> None:
    """The builders module's import surface for the rest of the spec (SPEC_STANDARD 6.13, §7).

    ``imports.internal[<wiring.module>]`` is the export surface its consumers
    import: every builder a module consumes, sorted. A new surface is appended,
    as every other owner's is. ``imports.stdlib`` gets a
    ``from <source> import <names>`` line for each stdlib type a builder's
    contract names that no line binds yet (a bare module name binds none, §7);
    the lines already there are the accepted spec's and stay as they are.
    """
    imports = projected.get("imports")
    if not isinstance(imports, dict):
        return
    internal = imports.get("internal")
    if isinstance(internal, dict):
        internal[module] = sorted(
            str(name) for name, row in constructions.items()
            if isinstance(row, dict) and row.get("consumers")
        )

    contracts = projected.get("contracts") if isinstance(projected.get("contracts"), dict) else {}
    needed: dict[str, set[str]] = {}
    for name in sorted(constructions):
        signature = contracts.get(name)
        if isinstance(signature, dict):
            signature = signature.get("signature")
        parsed = design_record_construction.parse_contract(signature)
        if parsed is None:
            continue
        parameters, returns = parsed
        for annotation in [*(kind for _, kind in parameters), returns]:
            for type_name in design_record_construction.type_names(annotation):
                source = design_record_construction.STDLIB_TYPE_SOURCES.get(type_name)
                if source is not None:
                    needed.setdefault(source, set()).add(type_name)
    stdlib = imports.get("stdlib")
    if not isinstance(stdlib, list):
        return
    bound = _stdlib_bound_names(stdlib) | _stdlib_bound_names(imports.get("third_party"))
    added = [
        f"from {source} import {', '.join(sorted(names - bound))}"
        for source, names in sorted(needed.items()) if names - bound
    ]
    if added:
        imports["stdlib"] = [*stdlib, *added]


IMPORTS_TABLE = "65_imports.json"


CODEC_ELEMENT_STORAGE = frozenset({"enum", "json", "json_model"})


def _persistence_codec_edges(
    projected: dict[str, Any], current: dict[str, Any]
) -> dict[str, dict[str, list[str]]]:
    """imports.module_internal of the table repositories a persistence_backend v3 emits.

    A v3 codec names the element model of every enum, json and json_model
    column of the tables its repository touches, and the Factory emitter refuses
    a module that does not import them (generate_repository_draft
    _require_codec_names_bound). Version 2 bound them itself. The edges are the
    module's current ones with those models added, in the current order and
    then sorted, so a v2 case and a v3 case without such columns project
    exactly as before.
    """
    backend = _get(projected, "rules.persistence_backend")
    if not isinstance(backend, dict) or backend.get("schema_version", 2) < 3:
        return {}
    tables = {
        table.get("table"): table for table in backend.get("tables") or [] if isinstance(table, dict)
    }
    current_edges = _get(current, "imports.module_internal")
    current_edges = current_edges if isinstance(current_edges, dict) else {}
    result: dict[str, dict[str, list[str]]] = {}
    for repository in backend.get("repositories") or []:
        if not isinstance(repository, dict) or repository.get("emission") != "table":
            continue
        module = repository.get("module")
        touched = {
            method.get("table") for method in repository.get("methods") or []
            if isinstance(method, dict) and method.get("table")
        }
        needed = sorted({
            column["element_model"]
            for name in touched if name in tables
            for column in tables[name].get("columns") or []
            if isinstance(column, dict) and column.get("storage") in CODEC_ELEMENT_STORAGE
            and column.get("element_model")
        })
        edges = copy.deepcopy(current_edges.get(module) or {})
        models = list(edges.get("models") or [])
        missing = [name for name in needed if name not in models]
        if not missing:
            continue
        edges["models"] = models + missing
        result[str(module)] = edges
    return result


def _project_module_internal(
    project: Path,
    current: dict[str, Any],
    projected: dict[str, Any],
    findings: list[dict[str, Any]],
    source_checks: list[dict[str, Any]],
    emitted_edges: dict[str, dict[str, list[str]]] | None = None,
) -> None:
    """imports.module_internal is derived from the imports closure table, never hand-edited.

    The table's scopes name the modules the closure judges; their edges are
    exactly the table's uses (IMPORTS_WORKBENCH.md §4). A module the closure does
    not judge whose edges a backend IR states (``emitted_edges``: the builders
    module, SPEC_STANDARD 6.13) gets exactly those; any other such module
    (``models``, other modules an emitter writes) keeps its edges. Whether
    every candidate is decided is the imports_closure gate's question, not the
    projector's: the gate reads the case through this projection, so asking it
    here would be circular.
    """
    from imports_workbench.service import derive

    path = project / IMPORTS_TABLE
    if not path.is_file():
        source_checks.append(_source_check(IMPORTS_TABLE, enabled=True, ready=False, status="missing", errors=1))
        findings.append(_finding(
            "block", "imports_table_missing",
            f"imports.module_internal is projected from {IMPORTS_TABLE}: run "
            "tools/design_imports.py <case> --draft and close the imports_closure phase",
            source=IMPORTS_TABLE,
        ))
        return
    table = _read_json(path, IMPORTS_TABLE)
    scopes = table.get("scopes")
    if not isinstance(scopes, dict):
        source_checks.append(_source_check(IMPORTS_TABLE, enabled=True, ready=False, status="invalid", errors=1))
        findings.append(_finding("block", "imports_table_invalid", f"{IMPORTS_TABLE} has no scopes object",
                                 source=IMPORTS_TABLE))
        return
    judged = {str(scope).split(".", 1)[0] for scope in scopes}
    derived = derive(table)
    current_edges = _get(current, "imports.module_internal")
    current_edges = current_edges if isinstance(current_edges, dict) else {}
    stated = {m: v for m, v in (emitted_edges or {}).items() if m not in judged}
    order = [str(m) for m in projected.get("module_order") or []]
    known = set(judged) | set(current_edges) | set(stated)
    modules = [m for m in order if m in known]
    modules += sorted(known - set(modules))
    edges: dict[str, Any] = {}
    for module in modules:
        if module in judged:
            value = derived.get(module)
        elif module in stated:
            value = stated[module]
        else:
            value = current_edges.get(module)
        if value:
            edges[module] = copy.deepcopy(value)
    source_checks.append(_source_check(IMPORTS_TABLE, enabled=True, ready=True, status="present"))
    _set(projected, "imports.module_internal", edges)


def _project(
    project: Path, *, imports: bool = True
) -> tuple[dict[str, Any], dict[str, Any], list[dict[str, Any]], list[dict[str, Any]]]:
    project = project.resolve()
    if not project.is_dir():
        raise SpecProjectionError(f"project directory not found: {project}")
    sequence = _load_sequence(project)
    current = _read_json(project / "global_spec.json", "global_spec.json")
    projected = copy.deepcopy(current)
    findings: list[dict[str, Any]] = []
    source_checks: list[dict[str, Any]] = []

    model_paths = sorted(project.glob("60_model_closure_*.json"))
    model_sources: dict[str, str] = {}
    if model_paths:
        model_overlay: dict[str, Any] = {}
        model_errors = 0
        for path in model_paths:
            payload = _read_json(path, path.name)
            if payload.get("schema_version") != "spec_workbench_model_closure.v1":
                model_errors += 1
                findings.append(
                    _finding(
                        "block",
                        "model_handoff_not_ready",
                        f"{path.name} has an unsupported model-closure schema",
                        source=path.name,
                    )
                )
                continue
            if payload.get("status") != "closed":
                model_errors += 1
                findings.append(
                    _finding(
                        "block",
                        "model_handoff_not_ready",
                        f"{path.name} must be closed before model projection",
                        source=path.name,
                    )
                )
                continue
            models = payload.get("models")
            if not isinstance(models, dict):
                model_errors += 1
                findings.append(
                    _finding(
                        "block",
                        "model_handoff_not_ready",
                        f"{path.name}.models must be an object",
                        source=path.name,
                    )
                )
                continue
            for name, declaration in models.items():
                if not isinstance(name, str) or not name or not isinstance(declaration, dict):
                    raise SpecProjectionError(
                        f"{path.name} contains an invalid model declaration"
                    )
                previous = model_overlay.get(name)
                if previous is not None and previous != declaration:
                    raise SpecProjectionError(
                        f"model {name!r} has conflicting closed declarations across model closures"
                    )
                model_overlay[name] = declaration
                model_sources[name] = path.name
        model_ready = model_errors == 0
        source_checks.append(
            _source_check(
                " + ".join(path.name for path in model_paths),
                enabled=True,
                ready=model_ready,
                status="closed" if model_ready else "open",
                errors=model_errors,
            )
        )
        if model_ready:
            current_models = current.get("models")
            if not isinstance(current_models, dict):
                raise SpecProjectionError("global_spec.models must be an object")
            projected_models = copy.deepcopy(current_models)
            for name, declaration in model_overlay.items():
                projected_models[name] = copy.deepcopy(declaration)
            _set(projected, "models", projected_models)

    # The Factory refuses these enum forms when the specification reaches it
    # (type_resolver.check_enum_declarations); the same rules block here, with
    # the same codes, on the models the specification would carry.
    for row in model_closure_validation.check_enum_declarations(
        _get(projected, "models"), projected.get("standard_version")
    ):
        name = row["address"].split(".", 1)[1]
        findings.append(
            _finding(
                "block",
                row["code"],
                f"{row['address']}: {row['message']}",
                source=model_sources.get(name, "global_spec.json"),
            )
        )

    data_report = design_stage6_data.lint(project)
    data_errors = int(data_report.get("summary", {}).get("errors", 0))
    data_payload = design_stage6_data.load(project)
    data_status = data_payload.get("status")
    # "closed" is the final status (design_stage6_data); "accepted" predates it
    data_ready = data_errors == 0 and data_status in {"accepted", *design_stage6_data.FINAL_DATA_CLOSURE_STATUSES}
    source_checks.append(
        _source_check(
            design_stage6_data.DEFAULT_FILE,
            enabled=True,
            ready=data_ready,
            status=data_status if isinstance(data_status, str) else None,
            errors=data_errors,
        )
    )
    if not data_ready:
        findings.append(
            _finding(
                "block",
                "structured_data_handoff_not_ready",
                "pre-contract structured data must be closed and lint-clean before projection",
                source=design_stage6_data.DEFAULT_FILE,
            )
        )
    else:
        sections = data_payload.get("sections")
        if not isinstance(sections, dict):
            raise SpecProjectionError("60_data_closure.json sections must be an object")
        for section in ("config", "persistence", "properties", "determinism"):
            value = sections.get(section)
            if not isinstance(value, dict):
                raise SpecProjectionError(
                    f"60_data_closure.json sections.{section} must be an object"
                )
            reserved = current.get(section) if section == "config" else None
            if isinstance(reserved, dict):
                # role/schema_version are the assembled section's envelope, not data of the closure
                value = {**{k: reserved[k] for k in RESERVED_SECTION_NAMES if k in reserved}, **value}
            _set(projected, section, value)
        rules = sections.get("rules")
        if not isinstance(rules, dict):
            raise SpecProjectionError("60_data_closure.json sections.rules must be an object")
        for namespace, value in rules.items():
            if not isinstance(namespace, str) or not namespace:
                raise SpecProjectionError("structured rules namespace must be a non-empty string")
            _set(projected, f"rules.{namespace}", value)
        # A namespace the closure retired (its values moved to a data-provider
        # constant or were a second home of a models enumeration) leaves the
        # assembled rules. Retirement is authored, because a namespace the
        # closure never declared (a hand-carried backend binding) looks the same
        # in the assembled spec as one it dropped; the lint holds a retired
        # namespace out of sections.rules.
        projected_rules = projected.get("rules")
        if isinstance(projected_rules, dict):
            for namespace in design_stage6_data.retired_rule_namespaces(data_payload):
                projected_rules.pop(namespace, None)

    state6 = design_stage6_contracts.handoff(project)
    state6_ready = state6.get("ready") is True
    state6_summary = state6.get("summary") if isinstance(state6.get("summary"), dict) else {}
    state6_errors = int(state6_summary.get("errors", 0))
    source_checks.append(
        _source_check(
            design_stage6_contracts.DEFAULT_CATALOG_FILE,
            enabled=True,
            ready=state6_ready,
            status="closed" if state6_summary.get("plan_closed") is True else "open",
            errors=state6_errors,
        )
    )
    if not state6_ready:
        findings.append(
            _finding(
                "block",
                "state6_handoff_not_ready",
                "exact State 6 contract handoff must be ready before projection",
                source=design_stage6_contracts.DEFAULT_CATALOG_FILE,
            )
        )
    else:
        handoff_contracts = state6.get("contracts")
        if not isinstance(handoff_contracts, dict):
            raise SpecProjectionError("State 6 handoff contracts must be an object")
        signatures: dict[str, str] = {}
        for name, entry in handoff_contracts.items():
            signature = entry.get("signature") if isinstance(entry, dict) else None
            if not isinstance(signature, str) or not signature:
                raise SpecProjectionError(f"State 6 contract {name!r} lacks exact signature")
            signatures[name] = signature
        current_contracts = current.get("contracts")
        if not isinstance(current_contracts, dict):
            raise SpecProjectionError("global_spec.contracts must be an object")
        _set(projected, "contracts", signatures)
        _set(projected, "function_order", list(handoff_contracts))
        module_order, module_paths = _sync_module_topology(
            current.get("module_order"),
            current.get("module_paths"),
            handoff_contracts,
            _backend_placed_modules(project, {entry["id"] for entry in declared_backends(project)}),
        )
        if module_order is not None and module_paths is not None:
            _set(projected, "module_order", module_order)
            _set(projected, "module_paths", module_paths)
        projected["module_functions"] = _sync_module_functions(
            current.get("module_functions"),
            current_contracts,
            handoff_contracts,
        )
        projected_models = projected.get("models")
        if projected_models is not None:
            projected["module_functions"] = _sync_model_ownership(
                projected["module_functions"], projected_models
            )
            projected["imports"] = _sync_model_exports(
                current.get("imports"), projected_models
            )

    exception_path = project / "60_exception_taxonomy.json"
    if exception_path.is_file():
        taxonomy = _read_json(exception_path, exception_path.name)
        taxonomy_ready = (
            taxonomy.get("schema_version") == "spec_workbench_state6_exception_taxonomy.v1"
            and taxonomy.get("status") == "closed"
            and isinstance(taxonomy.get("exceptions"), list)
        )
        source_checks.append(
            _source_check(
                exception_path.name,
                enabled=True,
                ready=taxonomy_ready,
                status=taxonomy.get("status") if isinstance(taxonomy.get("status"), str) else None,
                errors=0 if taxonomy_ready else 1,
            )
        )
        if not taxonomy_ready:
            findings.append(
                _finding(
                    "block",
                    "exception_taxonomy_not_ready",
                    "State 6 exception taxonomy must be closed and schema-valid before projection",
                    source=exception_path.name,
                )
            )
        elif isinstance(projected.get("module_functions"), dict):
            projected["module_functions"], projected["imports"] = _sync_exception_ownership(
                projected["module_functions"], projected.get("imports"), taxonomy
            )

    persistence_artifacts = _phase_artifacts(
        sequence, "deterministic_persistence_closure"
    )
    persistence_report = persistence_authoring.handoff(project)
    persistence_enabled = persistence_report.get("enabled") is True
    persistence_ready = persistence_report.get("ready") is True
    persistence_summary = (
        persistence_report.get("summary")
        if isinstance(persistence_report.get("summary"), dict)
        else {}
    )
    persistence_errors = int(persistence_summary.get("errors", 0))
    source_checks.append(
        _source_check(
            persistence_artifacts[0] if persistence_artifacts else "persistence closure",
            enabled=persistence_enabled,
            ready=persistence_ready,
            status=(
                "closed"
                if persistence_summary.get("closed") is True
                else "open" if persistence_enabled else None
            ),
            errors=persistence_errors,
        )
    )
    if persistence_enabled:
        if not persistence_ready:
            findings.append(
                _finding(
                    "block",
                    "persistence_handoff_not_ready",
                    "enabled persistence closure is open or invalid; "
                    "rules.persistence_backend cannot be projected",
                    source=persistence_artifacts[0] if persistence_artifacts else None,
                )
            )
        else:
            backend_ir = persistence_report.get("backend_ir")
            if not isinstance(backend_ir, dict):
                raise SpecProjectionError(
                    "ready persistence handoff did not provide backend_ir"
                )
            _set(projected, "rules.persistence_backend", backend_ir)
    elif _get(current, "rules.persistence_backend") is not None:
        findings.append(
            _finding(
                "block",
                "unowned_persistence_backend",
                "global_spec contains rules.persistence_backend but no enabled "
                "persistence authoring closure owns it",
            )
        )

    router_artifacts = (
        _phase_artifacts(sequence, "deterministic_http_router_closure")
        + _phase_artifacts(sequence, "deterministic_http_router_context_closure")
    )
    router_enabled = _source_present(project, router_artifacts)
    router_ready = not router_enabled
    router_errors = 0
    router_handoff: dict[str, Any] | None = None
    if router_enabled:
        try:
            router_handoff = design_router_ir.assemble(project)
            router_ready = router_handoff.get("ready") is True
        except (design_router_ir.RouterIRAssemblyError, ValueError) as exc:
            router_ready = False
            router_errors = 1
            findings.append(
                _finding(
                    "block",
                    "router_handoff_not_ready",
                    str(exc),
                    source=" + ".join(router_artifacts),
                )
            )
    source_checks.append(
        _source_check(
            " + ".join(router_artifacts) if router_artifacts else "router closure",
            enabled=router_enabled,
            ready=router_ready,
            status="closed" if router_ready and router_enabled else "open" if router_enabled else None,
            errors=router_errors,
        )
    )
    if router_enabled and router_ready:
        rules = router_handoff.get("rules") if isinstance(router_handoff, dict) else None
        backend = rules.get("http_router_backend") if isinstance(rules, dict) else None
        if not isinstance(backend, dict):
            raise SpecProjectionError(
                "ready Router IR handoff did not provide rules.http_router_backend"
            )
        _set(projected, "rules.http_router_backend", backend)
    elif not router_enabled and _get(current, "rules.http_router_backend") is not None:
        findings.append(
            _finding(
                "block",
                "unowned_http_router_backend",
                "global_spec contains rules.http_router_backend but no Router authoring "
                "artifacts own it",
            )
        )

    # A standard deterministic backend is authored once, in its closure file;
    # the projection carries that IR into rules verbatim so no hand edit of the
    # assembled spec is ever the way a backend arrives.
    legacy_ids = {entry["id"] for entry in declared_backends(project)}
    emitted_edges: dict[str, dict[str, list[str]]] = {}
    for standard in standard_backends(exclude_ids=legacy_ids):
        if not (project / standard.closure_file).is_file():
            continue
        authored = standard.authored_backend(project)
        source_checks.append(
            _source_check(
                standard.closure_file,
                enabled=True,
                ready=authored is not None,
                status="closed" if authored is not None else "not_closed",
                errors=0 if authored is not None else 1,
            )
        )
        if authored is None:
            findings.append(
                _finding(
                    "block",
                    "standard_backend_closure_not_closed",
                    f"{standard.closure_file} must be a closed "
                    f"{standard.closure_schema} closure carrying backend_ir "
                    "before projection",
                    source=standard.closure_file,
                )
            )
            continue
        _set(projected, f"rules.{standard.rule_key}", authored)
        if standard.id == DATA_PROVIDER_BACKEND_ID:
            _place_data_provider_module(projected, authored, findings, standard.closure_file)
        elif standard.id == RECORD_CONSTRUCTION_BACKEND_ID:
            emitted_edges.update(
                _place_record_builders_module(projected, authored, findings, standard.closure_file))
        elif standard.id == FIELD_PROJECTION_BACKEND_ID:
            emitted_edges.update(
                _place_field_projection_module(projected, authored, findings, standard.closure_file))
        elif standard.id == FORM_READING_BACKEND_ID:
            emitted_edges.update(_place_field_projection_module(
                projected, authored, findings, standard.closure_file, FORM_READING_BACKEND_ID))
        elif standard.id == HTML_PAGES_BACKEND_ID:
            emitted_edges.update(_place_field_projection_module(
                projected, authored, findings, standard.closure_file, HTML_PAGES_BACKEND_ID))

    if imports:
        for module, edges in _persistence_codec_edges(projected, current).items():
            emitted_edges.setdefault(module, edges)
        _project_module_internal(project, current, projected, findings, source_checks, emitted_edges)

    return current, projected, findings, source_checks


def build_plan(project: Path) -> dict[str, Any]:
    current, projected, findings, source_checks = _project(project)
    changes: list[dict[str, Any]] = []
    addresses = [
        "config",
        "contracts",
        "function_order",
        "imports.internal",
        "imports.module_internal",
        "imports.stdlib",
        "module_functions",
        "module_order",
        "module_paths",
        "models",
        "persistence",
        "properties",
        "determinism",
    ]
    current_rules = current.get("rules") if isinstance(current.get("rules"), dict) else {}
    projected_rules = (
        projected.get("rules") if isinstance(projected.get("rules"), dict) else {}
    )
    for namespace in sorted(set(current_rules) | set(projected_rules)):
        if current_rules.get(namespace) != projected_rules.get(namespace):
            addresses.append(f"rules.{namespace}")
    for address in addresses:
        row = _change(address, _get(current, address), _get(projected, address))
        if row is not None:
            changes.append(row)
    blocks = sum(row.get("severity") == "block" for row in findings)
    return {
        "schema_version": PLAN_SCHEMA,
        "project_root": project.resolve().name,
        "ready_to_apply": blocks == 0,
        "in_sync": blocks == 0 and not changes,
        "summary": {
            "changes": len(changes),
            "blocks": blocks,
            "sources": len(source_checks),
            "ready_sources": sum(row["ready"] for row in source_checks),
        },
        "source_checks": source_checks,
        "changes": changes,
        "findings": findings,
    }


def _canonical_text(payload: dict[str, Any]) -> str:
    return json.dumps(payload, ensure_ascii=False, indent=2) + "\n"


def projected_spec(project: Path, *, imports: bool = True) -> dict[str, Any]:
    """The specification the authored sources project to, in memory; the
    project's ``global_spec.json`` is not written.

    ``imports=False`` leaves imports.module_internal as it is: the imports
    closure reads the case through this projection to build the very table the
    field is projected from.

    A source that is not ready leaves its section as the last assembly wrote
    it, so a projection with a blocking finding does not stand for the
    authored texts: it raises SpecProjectionError naming the findings."""
    _, projected, findings, _ = _project(project.resolve(), imports=imports)
    blocks = sorted({str(row.get("code")) for row in findings if row.get("severity") == "block"})
    if blocks:
        raise SpecProjectionError(f"the authored sources do not project: {', '.join(blocks)}")
    return projected


def render_diff(project: Path) -> str:
    project = project.resolve()
    _, projected, _, _ = _project(project)
    before = (project / "global_spec.json").read_text(encoding="utf-8").splitlines(
        keepends=True
    )
    after = _canonical_text(projected).splitlines(keepends=True)
    return "".join(
        difflib.unified_diff(
            before,
            after,
            fromfile="a/global_spec.json",
            tofile="b/global_spec.json",
            lineterm="\n",
        )
    )


def _atomic_replace(path: Path, content: str, mode: int) -> None:
    descriptor, temporary_name = tempfile.mkstemp(
        prefix=f".{path.name}.", suffix=".tmp", dir=path.parent
    )
    temporary = Path(temporary_name)
    try:
        with os.fdopen(descriptor, "w", encoding="utf-8") as handle:
            os.fchmod(handle.fileno(), mode)
            handle.write(content)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temporary, path)
        try:
            directory_fd = os.open(path.parent, os.O_RDONLY)
            try:
                os.fsync(directory_fd)
            finally:
                os.close(directory_fd)
        except OSError:
            pass
    finally:
        temporary.unlink(missing_ok=True)


def apply(project: Path) -> dict[str, Any]:
    project = project.resolve()
    plan = build_plan(project)
    if not plan["ready_to_apply"]:
        codes = ", ".join(row["code"] for row in plan["findings"] if row["severity"] == "block")
        raise SpecProjectionError(f"projection is blocked: {codes}")
    _, projected, _, _ = _project(project)
    path = project / "global_spec.json"
    before = path.read_text(encoding="utf-8")
    mode = stat.S_IMODE(path.stat().st_mode)
    _atomic_replace(path, _canonical_text(projected), mode)
    try:
        verification = verify(project)
        if not verification["ready"] or not verification["in_sync"]:
            raise SpecProjectionError("post-apply projection verification failed")
    except Exception:
        _atomic_replace(path, before, mode)
        raise
    return {
        "schema_version": "spec_workbench_projection_apply.v1",
        "project_root": project.name,
        "applied_changes": plan["summary"]["changes"],
        "in_sync": True,
    }


def verify(project: Path) -> dict[str, Any]:
    plan = build_plan(project)
    return {
        "schema_version": VERIFY_SCHEMA,
        "project_root": plan["project_root"],
        "ready": plan["ready_to_apply"],
        "in_sync": plan["in_sync"],
        "summary": plan["summary"],
        "source_checks": plan["source_checks"],
        "changes": plan["changes"],
        "findings": plan["findings"],
    }

"""Local authoring room routing. No checkout switching, fetch, or remote writes.

The existing authoring pipeline owns phase selection. Rooms own their forms,
validation and writes. The local entry binds all of them to one explicit
indexed case in the author's actual working tree.
"""
from __future__ import annotations

import argparse
import contextlib
import io
import json
import shlex
import sys
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Callable

import authoring_pipeline
import design_authoring_next
import design_index
import project_navigation
import factory_binding


class LocalRoomError(ValueError):
    pass


@dataclass(frozen=True)
class Workspace:
    root: Path
    case: Path
    project: project_navigation.Project
    branch: str
    head: str
    dirty: bool

    def binding(self):
        return {"worktree": str(self.root), "working_copy": str(self.case),
                "project": self.project.id, "canonical_ref": self.project.canonical_ref,
                "branch": self.branch}

    def describe(self):
        return {**self.binding(), "head": self.head, "dirty": self.dirty,
                "source": "local_working_copy"}


def open_workspace(worktree: Path, query: str) -> Workspace:
    root = authoring_pipeline.find_repo_root(worktree)
    project = project_navigation.resolve_project(root, query)
    # Do not resolve the canonical ref through project_view: that may fetch,
    # and it describes a committed snapshot rather than the author's files.
    git = authoring_pipeline._git
    branch = git(root, "branch", "--show-current").strip()
    if branch != project.canonical_ref:
        raise LocalRoomError(
            f"{project.id} belongs to {project.canonical_ref}; this worktree is "
            f"{branch or 'detached HEAD'}. Open its canonical local worktree "
            "with --worktree. Nothing was switched or written.")
    case = root / project.path
    if (not case.resolve().is_relative_to(root) or case.resolve() != case
            or not case.is_dir()):
        raise LocalRoomError(f"indexed case is absent or symlinked: {case}")
    head = git(root, "rev-parse", "HEAD").strip()
    dirty = bool(git(root, "status", "--porcelain", "--untracked-files=all", "--", project.path).strip())
    return Workspace(root, case, project, branch, head, dirty)


def local_next(workspace: Workspace):
    return design_authoring_next.next_step(workspace.case,
        display_path=str(workspace.case), with_diagnosis=True)


def _advance(workspace: Workspace, argv, factory):
    import authoring_advance

    parser = argparse.ArgumentParser(prog="authoring.py local PROJECT advance", description=authoring_advance.__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--engine", choices=authoring_advance.ENGINES, default="kernel")
    parser.add_argument("--rounds", action="store_true", help="also do the steps a model answers")
    parser.add_argument("--provider", choices=authoring_advance.PROVIDERS, default="codex", help="with --rounds")
    args = parser.parse_args(argv)
    return authoring_advance.advance(
        workspace.case, engine=args.engine,
        provider=authoring_advance.model_provider(args.provider) if args.rounds else None,
        following=lambda: design_authoring_next.next_step(workspace.case, display_path=str(workspace.case)),
        factory_root=Path(factory["root"]) if factory["status"] == "bound" else None)


def _command(workspace, *args):
    return shlex.join([sys.executable, str(Path(__file__).with_name("authoring.py").resolve()),
                       "local", "--worktree", str(workspace.root), workspace.project.id, *args])


def source_context(workspace, address):
    if not isinstance(address, str):
        raise LocalRoomError("origin must be a case-relative Markdown PATH:LINE")
    path = address.rsplit(":", 1)[0]
    if Path(path).suffix.lower() != ".md":
        raise LocalRoomError("origin must be a Markdown PATH:LINE")
    return asdict(design_index.context_at(workspace.case, address))


@dataclass(frozen=True)
class Operation:
    handler: Callable
    description: str
    template: bool = False
    form_input: bool = False


@dataclass(frozen=True)
class Room:
    title: str
    operations: dict[str, Operation]


def _data(op):
    def call(case, args):
        import design_data_room
        return design_data_room.main([str(case), op, *args])
    return call


def _enum(op):
    def call(case, args):
        import design_enum_map
        return design_enum_map.main([op, str(case), *args])
    return call


def _state2(op):
    def call(case, args):
        import design_state2_form
        return design_state2_form.main([op, str(case), *args])
    return call


def _decisions(case, args):
    if args:
        raise LocalRoomError("state2 list takes no arguments")
    print(json.dumps(design_index.list_items(case, state=2, kind="decision"),
                     ensure_ascii=False, indent=2))
    return 0


# Adding a room is registration plus its own adapter; no other room knows it.
ROOMS = {
    "data": Room("Data tables and constants", {
        "list": Operation(_data("list"), "List declared record tables and scalar constants"),
        "open": Operation(_data("open"), "Open a table or constant card: SYMBOL"),
        "reconcile": Operation(_data("reconcile"), "Compare Field Projection table roles"),
        "create": Operation(_data("create"), "New table form: SYMBOL --row-model MODEL --key FIELD ...", template=True),
        "add_rows": Operation(_data("add_rows"), "Append form: SYMBOL", template=True),
        "add_column": Operation(_data("add_column"), "New column form: SYMBOL --column FIELD --type TYPE", template=True),
        "set_constant": Operation(_data("set_constant"), "New or changed scalar constant form: SYMBOL", template=True),
        "rename_constant": Operation(_data("rename_constant"), "Rename a scalar constant form: SYMBOL", template=True),
        "remove_constant": Operation(_data("remove_constant"), "Remove a scalar constant form: SYMBOL", template=True),
        "preview": Operation(_data("preview"), "Preview: FORM.json", form_input=True),
        "apply": Operation(_data("apply"), "Apply: FORM.json --preview-digest DIGEST", form_input=True),
        "enum-template": Operation(_enum("template"), "Enum mapping form: SYMBOL --source E.field --target E.field --row-model MODEL --total/--partial", template=True),
        "enum-preview": Operation(_enum("preview"), "Preview enum mapping: FORM.json", form_input=True),
        "enum-apply": Operation(_enum("apply"), "Apply enum mapping: FORM.json (legacy form contract)", form_input=True),
    }),
    "state2": Room("Product rules and decisions", {
        "list": Operation(_decisions, "List indexed State 2 decisions"),
        "template": Operation(_state2("template"), "Open decision form: A-ID", template=True),
        "preview": Operation(_state2("preview"), "Preview a proposal or owner question: FORM.json", form_input=True),
        "apply": Operation(_state2("apply"), "Save a proposal or owner question: FORM.json", form_input=True),
        "review": Operation(_state2("review"), "Read proposals: optional P-ID; acceptance stays in reviewer tool"),
    }),
}


def room_catalog(workspace):
    return {"schema_version": "spec_workbench_local_rooms.v1",
            "workspace": workspace.describe(),
            "rooms": [{"id": name, "title": room.title,
                       "operations": [{"id": op, "description": spec.description}
                                      for op, spec in room.operations.items()],
                       "command": _command(workspace, name)}
                      for name, room in ROOMS.items()],
            "next": _command(workspace, "next")}


def _form_context(workspace, args, origin):
    if not args or args[0].startswith("-"):
        raise LocalRoomError("supply the form filename as the first operation argument")
    form = json.loads(Path(args[0]).read_text(encoding="utf-8"))
    if not isinstance(form, dict):
        raise LocalRoomError("expected an author form object")
    # Existing forms use return_to. New local forms also carry the exact
    # project/branch/worktree binding; never use these fields as authority.
    back = form.get("return_to")
    if not isinstance(back, dict) or back.get("working_copy") != str(workspace.case):
        raise LocalRoomError("form belongs to another working copy; reopen it locally")
    context = form.get("authoring_context")
    if context is not None:
        if not isinstance(context, dict) or context.get("binding") != workspace.binding():
            raise LocalRoomError("form belongs to another local project or branch")
        previous = context.get("origin")
        if previous is not None and origin is not None and origin != previous:
            raise LocalRoomError("form has a different origin; reopen the form to change it")
        origin = previous if previous is not None else origin
    return origin


def run_room(workspace, room_name, argv, *, origin=None):
    room = ROOMS.get(room_name)
    if room is None:
        raise LocalRoomError(f"unknown room {room_name!r}; available: {', '.join(ROOMS)}")
    if not argv:
        print(json.dumps({"room": room_name, "title": room.title,
                          "operations": {k: v.description for k, v in room.operations.items()}},
                         ensure_ascii=False, indent=2))
        return 0
    operation, *args = argv
    spec = room.operations.get(operation)
    if spec is None:
        raise LocalRoomError(f"unknown {room_name} operation {operation!r}")
    if spec.form_input:
        origin = _form_context(workspace, args, origin)
    if origin is not None:
        source_context(workspace, origin)
    print(f"Local project {workspace.project.id} @ {workspace.branch} "
          f"({workspace.head[:12]}, {'dirty' if workspace.dirty else 'clean'}): {workspace.case}",
          file=sys.stderr)
    if origin:
        print("Return to task: " + _command(workspace, "context", origin), file=sys.stderr)
    if not spec.template:
        return spec.handler(workspace.case, args) or 0
    # The underlying template remains its own format. Add navigation metadata,
    # not a second form schema; stdout is still directly usable as FORM.json.
    output = io.StringIO()
    with contextlib.redirect_stdout(output):
        code = spec.handler(workspace.case, args) or 0
    if code:
        print(output.getvalue(), end="")
        return code
    form = json.loads(output.getvalue())
    if not isinstance(form, dict):
        raise LocalRoomError("room did not produce an author form")
    form["authoring_context"] = {"binding": workspace.binding(), "origin": origin,
                                 "resume": _command(workspace, "context", origin) if origin else
                                           _command(workspace, "rooms")}
    print(json.dumps(form, ensure_ascii=False, indent=2))
    return 0


def run_local(worktree, project, action, argv, origin=None, factory_root=None):
    workspace = open_workspace(worktree, project)
    factory = factory_binding.describe(factory_root)
    if action == "rooms":
        if argv:
            raise LocalRoomError("rooms takes no arguments")
        payload = room_catalog(workspace)
        payload["factory"] = factory
    elif action in ("next", "advance"):
        moved = {}
        with factory_binding.local_selection(factory):
            if action == "advance":
                moved = _advance(workspace, argv, factory)
                step = moved.pop("next")
                workspace = open_workspace(worktree, project)  # the working copy has changed
            elif argv:
                raise LocalRoomError("next takes no arguments")
            else:
                step = local_next(workspace)
        # Make the returned command reproducible outside this process, too.
        action_info = step.get("action")
        if factory["status"] == "bound" and action_info:
            action_info["command"] = shlex.join(["env", "SPEC_WORKBENCH_FACTORY_ROOT=" + factory["root"],
                                               *shlex.split(action_info["command"])])
            action_info["environment"] = {"SPEC_WORKBENCH_FACTORY_ROOT": factory["root"]}
        payload = {"workspace": workspace.describe(), "factory": factory, "authoring": step, **({"advance": moved} if moved else {}),
                   "rooms": _command(workspace, "rooms")}
        if factory["status"] != "bound":
            payload["factory_guidance"] = "Select --factory-root or SPEC_WORKBENCH_FACTORY_ROOT; no sibling checkout was used."
    elif action == "context":
        if len(argv) != 1:
            raise LocalRoomError("context requires PATH:LINE")
        payload = {"workspace": workspace.describe(), "context": source_context(workspace, argv[0])}
    else:
        with factory_binding.local_selection(factory):
            return run_room(workspace, action, argv, origin=origin)
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    return 1 if action in ("next", "advance") and payload["authoring"].get("blocked") else 0

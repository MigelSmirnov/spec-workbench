"""Emit owner_pages from the templates and load it beside the release's app, for rendering checks."""
import importlib
import json
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
FACTORY = Path("/home/smirnov/jestor_VBC/exp_vbc/demo/code_factory_worktrees/html-pages-position")
CASE = Path("/home/smirnov/jestor_VBC/exp_vbc/demo/spec-workbench-worktrees/registry/examples/registry")
RELEASE_APP = Path("/home/smirnov/jestor_VBC/exp_vbc/demo/code_factory_worktrees/registry-line/projects/registry/app")
sys.path.insert(0, str(FACTORY))
sys.path.insert(0, str(HERE))

import templates  # noqa: E402
from tools.generate_html_pages_draft import emit_module as emit_pages  # noqa: E402
from tools.generate_data_provider_draft import emit_module as emit_provider  # noqa: E402


def spec():
    s = json.loads((CASE / "global_spec.json").read_text(encoding="utf-8"))
    s["contracts"]["render_owner_page"] = "(request: OwnerRequest, answer: OperationAnswer, csrf_value: str | None) -> str"
    s["module_functions"]["owner_pages"] = ["render_owner_page"]
    s["module_paths"]["owner_pages"] = "app/owner_pages"
    s["rules"]["html_pages_backend"] = templates.BACKEND_IR
    s["models"].setdefault("PageLabel", {"identity": "value", "fields": {"key": "str", "text": "str"}})
    provider = json.loads((CASE / "70_data_provider_closure.json").read_text(encoding="utf-8"))["backend_ir"]
    s["rules"]["data_provider_backend"] = provider
    surface = s["imports"]["internal"]["data_provider"]
    for name in provider["constants"]:
        if name not in surface:
            surface.append(name)
        if name not in s["module_functions"]["data_provider"]:
            s["module_functions"]["data_provider"].append(name)
    return s


def build():
    s = spec()
    root = HERE / "stand"
    if root.exists():
        shutil.rmtree(root)
    shutil.copytree(RELEASE_APP, root / "app", ignore=shutil.ignore_patterns("__pycache__"))
    models = (root / "app" / "models.py").read_text(encoding="utf-8")
    if "class PageLabel" not in models:
        models += "\n\nclass PageLabel(BaseModel):\n    model_config = ConfigDict(frozen=True)\n    key: str\n    text: str\n"
        (root / "app" / "models.py").write_text(models, encoding="utf-8")
    (root / "app" / "data_provider.py").write_text(emit_provider(s, "data_provider"), encoding="utf-8")
    (root / "app" / "owner_pages.py").write_text(emit_pages(s, "owner_pages"), encoding="utf-8")
    return root


def load(root):
    for name in [m for m in sys.modules if m == "app" or m.startswith("app.")]:
        del sys.modules[name]
    sys.path.insert(0, str(root))
    return importlib.import_module("app.owner_pages"), importlib.import_module("app.models")


if __name__ == "__main__":
    root = build()
    pages, models = load(root)
    print("emitted", len((root / "app" / "owner_pages.py").read_text().splitlines()), "lines")

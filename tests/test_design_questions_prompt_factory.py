import subprocess

from questions_workbench import service


def _factory(tmp_path, with_project: bool):
    root = tmp_path / "factory"
    root.mkdir()
    if with_project:
        spec = root / "projects" / "demo" / "specs" / "base"
        spec.mkdir(parents=True)
        (spec / "global_spec.json").write_text("{}", encoding="utf-8")
    subprocess.run(["git", "init", "-q", str(root)], check=True)
    subprocess.run(["git", "-C", str(root), "-c", "user.email=t@t", "-c", "user.name=t",
                    "commit", "-q", "--allow-empty", "-m", "init"], check=True)
    return root


def _read(factory):
    return service.StateTexts([], {}, {}, factory)


def test_prompt_factory_names_checkout_commit_and_project(tmp_path):
    row = service.prompt_factory(_factory(tmp_path, with_project=True), "demo")
    assert row["holds_project"] is True
    assert row["project"] == "demo"
    assert len(row["commit"]) == 40


def test_a_factory_without_the_project_is_named(tmp_path):
    now = service.prompt_factory(_factory(tmp_path, with_project=False), "demo")
    note = service._prompt_factory_note(_read(now), {"prompt_factory": now}, [])
    assert "holds no project demo" in note


def test_units_changed_under_another_factory_commit_are_named(tmp_path):
    now = service.prompt_factory(_factory(tmp_path, with_project=True), "demo")
    recorded = {**now, "commit": "0" * 40, "root": "/elsewhere"}
    note = service._prompt_factory_note(_read(now), {"prompt_factory": recorded}, ["a", "b"])
    assert "2 unit(s) differ" in note and "/elsewhere" in note


def test_same_factory_and_project_say_nothing(tmp_path):
    now = service.prompt_factory(_factory(tmp_path, with_project=True), "demo")
    assert service._prompt_factory_note(_read(now), {"prompt_factory": now}, ["a"]) is None
    # a round kept before the factory was recorded: no claim either way
    assert service._prompt_factory_note(_read(now), {}, ["a"]) is None

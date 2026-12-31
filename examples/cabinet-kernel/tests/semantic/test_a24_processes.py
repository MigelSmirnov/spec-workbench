"""Witness tests for accepted decision A24 (02_rules_processes.md).

A process version names steps, each with its flows, a subject port, a carrying
port and the steps it comes after. The kernel never executes a process: a
state read answers, from the runs alone, which steps are done, waiting, ready
or not reached for one subject, named by the digest of its content; the same
records always give the same answer.

The Factory project supplies the ``semantic_runtime`` pytest fixture. It binds
these scenarios to the generated public operations of State 5 — named here by
their operation names, with arguments shaped as the State 6 models — without
changing the assertions below. Each test gets a fresh, empty kernel store.

Fixture surface used here:

- ``issue_contract_version``, ``add_trial_case``, ``submit_implementation``,
  ``compose_flow_version``, ``propose_binding``, as agent ``author``;
  ``activate_flow_version``, ``accept_binding``, ``start_run``,
  ``continue_after_approval`` and ``page_records``, as the owner;
- ``compose_process_version(process_id, purpose, steps)``,
  ``activate_process_version(process_version_id)``,
  ``read_process(process_id)``,
  ``read_process_state(process_id, subject_digest)``, with ``actor=`` where
  the actor matters;
- capabilities ``value_digest(json_text)`` (the digest the kernel gives the
  value's canonical bytes, M21), ``clock``, ``stub_service()``, ``manifest``,
  ``installation``, ``store_dump()``, ``stop()``, ``restart()`` and
  ``faults.clear_run_positions(run_id)``.

A process activation is not a listable record type (``LISTABLE_RECORD_TYPES``);
"nothing is kept" is read from the public reads and from the store's bytes.
"""

import pytest

TEXT = '{"type":"string"}'

OWNER = {"kind": "owner", "agent_name": None}
AUTHOR = {"kind": "agent", "agent_name": "author"}
HELPER = {"kind": "agent", "agent_name": "helper"}

SERVICE = "a24_drafts"
INSTANCE = "rig"
CREDENTIAL_HEADER = "X-Api-Key"
CREDENTIAL = "a24-fixture-credential"

DAY_US = 24 * 60 * 60 * 1_000_000
YESTERDAY = 1_765_000_000_000_000
TODAY = YESTERDAY + DAY_US


def _suffix(text):
    """Code that carries its input on with `text` appended."""
    return f"def run(inputs):\n    return {{'y': inputs['x'] + {text!r}}}\n"


def _port(name, direction, disclosure_class=None, cardinality="one"):
    return {
        "name": name,
        "direction": direction,
        "value_schema": TEXT,
        "carriage": "value",
        "media_type": None,
        "cardinality": cardinality,
        "disclosure_class": disclosure_class,
    }


def _value(port, text):
    return {"payload_kind": "json", "port": port, "json_text": _json(text)}


def _json(text):
    return '"' + text + '"'


def _function_node(node_id, contract_version_id):
    return {
        "node_id": node_id,
        "kind": "function",
        "contract_version_id": contract_version_id,
        "binding_id": None,
        "flow_version_id": None,
        "map_over": [],
    }


def _operation_node(node_id, binding_id):
    return {
        "node_id": node_id,
        "kind": "operation",
        "contract_version_id": None,
        "binding_id": binding_id,
        "flow_version_id": None,
        "map_over": [],
    }


def _edge(from_node, from_port, to_node, to_port):
    return {
        "from_node": from_node,
        "from_port": from_port,
        "to_node": to_node,
        "to_port": to_port,
        "guard": None,
    }


def _step(step_id, flows, after=(), subject_port="doc", carrying_port="out"):
    return {
        "step_id": step_id,
        "flows": list(flows),
        "subject_port": subject_port,
        "carrying_port": carrying_port,
        "after": list(after),
    }


def _enum(value):
    return getattr(value, "value", value)


def _function(rt, slot_id, code):
    contract_version_id = rt.issue_contract_version(
        slot_id,
        purpose=f"A24 witness: {slot_id}",
        inputs=[_port("x", "input", "open")],
        outputs=[_port("y", "output")],
    )
    rt.add_trial_case(contract_version_id, inputs=[_value("x", "sample")])
    submission = rt.submit_implementation(contract_version_id, code)
    assert _enum(submission.verdict.verdict) == "admitted"
    return contract_version_id


def _flow(rt, flow_id, contract_version_id, in_port="doc", out_port="out"):
    """An active flow taking `in_port` through one function node to `out_port`."""
    composed = rt.compose_flow_version(
        flow_id,
        purpose=f"A24 witness: {flow_id}",
        inputs=[_port(in_port, "input", "open")],
        outputs=[_port(out_port, "output")],
        nodes=[_function_node("step", contract_version_id)],
        edges=[_edge("", in_port, "step", "x"), _edge("step", "y", "", out_port)],
        constants=[],
    )
    assert composed.proof.proven is True
    rt.activate_flow_version(composed.flow_version.flow_version_id, actor=OWNER)
    return composed.flow_version.flow_version_id


def _suffix_flow(rt, flow_id, text, **ports):
    return _flow(rt, flow_id, _function(rt, flow_id + "_fn", _suffix(text)), **ports)


def _effect_flow(rt, flow_id, effect_class):
    """An active flow of `effect_class`: `doc` goes to one POST operation whose
    answer `y` is the flow output `out`. A `draft-write` node asks nothing at
    run time; an `external-effect` one stops for the owner's approval (A10
    rule 1). Returns the stub service."""
    stub = rt.stub_service()
    stub.on("POST", "/drafts", json={"y": "drafted"})
    rt.manifest.write_record(SERVICE, {
        "service": SERVICE,
        "capabilities": [{
            "name": "draft", "exposed_as": {"http_api": ["POST /drafts"]},
            "effect_class": effect_class, "idempotency_key": None,
        }],
        "instances": [{
            "instance_name": INSTANCE, "api_base_url": stub.base_url,
            "required_headers": None, "instance_class": "disposable_rig",
        }],
    })
    rt.installation.select_instance(SERVICE, INSTANCE)
    rt.installation.set_credential(SERVICE, CREDENTIAL_HEADER, CREDENTIAL)
    # The kernel reads its configuration once, at start (A10 test 7): a
    # service set up after an earlier call is seen only by a kernel started
    # after it, so stop it here; the next call starts it again.
    rt.stop()
    proposed = rt.propose_binding(
        SERVICE, "draft",
        inputs=[_port("x", "input", "open")], outputs=[_port("y", "output", "open")],
    )
    binding_id = rt.accept_binding(proposed.binding_id, actor=OWNER).binding_id
    composed = rt.compose_flow_version(
        flow_id,
        purpose=f"A24 witness: {flow_id}",
        inputs=[_port("doc", "input", "open")],
        outputs=[_port("out", "output")],
        nodes=[_operation_node("save", binding_id)],
        edges=[_edge("", "doc", "save", "x"), _edge("save", "y", "", "out")],
        constants=[],
    )
    assert composed.proof.proven is True
    assert _enum(composed.proof.highest_effect_class) == effect_class
    rt.activate_flow_version(composed.flow_version.flow_version_id, actor=OWNER)
    return stub


def _process(rt, process_id, steps):
    composed = rt.compose_process_version(
        process_id, purpose=f"A24 witness: {process_id}", steps=steps, actor=AUTHOR
    )
    version_id = composed.process_version.process_version_id
    rt.activate_process_version(version_id, actor=OWNER)
    return version_id


def _run(rt, flow_id, text):
    run = rt.start_run(flow_id, inputs=[_value("doc", text)])
    return run


def _states(rt, process_id, subject_text, actor=OWNER):
    state = rt.read_process_state(
        process_id, rt.value_digest(_json(subject_text)), actor=actor
    )
    return {step.step_id: step for step in state.steps}


def _runs_count(rt):
    return len(rt.page_records("run", page_size=200).records.runs)


def _refusal(call, *args, **kwargs):
    with pytest.raises(Exception) as exc:
        call(*args, **kwargs)
    return exc.value


def test_compose_refusals_keep_nothing(semantic_runtime):
    """[witness: verification:kernel_a24_compose_refusals_keep_nothing]

    A24 Required test 1, A24-1: a process version with a cycle over `after` is
    refused naming its smallest step on the cycle, and one naming an unknown
    flow is refused as an unknown reference; nothing is kept for either. The
    owner's and a non-authoring agent's requests to compose a valid version
    are refused as `not_permitted` and keep nothing.
    """
    rt = semantic_runtime
    _suffix_flow(rt, "a24_f", "/f")

    # `s_d` comes after nothing; `s_e` → `s_c` → `s_b` → `s_e` is a cycle
    # whose smallest step_id is `s_b` (A05 rule 2), listed last on purpose.
    cyclic = [
        _step("s_d", ["a24_f"]),
        _step("s_e", ["a24_f"], after=["s_c"]),
        _step("s_c", ["a24_f"], after=["s_b"]),
        _step("s_b", ["a24_f"], after=["s_e", "s_d"]),
    ]
    unknown = [_step("s_a", ["a24_f"]), _step("s_b", ["a24_absent"], after=["s_a"])]
    valid = [_step("s_a", ["a24_f"])]

    for steps, code, named in (
        (cyclic, "refused", "s_b"),
        (unknown, "unknown_reference", "a24_absent"),
    ):
        before = rt.store_dump()
        refusal = _refusal(rt.compose_process_version, "a24_proc", "p", steps, actor=AUTHOR)
        assert refusal.code == code
        assert named in str(refusal.reason)
        assert rt.store_dump() == before
        # Nothing kept: not even the Process its first version would create,
        # so a state read of it, with its subject held, is an unknown
        # reference rather than a process without an active version.
        rt.start_run("a24_f", inputs=[_value("doc", "subject")])
        assert _refusal(
            rt.read_process_state, "a24_proc", rt.value_digest(_json("subject"))
        ).code == "unknown_reference"

    # A16 rule 3: composing is an author's. The owner and `helper` are refused.
    for actor in (OWNER, HELPER):
        before = rt.store_dump()
        refusal = _refusal(rt.compose_process_version, "a24_proc", "p", valid, actor=actor)
        assert refusal.code == "not_permitted"
        assert rt.store_dump() == before
    assert _refusal(
        rt.read_process_state, "a24_proc", rt.value_digest(_json("subject"))
    ).code == "unknown_reference"

    # Control: the author composes the same valid version.
    composed = rt.compose_process_version("a24_proc", "p", valid, actor=AUTHOR)
    assert composed.process.process_id == "a24_proc"


def test_activation_is_owner_only_and_idempotent(semantic_runtime):
    """[witness: verification:kernel_a24_activation_owner_only_idempotent]

    A24 Required test 2, A24-2: an agent's request to activate a process
    version is refused and nothing is kept; the owner's activates it, and
    asking again records nothing.
    """
    rt = semantic_runtime
    _suffix_flow(rt, "a24_f", "/f")
    composed = rt.compose_process_version(
        "a24_proc", "p", [_step("s_a", ["a24_f"])], actor=AUTHOR
    )
    version_id = composed.process_version.process_version_id
    rt.start_run("a24_f", inputs=[_value("doc", "subject")])
    digest = rt.value_digest(_json("subject"))

    before = rt.store_dump()
    assert _refusal(rt.activate_process_version, version_id, actor=AUTHOR).code == (
        "not_permitted"
    )
    assert rt.store_dump() == before
    # Nothing kept: the process still has no active version (A24 rule 3).
    assert _refusal(rt.read_process_state, "a24_proc", digest).code == "refused"

    activation = rt.activate_process_version(version_id, actor=OWNER)
    assert activation.process_version_id == version_id
    assert _enum(activation.activated_by.kind) == "owner"

    before = rt.store_dump()
    again = rt.activate_process_version(version_id, actor=OWNER)
    assert again.store_position == activation.store_position
    assert rt.store_dump() == before
    assert rt.read_process_state("a24_proc", digest).process_version_id == version_id


def test_successor_counts_only_after_predecessor_ended(semantic_runtime):
    """[witness: verification:kernel_a24_successor_after_predecessor_ended]

    A24 Required test 3, A24-4: step B ran yesterday on `actions-42` and
    succeeded; step A, its predecessor, succeeded today carrying on
    `actions-42`. B is not `done`; a run of B started after A ended makes it
    `done`.
    """
    rt = semantic_runtime
    _suffix_flow(rt, "a24_fa", "-42")   # `actions` is carried on as `actions-42`
    _suffix_flow(rt, "a24_fb", "/b")
    _process(rt, "a24_proc", [_step("A", ["a24_fa"]), _step("B", ["a24_fb"], after=["A"])])

    rt.clock.set(YESTERDAY)
    early_b = _run(rt, "a24_fb", "actions-42")
    assert _enum(early_b.status) == "succeeded"
    rt.clock.set(TODAY)
    run_a = _run(rt, "a24_fa", "actions")
    assert _enum(run_a.status) == "succeeded"

    states = _states(rt, "a24_proc", "actions")
    assert states["A"].state == "done"
    assert tuple(states["A"].run_ids) == (run_a.run_id,)
    # T15: an equal digest is not enough; B's run started before A ended.
    assert states["B"].state == "ready"

    late_b = _run(rt, "a24_fb", "actions-42")
    states = _states(rt, "a24_proc", "actions")
    assert states["B"].state == "done"
    assert tuple(states["B"].run_ids) == (late_b.run_id,)


def test_any_predecessor_digest_counts(semantic_runtime):
    """[witness: verification:kernel_a24_any_predecessor_digest_counts]

    A24 Required test 4, A24-4: two runs of a first step's two flows succeed
    on one subject and carry on different values; a run of the next step
    taking in either one makes that step `done`.
    """
    rt = semantic_runtime
    _suffix_flow(rt, "a24_f1", "/one")
    _suffix_flow(rt, "a24_f2", "/two")
    _suffix_flow(rt, "a24_g", "/g")
    _process(rt, "a24_proc", [
        _step("first", ["a24_f1", "a24_f2"]),
        _step("next", ["a24_g"], after=["first"]),
    ])
    r1 = _run(rt, "a24_f1", "doc")
    r2 = _run(rt, "a24_f2", "doc")

    states = _states(rt, "a24_proc", "doc")
    assert states["first"].state == "done"
    assert tuple(states["first"].run_ids) == (r1.run_id, r2.run_id)

    # T12: the kernel picks no winner among `doc/one` and `doc/two`.
    g2 = _run(rt, "a24_g", "doc/two")
    states = _states(rt, "a24_proc", "doc")
    assert states["next"].state == "done"
    assert tuple(states["next"].run_ids) == (g2.run_id,)
    g1 = _run(rt, "a24_g", "doc/one")
    states = _states(rt, "a24_proc", "doc")
    assert tuple(states["next"].run_ids) == (g2.run_id, g1.run_id)


def test_executed_version_decides_not_active_one(semantic_runtime):
    """[witness: verification:kernel_a24_executed_version_decides]

    A24 Required test 5, A24-3: a step done by a run on version v1 stays
    `done` after v2 of its flow is activated. In a second history with no run
    on v1, a run on v2, whose subject port was renamed, does not count, and
    the step is `waiting` naming that run as one of an incompatible version.
    """
    rt = semantic_runtime
    contract = _function(rt, "a24_fn", _suffix("/f"))

    _flow(rt, "a24_f", contract)
    _process(rt, "a24_kept", [_step("only", ["a24_f"])])
    on_v1 = _run(rt, "a24_f", "doc")
    _flow(rt, "a24_f", contract, in_port="document")
    states = _states(rt, "a24_kept", "doc")
    assert states["only"].state == "done"
    assert tuple(states["only"].run_ids) == (on_v1.run_id,)

    # Second history: v1 active but never run, then v2 renames `doc`.
    _flow(rt, "a24_h", contract)
    _process(rt, "a24_renamed", [_step("only", ["a24_h"])])
    v2 = _flow(rt, "a24_h", contract, in_port="document")
    on_v2 = rt.start_run("a24_h", inputs=[_value("document", "other")])
    assert _enum(on_v2.status) == "succeeded"
    state = _states(rt, "a24_renamed", "other")["only"]
    assert state.state == "waiting"
    assert _enum(state.wait_kind) == "incompatible_run"
    assert [run.run_id for run in state.runs] == [on_v2.run_id]
    assert on_v2.flow_version_id == v2


def test_state_read_writes_and_starts_nothing(semantic_runtime):
    """[witness: verification:kernel_a24_state_read_writes_nothing]

    A24 Required test 6, A24-5 and A24-6: two reads of a subject with no
    change between them give equal answers; neither writes a record nor
    starts a run, and a step `ready` with a `draft-write` flow is still not
    run until a run is started.
    """
    rt = semantic_runtime
    _suffix_flow(rt, "a24_f", "/f")
    stub = _effect_flow(rt, "a24_draft", "draft-write")
    _process(rt, "a24_proc", [
        _step("prepare", ["a24_f"]),
        _step("save", ["a24_draft"], after=["prepare"]),
    ])
    _run(rt, "a24_f", "doc")

    runs = _runs_count(rt)
    before = rt.store_dump()
    first = rt.read_process_state("a24_proc", rt.value_digest(_json("doc")))
    second = rt.read_process_state("a24_proc", rt.value_digest(_json("doc")))
    assert first == second
    assert rt.store_dump() == before
    assert _runs_count(rt) == runs
    assert stub.requests == []

    (save,) = [step for step in first.steps if step.step_id == "save"]
    assert save.state == "ready"
    (ready,) = save.flows
    assert ready.flow_id == "a24_draft"
    assert _enum(ready.highest_effect_class) == "draft-write"
    # An agent gets the same answer (A24 rule 7).
    assert rt.read_process_state(
        "a24_proc", rt.value_digest(_json("doc")), actor=AUTHOR
    ) == first


def test_waiting_run_then_refused_effect(semantic_runtime):
    """[witness: verification:kernel_a24_waiting_run_then_refused_effect]

    A24 Required test 7: a step whose only matching run rests
    `awaiting_approval` is `waiting` with that run and its WaitingPoint; after
    the owner refuses the effect, the step is `ready`.
    """
    rt = semantic_runtime
    _suffix_flow(rt, "a24_f", "/f")
    stub = _effect_flow(rt, "a24_send", "external-effect")
    _process(rt, "a24_proc", [
        _step("prepare", ["a24_f"]),
        _step("save", ["a24_send"], after=["prepare"]),
    ])
    _run(rt, "a24_f", "doc")
    waiting = _run(rt, "a24_send", "doc/f")
    assert _enum(waiting.status) == "awaiting_approval"
    (wait,) = waiting.waiting

    save = _states(rt, "a24_proc", "doc")["save"]
    assert save.state == "waiting"
    assert _enum(save.wait_kind) == "run_waits"
    (waiting_run,) = save.runs
    assert waiting_run.run_id == waiting.run_id
    assert [(p.node_id, p.map_index, _enum(p.reason)) for p in waiting_run.waiting] == [
        ("save", None, "owner_approval"),
    ]

    # A refused effect ends the run unsucceeded; it changes no step's state.
    rt.continue_after_approval(wait.approval_id, "refuse", actor=OWNER)
    assert stub.requests == []
    save = _states(rt, "a24_proc", "doc")["save"]
    assert save.state == "ready"


def test_runs_before_store_positions(semantic_runtime):
    """[witness: verification:kernel_a24_runs_before_store_positions]

    A24 Required test 8, A24-4, M19: a predecessor's run that ended before the
    kernel kept store positions, carrying on `actions-42`, makes a run of the
    next step started after the update count; a run of the next step that
    started before the update, with no `started_position`, does not count,
    whatever it took in.
    """
    rt = semantic_runtime
    _suffix_flow(rt, "a24_fa", "-42")
    _suffix_flow(rt, "a24_fb", "/b")
    _process(rt, "a24_proc", [_step("A", ["a24_fa"]), _step("B", ["a24_fb"], after=["A"])])

    old_a = _run(rt, "a24_fa", "actions")
    old_b = _run(rt, "a24_fb", "actions-42")
    # The store as a kernel before M19 left it (decision 67): neither run has
    # a store position; it is read as it is, not migrated.
    rt.stop()
    rt.faults.clear_run_positions(old_a.run_id)
    rt.faults.clear_run_positions(old_b.run_id)
    assert rt.restart().started is True

    states = _states(rt, "a24_proc", "actions")
    assert tuple(states["A"].run_ids) == (old_a.run_id,)
    assert states["B"].state == "ready"

    new_b = _run(rt, "a24_fb", "actions-42")
    states = _states(rt, "a24_proc", "actions")
    assert states["B"].state == "done"
    assert tuple(states["B"].run_ids) == (new_b.run_id,)


def test_processes_are_found_and_read(semantic_runtime):
    """[witness: verification:kernel_a24_processes_found_and_read]

    A24 Required test 9, A24-7: processes and their versions, never activated
    ones included, are listed to the owner and to an agent; reading a process
    answers the version activated last, or that none is; nothing is written.
    """
    rt = semantic_runtime
    _suffix_flow(rt, "a24_f", "/f")
    steps = {
        "first": [_step("s_a", ["a24_f"])],
        "second": [_step("s_a", ["a24_f"]), _step("s_b", ["a24_f"], after=["s_a"])],
    }
    versions = {
        name: rt.compose_process_version(
            "a24_proc", "p", steps[name], actor=AUTHOR
        ).process_version
        for name in ("first", "second")
    }
    ids = {name: version.process_version_id for name, version in versions.items()}
    other = rt.compose_process_version(
        "a24_other", "q", steps["first"], actor=AUTHOR
    ).process_version.process_version_id
    of_process = {"filter_kind": "equals", "field": "process_id", "value": "a24_proc"}

    def check_listed(actor):
        before = rt.store_dump()
        processes = rt.page_records("process", page_size=200, actor=actor).records.processes
        assert [p.process_id for p in processes] == ["a24_other", "a24_proc"]
        assert [p.purpose for p in processes] == ["q", "p"]
        every = rt.page_records("process_version", page_size=200, actor=actor).records
        assert [v.process_version_id for v in every.process_versions] == [
            other, ids["second"], ids["first"],
        ]
        own = rt.page_records("process_version", of_process, page_size=200, actor=actor).records
        # Newest first (A16 rule 6), whole: what the owner reads before activating.
        assert list(own.process_versions) == [versions["second"], versions["first"]]
        after = [step.after for step in own.process_versions[0].steps]
        assert [list(names) for names in after] == [[], ["s_a"]]
        assert rt.store_dump() == before

    def check_active(actor, name, activation):
        before = rt.store_dump()
        answer = rt.read_process("a24_proc", actor=actor)
        assert (answer.process.process_id, answer.process.purpose) == ("a24_proc", "p")
        if name is None:
            assert answer.active_version is None
            assert answer.activation is None
        else:
            assert answer.active_version == versions[name]
            assert answer.activation == activation
        assert rt.store_dump() == before

    for actor in (OWNER, HELPER):
        check_listed(actor)
        check_active(actor, None, None)
        before = rt.store_dump()
        assert _refusal(rt.read_process, "a24_absent", actor=actor).code == "unknown_reference"
        assert rt.store_dump() == before

    for name in ("first", "second"):
        activation = rt.activate_process_version(ids[name], actor=OWNER)
        for actor in (OWNER, HELPER):
            check_active(actor, name, activation)
            check_listed(actor)

    # Another process's activation is not this one's.
    before = rt.store_dump()
    assert rt.read_process("a24_other", actor=OWNER).active_version is None
    assert rt.store_dump() == before

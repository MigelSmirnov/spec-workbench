"""Witness tests for accepted decision A26 (02_rules_flows.md).

A flow node names another flow's version and stands for that version's graph:
the parent is proven and run as if that graph were written in the node's
place. Only function and operation nodes execute; inside a flow node each is
named by its node path.

The Factory project supplies the ``semantic_runtime`` pytest fixture. It binds
these scenarios to the generated public operations of State 5 — named here by
their operation names, with arguments shaped as the State 6 models — without
changing the assertions below. Each test gets a fresh, empty kernel store.

Fixture surface used here:

- ``issue_contract_version``, ``add_trial_case``, ``submit_implementation``,
  ``compose_flow_version``, ``propose_binding``, as agent ``author``;
  ``activate_flow_version``, ``accept_binding``, ``start_run``,
  ``resume_run``, ``active_flow_version``, ``page_records`` and
  ``grant_standing_approval(flow_id, node_id, enclosing_nodes=())``, as the
  owner unless ``actor=`` says otherwise;
- capabilities ``release`` (``ceilings``), ``stub_service()``, ``manifest``
  and ``installation``.

A node inside a flow node shows in the trace with ``enclosing``, one level
(``node_id``, ``map_index``) per flow node around it (State 1, node path).
"""

import pytest

NUMBER = '{"type":"integer"}'
VERDICT = '{"enum":["new","duplicate"]}'

OWNER = {"kind": "owner", "agent_name": None}
AUTHOR = {"kind": "agent", "agent_name": "author"}

INSTANCE = "rig"
CREDENTIAL_HEADER = "X-Api-Key"
CREDENTIAL = "a26-fixture-credential"

COPY_X = "def run(inputs):\n    return {'y': inputs['x']}\n"
ADD_ONE = "def run(inputs):\n    return {'y': inputs['x'] + 1}\n"
ADD_TEN = "def run(inputs):\n    return {'y': inputs['x'] + 10}\n"
SCREEN_NUMBER = (
    "def run(inputs):\n"
    "    verdict = 'duplicate' if inputs['x'] < 1 else 'new'\n"
    "    return {'verdict': verdict, 'item': inputs['x']}\n"
)


def _port(name, direction, schema=NUMBER, disclosure_class=None, cardinality="one"):
    return {
        "name": name,
        "direction": direction,
        "value_schema": schema,
        "carriage": "value",
        "media_type": None,
        "cardinality": cardinality,
        "disclosure_class": disclosure_class,
    }


def _value(port, json_text):
    return {"payload_kind": "json", "port": port, "json_text": json_text}


def _function_node(node_id, contract_version_id, map_over=()):
    return {
        "node_id": node_id,
        "kind": "function",
        "contract_version_id": contract_version_id,
        "binding_id": None,
        "flow_version_id": None,
        "map_over": list(map_over),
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


def _flow_node(node_id, flow_version_id, map_over=()):
    return {
        "node_id": node_id,
        "kind": "flow",
        "contract_version_id": None,
        "binding_id": None,
        "flow_version_id": flow_version_id,
        "map_over": list(map_over),
    }


def _edge(from_node, from_port, to_node, to_port, guard=None):
    """A flow input or output endpoint has the empty node id (A05 rule 2)."""
    return {
        "from_node": from_node,
        "from_port": from_port,
        "to_node": to_node,
        "to_port": to_port,
        "guard": guard,
    }


def _enum(value):
    return getattr(value, "value", value)


def _phase(failure):
    return _enum(failure.phase)


def _edge_key(failure):
    edge = failure.edge
    return None if edge is None else (edge.from_node, edge.from_port, edge.to_node, edge.to_port)


def _function(rt, slot_id, code, *, inputs=None, outputs=None, case=None):
    """An admitted, active function, by default of one integer `x` to `y`.
    Returns (contract_version_id, implementation_id)."""
    contract_version_id = rt.issue_contract_version(
        slot_id,
        purpose=f"A26 witness: {slot_id}",
        inputs=inputs or [_port("x", "input", disclosure_class="open")],
        outputs=outputs or [_port("y", "output")],
    )
    rt.add_trial_case(contract_version_id, inputs=case or [_value("x", "1")])
    submission = rt.submit_implementation(contract_version_id, code)
    assert _enum(submission.verdict.verdict) == "admitted"
    return contract_version_id, submission.implementation.implementation_id


def _compose(rt, flow_id, inputs, outputs, nodes, edges, actor=AUTHOR):
    return rt.compose_flow_version(
        flow_id,
        purpose=f"A26 witness: {flow_id}",
        inputs=inputs,
        outputs=outputs,
        nodes=nodes,
        edges=edges,
        constants=[],
        actor=actor,
    )


def _x_to_y_version(rt, flow_id, contract_version_id, in_class="open"):
    """A version of flow `flow_id`: flow input `x` → function node `a` → flow
    output `y`. Not activated."""
    composed = _compose(
        rt, flow_id,
        inputs=[_port("x", "input", disclosure_class=in_class)],
        outputs=[_port("y", "output")],
        nodes=[_function_node("a", contract_version_id)],
        edges=[_edge("", "x", "a", "x"), _edge("a", "y", "", "y")],
    )
    return composed


def _parent_over(rt, flow_id, flow_version_id, in_class="open", map_over=()):
    """A parent: flow input `p` → flow node `f` (port `x`) → flow output `out`;
    with `map_over`, `p` and `out` are `many`."""
    cardinality = "many" if map_over else "one"
    return _compose(
        rt, flow_id,
        inputs=[_port("p", "input", disclosure_class=in_class, cardinality=cardinality)],
        outputs=[_port("out", "output", cardinality=cardinality)],
        nodes=[_flow_node("f", flow_version_id, map_over)],
        edges=[_edge("", "p", "f", "x"), _edge("f", "y", "", "out")],
    )


def _trace(rt, run_id):
    """The run's NodeExecutions in store order (pages come newest first)."""
    page = rt.page_records(
        "node_execution",
        {"filter_kind": "equals", "field": "run_id", "value": run_id},
        page_size=200,
    )
    return list(reversed(page.records.node_executions))


def _path(record):
    """A record's node path with each level's map index."""
    levels = tuple((level.node_id, level.map_index) for level in record.enclosing)
    return levels + ((record.node_id, record.map_index),)


def _produced(run, port):
    (output,) = [output for output in run.outputs if output.port == port]
    assert _enum(output.output_kind) == "produced"
    return output.value


def _service(rt, service_id, capabilities):
    """A stub service selected for `service_id`, with its credential (A17);
    `capabilities` are (name, "METHOD /path", effect_class)."""
    stub = rt.stub_service()
    rt.manifest.write_record(service_id, {
        "service": service_id,
        "capabilities": [
            {"name": name, "exposed_as": {"http_api": [route]},
             "effect_class": effect_class, "idempotency_key": None}
            for name, route, effect_class in capabilities
        ],
        "instances": [{
            "instance_name": INSTANCE, "api_base_url": stub.base_url,
            "required_headers": None, "instance_class": "disposable_rig",
        }],
    })
    rt.installation.select_instance(service_id, INSTANCE)
    rt.installation.set_credential(service_id, CREDENTIAL_HEADER, CREDENTIAL)
    # The kernel reads its configuration once, at start (A10 test 7): a
    # service set up after an earlier call is seen only by a kernel started
    # after it, so stop it here; the next call starts it again.
    rt.stop()
    return stub


def _binding(rt, service_id, operation_name, outputs=True):
    proposed = rt.propose_binding(
        service_id, operation_name,
        inputs=[_port("x", "input", disclosure_class="open")],
        outputs=[_port("y", "output", disclosure_class="open")] if outputs else [],
    )
    return rt.accept_binding(proposed.binding_id, actor=OWNER).binding_id


def test_named_version_proven_or_parent_fails(semantic_runtime):
    """[witness: verification:kernel_a26_named_version_proven_or_parent_fails]

    A26 Required test 1, A26-1: a parent naming a version whose proof fails at
    an edge fails at its flow node with that edge's failure under the flow
    node's path; after that version is replaced by a proven one under a new id
    and the parent composed again, the parent is proven. A parent naming a
    `flow_version_id` the kernel does not hold is refused at composition and
    nothing is kept.
    """
    rt = semantic_runtime
    add_one, _ = _function(rt, "a26_add_one", ADD_ONE)

    # Kept, but unproven: the edge into `a` names a port `a` does not have.
    broken = _compose(
        rt, "a26_inner",
        inputs=[_port("x", "input", disclosure_class="open")],
        outputs=[_port("y", "output")],
        nodes=[_function_node("a", add_one)],
        edges=[_edge("", "x", "a", "nope"), _edge("a", "y", "", "y")],
    )
    assert broken.proof.proven is False
    inner_failure = broken.proof.failure
    assert _phase(inner_failure) == "edges"

    parent = _parent_over(rt, "a26_parent", broken.flow_version.flow_version_id)
    assert parent.proof.proven is False
    failure = parent.proof.failure
    # A26 rule 2: the inner failure, its path prefixed by the flow node's id.
    assert tuple(failure.enclosing_nodes) == ("f",) + tuple(inner_failure.enclosing_nodes)
    assert _phase(failure) == _phase(inner_failure)
    assert failure.node_id == inner_failure.node_id
    assert _edge_key(failure) == _edge_key(inner_failure) == ("", "x", "a", "nope")

    fixed = _x_to_y_version(rt, "a26_inner", add_one)
    assert fixed.proof.proven is True
    assert fixed.flow_version.flow_version_id != broken.flow_version.flow_version_id
    again = _parent_over(rt, "a26_parent", fixed.flow_version.flow_version_id)
    assert again.proof.proven is True

    # A05 rule 7, A26 rule 2: a version the kernel does not hold is a
    # pre-proof refusal; no Flow is created for the new name.
    with pytest.raises(Exception) as exc:
        _parent_over(rt, "a26_orphan", "fv-not-held-by-this-kernel")
    assert exc.value.code == "refused"
    with pytest.raises(Exception) as exc:
        rt.active_flow_version("a26_orphan")
    assert exc.value.code == "unknown_reference"


def test_boundary_class_is_declared_class(semantic_runtime):
    """[witness: verification:kernel_a26_boundary_class_is_declared_class]

    A26 Required test 2, A26-2: a flow node whose version declares a
    `business_confidential` flow input refuses, in phase 8, an edge that can
    carry `personal_data`, and accepts one that carries `open`; the inner
    function's output in a run then has class `open`.
    """
    rt = semantic_runtime
    copy, _ = _function(
        rt, "a26_confidential_copy", COPY_X,
        inputs=[_port("x", "input", disclosure_class="business_confidential")],
    )
    inner = _x_to_y_version(rt, "a26_inner", copy, in_class="business_confidential")
    assert inner.proof.proven is True
    inner_id = inner.flow_version.flow_version_id

    refused = _parent_over(rt, "a26_personal", inner_id, in_class="personal_data")
    assert refused.proof.proven is False
    assert _phase(refused.proof.failure) == "disclosure"
    assert tuple(refused.proof.failure.enclosing_nodes) == ()
    assert _edge_key(refused.proof.failure) == ("", "p", "f", "x")

    accepted = _parent_over(rt, "a26_open", inner_id, in_class="open")
    assert accepted.proof.proven is True
    rt.activate_flow_version(accepted.flow_version.flow_version_id, actor=OWNER)
    run = rt.start_run("a26_open", inputs=[_value("p", "3")])
    assert _enum(run.status) == "succeeded", run

    # A26 rule 3: the value keeps the class it arrived with.
    (inner_record,) = [r for r in _trace(rt, run.run_id) if _path(r) == (("f", None), ("a", None))]
    (y_port,) = [port for port in inner_record.outputs if port.port == "y"]
    (item,) = y_port.items
    assert _enum(item.disclosure_class) == "open"
    assert _enum(_produced(run, "out").disclosure_class) == "open"


def test_mapped_flow_node_one_value_per_output(semantic_runtime):
    """[witness: verification:kernel_a26_mapped_flow_node_one_value_per_output]

    A26 Required test 3, A26-3: a mapped flow node whose version has a guarded
    flow output is refused in phase 5, and so is one whose version has a
    `many` flow output; with every output `one` and always produced it is
    proven, and a run over `[1,2,3]` yields three-element lists in element
    order.
    """
    rt = semantic_runtime
    add_one, _ = _function(rt, "a26_add_one", ADD_ONE)
    screen, _ = _function(
        rt, "a26_screen", SCREEN_NUMBER,
        outputs=[_port("item", "output"), _port("verdict", "output", VERDICT)],
    )

    guarded = _compose(
        rt, "a26_guarded",
        inputs=[_port("x", "input", disclosure_class="open")],
        outputs=[_port("y", "output")],
        nodes=[_function_node("a", screen)],
        edges=[
            _edge("", "x", "a", "x"),
            _edge("a", "item", "", "y",
                  guard={"guard_port": "verdict", "guard_value": '"new"'}),
        ],
    )
    assert guarded.proof.proven is True
    many = _compose(
        rt, "a26_many",
        inputs=[_port("x", "input", disclosure_class="open", cardinality="many")],
        outputs=[_port("y", "output", cardinality="many")],
        nodes=[_function_node("a", add_one, map_over=["x"])],
        edges=[_edge("", "x", "a", "x"), _edge("a", "y", "", "y")],
    )
    assert many.proof.proven is True
    plain = _x_to_y_version(rt, "a26_plain", add_one)
    assert plain.proof.proven is True

    for refused_version in (guarded, many):
        parent = _parent_over(
            rt, "a26_mapped_" + refused_version.flow_version.flow_id,
            refused_version.flow_version.flow_version_id, map_over=["x"],
        )
        assert parent.proof.proven is False
        assert _phase(parent.proof.failure) == "cardinality"
        assert parent.proof.failure.node_id == "f"
        assert tuple(parent.proof.failure.enclosing_nodes) == ()

    parent = _parent_over(
        rt, "a26_mapped_plain", plain.flow_version.flow_version_id, map_over=["x"]
    )
    assert parent.proof.proven is True
    rt.activate_flow_version(parent.flow_version.flow_version_id, actor=OWNER)
    run = rt.start_run("a26_mapped_plain", inputs=[_value("p", "[1,2,3]")])
    assert _enum(run.status) == "succeeded", run
    assert _produced(run, "out").json_text == "[2,3,4]"
    elements = [
        _path(r) for r in _trace(rt, run.run_id) if r.node_id == "a"
    ]
    assert elements == [
        (("f", 0), ("a", None)),
        (("f", 1), ("a", None)),
        (("f", 2), ("a", None)),
    ]


def _chain(rt, flow_id, contract_version_id, count, extra_nodes=(), extra_tail=None):
    """A version of `count` function nodes `n0000`… chained `x`→`y`, from flow
    input `x` to flow output `y`. `extra_nodes` (node dicts) follow, fed by
    the chain's end, and `extra_tail` names the node feeding `y` instead."""
    ids = [f"n{i:04d}" for i in range(count)]
    nodes = [_function_node(node_id, contract_version_id) for node_id in ids]
    edges = [_edge("", "x", ids[0], "x")]
    edges += [_edge(a, "y", b, "x") for a, b in zip(ids, ids[1:])]
    nodes += list(extra_nodes)
    last = ids[-1]
    for node in extra_nodes:
        edges.append(_edge(last, "y", node["node_id"], "x"))
        last = node["node_id"]
    edges.append(_edge(extra_tail or last, "y", "", "y"))
    return _compose(
        rt, flow_id,
        inputs=[_port("x", "input", disclosure_class="open")],
        outputs=[_port("y", "output")],
        nodes=nodes,
        edges=edges,
    )


def test_expanded_nodes_within_ceiling(semantic_runtime):
    """[witness: verification:kernel_a26_expanded_nodes_within_ceiling]

    A26 Required test 4, A26-4: a flat version of exactly
    `flow_expanded_nodes_max` function nodes is proven and one of one more
    fails in phase 1 at its last node by `node_id`; a version naming the same
    inner version of 2048 nodes at two flow nodes is proven, counting both
    occurrences, and adding one function node whose `node_id` orders after
    both fails at that node.
    """
    rt = semantic_runtime
    ceiling = rt.release.ceilings["flow_expanded_nodes_max"]
    assert ceiling == 4096
    copy, _ = _function(rt, "a26_copy", COPY_X)

    at_ceiling = _chain(rt, "a26_flat", copy, ceiling)
    assert at_ceiling.proof.proven is True
    over = _chain(rt, "a26_flat_over", copy, ceiling + 1)
    assert over.proof.proven is False
    assert _phase(over.proof.failure) == "nodes"
    assert over.proof.failure.node_id == f"n{ceiling:04d}"

    half = _chain(rt, "a26_half", copy, ceiling // 2)
    assert half.proof.proven is True
    half_id = half.flow_version.flow_version_id

    def twice(flow_id, extra=()):
        nodes = [_flow_node("f1", half_id), _flow_node("f2", half_id)] + list(extra)
        edges = [_edge("", "x", "f1", "x"), _edge("f1", "y", "f2", "x")]
        last = "f2"
        for node in extra:
            edges.append(_edge(last, "y", node["node_id"], "x"))
            last = node["node_id"]
        edges.append(_edge(last, "y", "", "y"))
        return _compose(
            rt, flow_id,
            inputs=[_port("x", "input", disclosure_class="open")],
            outputs=[_port("y", "output")],
            nodes=nodes,
            edges=edges,
        )

    both = twice("a26_twice")
    assert both.proof.proven is True
    # `g` orders after `f1` and `f2`; the running count passes the ceiling
    # at it, not at a flow node.
    one_more = twice("a26_twice_over", extra=[_function_node("g", copy)])
    assert one_more.proof.proven is False
    assert _phase(one_more.proof.failure) == "nodes"
    assert one_more.proof.failure.node_id == "g"
    assert tuple(one_more.proof.failure.enclosing_nodes) == ()


def test_inner_effect_counts_and_grant_by_path(semantic_runtime):
    """[witness: verification:kernel_a26_inner_effect_and_grant_by_path]

    A26 Required test 5, A26-5 and A26-7: a parent whose flow node's version
    holds a `state-transition` operation has `highest_effect_class`
    `state-transition`, cannot be activated by an agent, and after the owner
    grants that operation by its node path in the parent, a run sends without
    asking; a grant on the same node of the named version alone does not
    apply.
    """
    rt = semantic_runtime
    stub = _service(rt, "a26_ledger", [("post", "POST /entries", "state-transition")])
    stub.on("POST", "/entries", json={"y": 7})
    post = _binding(rt, "a26_ledger", "post")

    inner = _compose(
        rt, "a26_inner",
        inputs=[_port("x", "input", disclosure_class="open")],
        outputs=[_port("y", "output")],
        nodes=[_operation_node("save", post)],
        edges=[_edge("", "x", "save", "x"), _edge("save", "y", "", "y")],
    )
    assert inner.proof.proven is True
    inner_id = inner.flow_version.flow_version_id
    rt.activate_flow_version(inner_id, actor=OWNER)
    # A grant on `save` of the named version itself (A06 rule 5).
    rt.grant_standing_approval("a26_inner", "save", enclosing_nodes=[], actor=OWNER)

    parent = _parent_over(rt, "a26_parent", inner_id)
    assert parent.proof.proven is True
    assert _enum(parent.proof.highest_effect_class) == "state-transition"
    parent_id = parent.flow_version.flow_version_id
    with pytest.raises(Exception) as exc:
        rt.activate_flow_version(parent_id, actor=AUTHOR)
    assert exc.value.code == "refused"
    activation = rt.activate_flow_version(parent_id, actor=OWNER)
    assert _enum(activation.highest_effect_class) == "state-transition"

    # The inner version's grant does not cover `f/save` of the parent.
    asked = rt.start_run("a26_parent", inputs=[_value("p", "1")])
    assert _enum(asked.status) == "awaiting_approval"
    assert [(tuple((l.node_id, l.map_index) for l in w.enclosing), w.node_id, _enum(w.reason))
            for w in asked.waiting] == [((("f", None),), "save", "owner_approval")]
    assert stub.requests == []

    # A26-7: a grant names an operation node, never a flow node.
    with pytest.raises(Exception) as exc:
        rt.grant_standing_approval("a26_parent", "f", enclosing_nodes=[], actor=OWNER)
    assert exc.value.code == "refused"

    grant = rt.grant_standing_approval("a26_parent", "save", enclosing_nodes=["f"], actor=OWNER)
    assert tuple(grant.enclosing_nodes) == ("f",)
    assert grant.flow_version_id == parent_id
    sent = rt.start_run("a26_parent", inputs=[_value("p", "2")])
    assert _enum(sent.status) == "succeeded", sent
    assert len(stub.requests) == 1
    assert _produced(sent, "out").json_text == "7"


def test_node_path_order_and_mapped_elements(semantic_runtime):
    """[witness: verification:kernel_a26_node_path_order]

    A26 Required test 6, A26-6: two ready nodes inside a flow node `f` and a
    ready node `g` run as `f/a`, `f/b`, then `g`; a ready node `e` runs before
    `f/a`, and a ready node `fa` after `f/b`, a path running before a longer
    one it begins. The trace names the inner ones by their paths and pins
    their implementations by path. A flow node `m` mapped over `[x,y]` with
    inner nodes `a` and `b` runs `m/a` and `m/b` of element 0 before those of
    element 1, and two of its elements waiting on `service_unreachable` are
    sent again by a resume in element order (A14 rule 2).
    """
    rt = semantic_runtime
    copy, copy_impl = _function(rt, "a26_copy", COPY_X)
    add_one, add_impl = _function(rt, "a26_add_one", ADD_ONE)

    pair = _compose(
        rt, "a26_pair",
        inputs=[_port("x", "input", disclosure_class="open")],
        outputs=[_port("ya", "output"), _port("yb", "output")],
        nodes=[_function_node("b", add_one), _function_node("a", copy)],
        edges=[
            _edge("", "x", "a", "x"), _edge("", "x", "b", "x"),
            _edge("a", "y", "", "ya"), _edge("b", "y", "", "yb"),
        ],
    )
    assert pair.proof.proven is True
    top = ["g", "fa", "e"]
    parent = _compose(
        rt, "a26_order",
        inputs=[_port("v", "input", disclosure_class="open")],
        outputs=[_port(f"o_{n}", "output") for n in top]
        + [_port("o_f_a", "output"), _port("o_f_b", "output")],
        nodes=[_function_node(n, copy) for n in top]
        + [_flow_node("f", pair.flow_version.flow_version_id)],
        edges=[_edge("", "v", n, "x") for n in top + ["f"]]
        + [_edge(n, "y", "", f"o_{n}") for n in top]
        + [_edge("f", "ya", "", "o_f_a"), _edge("f", "yb", "", "o_f_b")],
    )
    assert parent.proof.proven is True
    rt.activate_flow_version(parent.flow_version.flow_version_id, actor=OWNER)
    run = rt.start_run("a26_order", inputs=[_value("v", "5")])
    assert _enum(run.status) == "succeeded", run
    trace = _trace(rt, run.run_id)
    assert [_path(r) for r in trace] == [
        (("e", None),),
        (("f", None), ("a", None)),
        (("f", None), ("b", None)),
        (("fa", None),),
        (("g", None),),
    ]
    # A26 rule 9: inner function nodes are pinned and executed by path.
    executed = {_path(r): r.executed.implementation_id for r in trace}
    assert executed[(("f", None), ("a", None))] == copy_impl
    assert executed[(("f", None), ("b", None))] == add_impl

    # A26 rule 8: a mapped flow node takes its elements in list order.
    stub = _service(rt, "a26_lookup", [
        ("look_a", "GET /a", "read"), ("look_b", "GET /b", "read"),
    ])
    stub.on("GET", "/a", json={"y": 1})
    stub.on("GET", "/b", json={"y": 2})
    look_a = _binding(rt, "a26_lookup", "look_a")
    look_b = _binding(rt, "a26_lookup", "look_b")
    looks = _compose(
        rt, "a26_looks",
        inputs=[_port("x", "input", disclosure_class="open")],
        outputs=[_port("ya", "output"), _port("yb", "output")],
        nodes=[_operation_node("a", look_a), _operation_node("b", look_b)],
        edges=[
            _edge("", "x", "a", "x"), _edge("", "x", "b", "x"),
            _edge("a", "y", "", "ya"), _edge("b", "y", "", "yb"),
        ],
    )
    assert looks.proof.proven is True
    mapped = _compose(
        rt, "a26_mapped",
        inputs=[_port("xs", "input", disclosure_class="open", cardinality="many")],
        outputs=[_port("ya", "output", cardinality="many"),
                 _port("yb", "output", cardinality="many")],
        nodes=[_flow_node("m", looks.flow_version.flow_version_id, map_over=["x"])],
        edges=[_edge("", "xs", "m", "x"), _edge("m", "ya", "", "ya"),
               _edge("m", "yb", "", "yb")],
    )
    assert mapped.proof.proven is True
    rt.activate_flow_version(mapped.flow_version.flow_version_id, actor=OWNER)

    run = rt.start_run("a26_mapped", inputs=[_value("xs", "[10,20]")])
    assert _enum(run.status) == "succeeded", run
    assert [r.target for r in stub.requests] == ["/a?x=10", "/b?x=10", "/a?x=20", "/b?x=20"]
    assert [_path(r) for r in _trace(rt, run.run_id)] == [
        (("m", 0), ("a", None)),
        (("m", 0), ("b", None)),
        (("m", 1), ("a", None)),
        (("m", 1), ("b", None)),
    ]

    # Two elements waiting on `service_unreachable` are sent again by one
    # resume, element 0 before element 1.
    stub.set_down(True)
    resting = rt.start_run("a26_mapped", inputs=[_value("xs", "[30,40]")])
    assert _enum(resting.status) == "pending"
    waits = sorted(
        (tuple((l.node_id, l.map_index) for l in w.enclosing), w.node_id, _enum(w.reason))
        for w in resting.waiting
    )
    assert waits == [
        ((("m", 0),), "a", "service_unreachable"),
        ((("m", 0),), "b", "service_unreachable"),
        ((("m", 1),), "a", "service_unreachable"),
        ((("m", 1),), "b", "service_unreachable"),
    ]
    stub.set_down(False)
    seen = len(stub.requests)
    resumed = rt.resume_run(resting.run_id)
    assert _enum(resumed.status) == "succeeded", resumed
    assert [r.target for r in stub.requests[seen:]] == [
        "/a?x=30", "/b?x=30", "/a?x=40", "/b?x=40",
    ]

    # A14 rule 2 at two mapped flow levels, with two mapped operations.
    # Scalar outputs keep both named versions mappable (A26 rule 4).
    expand, _ = _function(
        rt, "a26_expand", "def run(inputs):\n    x = 10 * inputs['x']\n    return {'y': [x, x + 1]}\n",
        outputs=[_port("y", "output", cardinality="many")],
    )
    fold, _ = _function(
        rt, "a26_fold", "def run(inputs):\n    return {'y': sum(inputs['x'])}\n",
        inputs=[_port("x", "input", disclosure_class="open", cardinality="many")],
        case=[_value("x", "[1,2]")],
    )

    def layer(name, children, ports):
        version = _compose(
            rt, name,
            inputs=[_port("x", "input", disclosure_class="open")],
            outputs=[_port("ya", "output"), _port("yb", "output")],
            nodes=[_function_node("expand", expand), *children,
                   _function_node("sum_a", fold), _function_node("sum_b", fold)],
            edges=[_edge("", "x", "expand", "x")]
            + [_edge("expand", "y", node["node_id"], "x") for node in children]
            + [_edge(node, port, "sum_" + key, "x") for key, (node, port) in zip("ab", ports)]
            + [_edge("sum_" + key, "y", "", "y" + key) for key in "ab"],
        )
        assert version.proof.proven is True, version.proof
        return version.flow_version.flow_version_id

    leaf = layer("a26_leaf", [
        dict(_operation_node("b", look_b), map_over=["x"]),
        dict(_operation_node("a", look_a), map_over=["x"]),
    ], [("a", "y"), ("b", "y")])
    middle = layer("a26_middle", [_flow_node("n", leaf, map_over=["x"])],
                   [("n", "ya"), ("n", "yb")])
    outer = _compose(
        rt, "a26_outer",
        inputs=[_port("xs", "input", disclosure_class="open", cardinality="many")],
        outputs=[_port(key, "output", cardinality="many") for key in ("ya", "yb")],
        nodes=[_flow_node("m", middle, map_over=["x"])],
        edges=[_edge("", "xs", "m", "x"), _edge("m", "ya", "", "ya"),
               _edge("m", "yb", "", "yb")],
    )
    assert outer.proof.proven is True, outer.proof
    rt.activate_flow_version(outer.flow_version.flow_version_id, actor=OWNER)
    stub.set_down(True)
    pending = rt.start_run("a26_outer", inputs=[_value("xs", "[2,1]")])
    assert _enum(pending.status) == "pending", pending
    assert len(pending.waiting) == 16
    stub.set_down(False)
    seen = len(stub.requests)
    done = rt.resume_run(pending.run_id)
    assert [r.target for r in stub.requests[seen:]] == [
        f"/{op}?x={base + offset}"
        for base in (200, 210, 100, 110) for op in ("a", "b") for offset in (0, 1)
    ]
    assert _enum(done.status) == "succeeded", done


def test_parent_keeps_named_version(semantic_runtime):
    """[witness: verification:kernel_a26_parent_keeps_named_version]

    A26 Required test 7, A26-1: a new activation of the named version's flow,
    after the parent was activated, leaves the parent's runs executing the
    version it names.
    """
    rt = semantic_runtime
    add_one, add_impl = _function(rt, "a26_add_one", ADD_ONE)
    add_ten, _ = _function(rt, "a26_add_ten", ADD_TEN)

    v1 = _x_to_y_version(rt, "a26_inner", add_one)
    rt.activate_flow_version(v1.flow_version.flow_version_id, actor=OWNER)
    parent = _parent_over(rt, "a26_parent", v1.flow_version.flow_version_id)
    rt.activate_flow_version(parent.flow_version.flow_version_id, actor=OWNER)
    before = rt.start_run("a26_parent", inputs=[_value("p", "1")])
    assert _produced(before, "out").json_text == "2"

    v2 = _x_to_y_version(rt, "a26_inner", add_ten)
    rt.activate_flow_version(v2.flow_version.flow_version_id, actor=OWNER)
    assert rt.start_run("a26_inner", inputs=[_value("x", "1")]).outputs[0].value.json_text == "11"

    after = rt.start_run("a26_parent", inputs=[_value("p", "1")])
    assert _enum(after.status) == "succeeded", after
    assert _produced(after, "out").json_text == "2"
    assert after.flow_version_id == parent.flow_version.flow_version_id
    (inner_record,) = [r for r in _trace(rt, after.run_id) if r.node_id == "a"]
    assert _path(inner_record) == (("f", None), ("a", None))
    assert inner_record.executed.implementation_id == add_impl


SCREEN = (
    "def run(inputs):\n"
    "    verdict = 'new' if inputs['x'] >= 500 else 'duplicate'\n"
    "    return {'verdict': verdict, 'amount': inputs['x']}\n"
)
VERDICT_ONLY = (
    "def run(inputs):\n"
    "    return {'verdict': 'new' if inputs['x'] >= 500 else 'duplicate'}\n"
)


def _guarded_parent(rt, flow_id, flow_version_id):
    """A parent: `sum` → flow node `f`; `f.amount` → `bill` and `hold`, each
    guarded on `f.verdict`; no edge of the parent leaves by `verdict`."""
    copy, _ = _function(rt, f"{flow_id}_copy", COPY_X)
    return _compose(
        rt, flow_id,
        inputs=[_port("sum", "input", disclosure_class="open")],
        outputs=[_port("billed", "output"), _port("held", "output")],
        nodes=[
            _function_node("bill", copy),
            _flow_node("f", flow_version_id),
            _function_node("hold", copy),
        ],
        edges=[
            _edge("", "sum", "f", "x"),
            _edge("f", "amount", "bill", "x",
                  guard={"guard_port": "verdict", "guard_value": '"new"'}),
            _edge("f", "amount", "hold", "x",
                  guard={"guard_port": "verdict", "guard_value": '"duplicate"'}),
            _edge("bill", "y", "", "billed"),
            _edge("hold", "y", "", "held"),
        ],
    )


def test_guard_on_flow_output_one_producer(semantic_runtime):
    """[witness: verification:kernel_a26_guard_on_flow_output_one_producer]

    A26 Required test 8, A26-1: an edge guarded on a flow node's output is
    refused in phase 4 at that edge when the named version feeds the data
    output and the guard output from two different nodes, or feeds the guard
    output through a guarded edge; when one node of the version feeds both
    outputs through unguarded edges, the parent is proven and a run
    delivers the edge exactly when that node's guard value equals the edge's,
    though no edge of the parent leaves by the guard output (decision 92).
    """
    rt = semantic_runtime
    flow_outputs = [_port("amount", "output"), _port("verdict", "output", VERDICT)]

    # Two producers: `s` feeds `amount`, `p` feeds `verdict`.
    copy, _ = _function(rt, "a26_guard_amount", COPY_X)
    judge, _ = _function(
        rt, "a26_guard_verdict", VERDICT_ONLY,
        outputs=[_port("verdict", "output", VERDICT)],
    )
    split = _compose(
        rt, "a26_guard_split",
        inputs=[_port("x", "input", disclosure_class="open")],
        outputs=[_port("amount", "output"), _port("verdict", "output", VERDICT)],
        nodes=[_function_node("p", judge), _function_node("s", copy)],
        edges=[
            _edge("", "x", "s", "x"),
            _edge("", "x", "p", "x"),
            _edge("s", "y", "", "amount"),
            _edge("p", "verdict", "", "verdict"),
        ],
    )
    assert split.proof.proven is True
    refused = _guarded_parent(rt, "a26_guard_split_parent", split.flow_version.flow_version_id)
    assert refused.proof.proven is False
    assert _phase(refused.proof.failure) == "guards"
    assert _edge_key(refused.proof.failure) == ("f", "amount", "bill", "x")

    # One producer, but the guard output is fed through a guarded edge, which
    # can leave it unproduced: refused at the same edge and condition.
    screen, _ = _function(
        rt, "a26_guard_screen", SCREEN,
        outputs=flow_outputs,
    )
    gated = _compose(
        rt, "a26_guard_gated",
        inputs=[_port("x", "input", disclosure_class="open")],
        outputs=flow_outputs,
        nodes=[_function_node("n", screen)],
        edges=[
            _edge("", "x", "n", "x"),
            _edge("n", "amount", "", "amount"),
            _edge("n", "verdict", "", "verdict",
                  guard={"guard_port": "verdict", "guard_value": '"new"'}),
        ],
    )
    assert gated.proof.proven is True
    refused = _guarded_parent(rt, "a26_guard_gated_parent", gated.flow_version.flow_version_id)
    assert refused.proof.proven is False
    assert _phase(refused.proof.failure) == "guards"
    assert _edge_key(refused.proof.failure) == ("f", "amount", "bill", "x")

    # One producer: `n` feeds both flow outputs through unguarded edges.
    single = _compose(
        rt, "a26_guard_single",
        inputs=[_port("x", "input", disclosure_class="open")],
        outputs=flow_outputs,
        nodes=[_function_node("n", screen)],
        edges=[
            _edge("", "x", "n", "x"),
            _edge("n", "amount", "", "amount"),
            _edge("n", "verdict", "", "verdict"),
        ],
    )
    assert single.proof.proven is True
    parent = _guarded_parent(rt, "a26_guard_single_parent", single.flow_version.flow_version_id)
    assert parent.proof.proven is True, parent.proof.failure
    rt.activate_flow_version(parent.flow_version.flow_version_id, actor=OWNER)

    big = rt.start_run("a26_guard_single_parent", inputs=[_value("sum", "700")])
    assert _enum(big.status) == "succeeded", big
    statuses = {r.node_id: _enum(r.status) for r in _trace(rt, big.run_id)}
    assert statuses["bill"] == "succeeded"
    assert statuses["hold"] == "skipped_by_guard"
    assert _produced(big, "billed").json_text == "700"

    small = rt.start_run("a26_guard_single_parent", inputs=[_value("sum", "40")])
    assert _enum(small.status) == "succeeded", small
    statuses = {r.node_id: _enum(r.status) for r in _trace(rt, small.run_id)}
    assert statuses["bill"] == "skipped_by_guard"
    assert statuses["hold"] == "succeeded"
    assert _produced(small, "held").json_text == "40"

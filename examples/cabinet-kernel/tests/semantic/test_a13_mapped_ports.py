"""Witness tests for accepted decision A13 Required tests 14-16
(02_rules_runs.md): a node mapped over several ports (A13 rules 3 and 10,
K-20) and the node-path order of ready nodes (A13 rule 2, A26 rule 7).

Element n of a node mapped over several ports takes the n-th item of each
mapped list; lists of unequal length refuse the node when it is selected,
before any element enters. Among ready nodes the next is the one with the
smallest node path, compared node id by node id, a path before a longer one
it begins.

The Factory project supplies the ``semantic_runtime`` pytest fixture. It binds
these scenarios to the generated public operations of State 5 — named here by
their operation names, with arguments shaped as the State 6 models — without
changing the assertions below. Each test gets a fresh, empty kernel store.

Fixture surface used here: ``issue_contract_version``, ``add_trial_case``,
``submit_implementation``, ``compose_flow_version``, as agent ``author``;
``activate_flow_version``, ``start_run`` and ``page_records``, as the owner;
capability ``sandbox_executions()``.
"""

NUMBER = '{"type":"integer"}'
TEXT = '{"type":"string"}'

OWNER = {"kind": "owner", "agent_name": None}

PAIR = "def run(inputs):\n    return {'y': inputs['letter'] + str(inputs['number'])}\n"
COPY_X = "def run(inputs):\n    return {'y': inputs['x']}\n"
COUNT = "def run(inputs):\n    return {'n': len(inputs['ys'])}\n"


def _port(name, direction, schema, disclosure_class=None, cardinality="one"):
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


def _flow_node(node_id, flow_version_id):
    return {
        "node_id": node_id,
        "kind": "flow",
        "contract_version_id": None,
        "binding_id": None,
        "flow_version_id": flow_version_id,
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


def _enum(value):
    return getattr(value, "value", value)


def _function(rt, slot_id, inputs, outputs, case, code):
    contract_version_id = rt.issue_contract_version(
        slot_id, purpose=f"A13 witness: {slot_id}", inputs=inputs, outputs=outputs
    )
    rt.add_trial_case(contract_version_id, inputs=case)
    submission = rt.submit_implementation(contract_version_id, code)
    assert _enum(submission.verdict.verdict) == "admitted"
    return contract_version_id


def _trace(rt, run_id):
    page = rt.page_records(
        "node_execution",
        {"filter_kind": "equals", "field": "run_id", "value": run_id},
        page_size=200,
    )
    return list(reversed(page.records.node_executions))


def _path(record):
    return tuple(level.node_id for level in record.enclosing) + (record.node_id,)


def _produced(run, port):
    (output,) = [output for output in run.outputs if output.port == port]
    assert _enum(output.output_kind) == "produced"
    return output.value.json_text


def _pair_flow(rt):
    """`j` is mapped over `letter` (text) and `number` (integer) and feeds flow output
    `ys` and node `count`, which counts the list it receives."""
    pair = _function(
        rt, "a13_pair",
        inputs=[_port("letter", "input", TEXT, "open"), _port("number", "input", NUMBER, "open")],
        outputs=[_port("y", "output", TEXT)],
        case=[_value("letter", '"a"'), _value("number", "1")],
        code=PAIR,
    )
    count = _function(
        rt, "a13_count",
        inputs=[_port("ys", "input", TEXT, "open", cardinality="many")],
        outputs=[_port("n", "output", NUMBER)],
        case=[_value("ys", '["a"]')],
        code=COUNT,
    )
    composed = rt.compose_flow_version(
        "a13_pairs",
        purpose="A13 witness: map over two ports",
        inputs=[
            _port("ps", "input", TEXT, "open", cardinality="many"),
            _port("qs", "input", NUMBER, "open", cardinality="many"),
        ],
        outputs=[_port("ys", "output", TEXT, cardinality="many"),
                 _port("n", "output", NUMBER)],
        nodes=[_function_node("j", pair, map_over=["letter", "number"]),
               _function_node("count", count)],
        edges=[
            _edge("", "ps", "j", "letter"), _edge("", "qs", "j", "number"),
            _edge("j", "y", "", "ys"), _edge("j", "y", "count", "ys"),
            _edge("count", "n", "", "n"),
        ],
        constants=[],
    )
    assert composed.proof.proven is True
    rt.activate_flow_version(composed.flow_version.flow_version_id, actor=OWNER)


def test_elements_pair_items_by_index(semantic_runtime):
    """[witness: verification:kernel_a13_elements_pair_items_by_index]

    A13 Required test 14, A13-12: a function node mapped over two ports
    receiving `["a","b"]` and `[1,2]` runs two elements, the first with `a`
    and `1`, the second with `b` and `2`, and its output list keeps that
    order.
    """
    rt = semantic_runtime
    _pair_flow(rt)
    run = rt.start_run("a13_pairs", inputs=[_value("ps", '["a","b"]'), _value("qs", "[1,2]")])
    assert _enum(run.status) == "succeeded", run
    assert _produced(run, "ys") == '["a1","b2"]'

    elements = sorted(
        (r for r in _trace(rt, run.run_id) if r.node_id == "j"),
        key=lambda record: record.map_index,
    )
    received = [
        (r.map_index, {port.port: [item.json_text for item in port.items] for port in r.inputs})
        for r in elements
    ]
    assert received == [
        (0, {"letter": ['"a"'], "number": ["1"]}),
        (1, {"letter": ['"b"'], "number": ["2"]}),
    ]


def test_unequal_lists_refuse_node(semantic_runtime):
    """[witness: verification:kernel_a13_unequal_lists_refuse_node]

    A13 Required test 15, A13-11: the same node receiving `["a","b"]` and
    `[1]` executes no element, writes one `contract_violation` record without
    `map_index` naming both ports with lengths 2 and 1, and its dependant
    concludes `upstream_failed`; receiving `[]` and `[]` it concludes
    succeeded with empty output lists.
    """
    rt = semantic_runtime
    _pair_flow(rt)

    executions = len(rt.sandbox_executions())
    run = rt.start_run("a13_pairs", inputs=[_value("ps", '["a","b"]'), _value("qs", "[1]")])
    assert _enum(run.status) == "failed", run
    assert len(rt.sandbox_executions()) == executions
    trace = _trace(rt, run.run_id)
    (refused,) = [r for r in trace if r.node_id == "j"]
    assert refused.map_index is None
    assert _enum(refused.status) == "contract_violation"
    # Rule 10: each `map_over` port with its list's length, in port name order.
    detail = refused.failure_detail.text
    assert detail.index("letter") < detail.index("number")
    assert "2" in detail[detail.index("letter"):detail.index("number")]
    assert "1" in detail[detail.index("number"):]
    (dependant,) = [r for r in trace if r.node_id == "count"]
    assert _enum(dependant.status) == "upstream_failed"

    # Lists of one length, here both empty, are never refused for their
    # lengths: no element runs and the outputs are empty lists.
    empty = rt.start_run("a13_pairs", inputs=[_value("ps", "[]"), _value("qs", "[]")])
    assert _enum(empty.status) == "succeeded", empty
    assert _produced(empty, "ys") == "[]"
    assert _produced(empty, "n") == "0"
    (record,) = [r for r in _trace(rt, empty.run_id) if r.node_id == "j"]
    assert (record.map_index, _enum(record.status)) == (None, "succeeded")


def test_next_node_by_node_path(semantic_runtime):
    """[witness: verification:kernel_a13_next_node_by_node_path]

    A13 Required test 16, A13-2 and A26-6: in a flow with a flow node `f`
    whose inner nodes `a` and `b` are ready together with top-level nodes `e`,
    `fa` and `g`, the nodes run as `e`, `f/a`, `f/b`, `fa`, `g` — node paths
    compared node id by node id, a path before a longer one it begins;
    without flow nodes the order is the `node_id` order of test 1.
    """
    rt = semantic_runtime
    copy = _function(
        rt, "a13_copy",
        inputs=[_port("x", "input", NUMBER, "open")],
        outputs=[_port("y", "output", NUMBER)],
        case=[_value("x", "1")],
        code=COPY_X,
    )

    def compose(flow_id, inputs, outputs, nodes, edges):
        composed = rt.compose_flow_version(
            flow_id, purpose=f"A13 witness: {flow_id}", inputs=inputs,
            outputs=outputs, nodes=nodes, edges=edges, constants=[],
        )
        assert composed.proof.proven is True
        return composed.flow_version.flow_version_id

    inner = compose(
        "a13_inner",
        inputs=[_port("x", "input", NUMBER, "open")],
        outputs=[_port("ya", "output", NUMBER), _port("yb", "output", NUMBER)],
        nodes=[_function_node("b", copy), _function_node("a", copy)],
        edges=[_edge("", "x", "a", "x"), _edge("", "x", "b", "x"),
               _edge("a", "y", "", "ya"), _edge("b", "y", "", "yb")],
    )
    top = ["g", "fa", "e"]
    parent = compose(
        "a13_paths",
        inputs=[_port("v", "input", NUMBER, "open")],
        outputs=[_port(f"o_{n}", "output", NUMBER) for n in top]
        + [_port("o_f_a", "output", NUMBER), _port("o_f_b", "output", NUMBER)],
        nodes=[_function_node(n, copy) for n in top] + [_flow_node("f", inner)],
        edges=[_edge("", "v", n, "x") for n in top + ["f"]]
        + [_edge(n, "y", "", f"o_{n}") for n in top]
        + [_edge("f", "ya", "", "o_f_a"), _edge("f", "yb", "", "o_f_b")],
    )
    rt.activate_flow_version(parent, actor=OWNER)
    for _ in range(2):
        run = rt.start_run("a13_paths", inputs=[_value("v", "1")])
        assert _enum(run.status) == "succeeded", run
        assert [_path(r) for r in _trace(rt, run.run_id)] == [
            ("e",), ("f", "a"), ("f", "b"), ("fa",), ("g",),
        ]

    # Without flow nodes, the `node_id` order: `e`, `fa`, `g`.
    flat = compose(
        "a13_flat",
        inputs=[_port("v", "input", NUMBER, "open")],
        outputs=[_port(f"o_{n}", "output", NUMBER) for n in top],
        nodes=[_function_node(n, copy) for n in top],
        edges=[_edge("", "v", n, "x") for n in top]
        + [_edge(n, "y", "", f"o_{n}") for n in top],
    )
    rt.activate_flow_version(flat, actor=OWNER)
    run = rt.start_run("a13_flat", inputs=[_value("v", "1")])
    assert [_path(r) for r in _trace(rt, run.run_id)] == [("e",), ("fa",), ("g",)]

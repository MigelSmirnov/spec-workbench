"""Witness test for accepted decision A13 rule 6 (02_rules_runs.md) and A15
rule 4: a value list a mapped node delivers is delivered only within
`stored_value_bytes_max` and `json_depth_max` (A20 rule 1). When it exceeds
one, it is not delivered, the node is failed for its dependants, which
conclude `upstream_failed`, the run ends `failed`, and every element's record
stays `succeeded`: no record states that failure.

The Factory project supplies the ``semantic_runtime`` pytest fixture. It binds
these scenarios to the generated public operations of State 5 — named here by
their operation names, with arguments shaped as the State 6 models — without
changing the assertions below. Each test gets a fresh, empty kernel store.

Fixture surface used here:

- ``issue_contract_version``, ``add_trial_case``, ``submit_implementation``,
  ``compose_flow_version``, as agent ``author``; ``activate_flow_version``,
  ``start_run`` and ``page_records``, as the owner.
"""

import pytest

NUMBER = '{"type":"integer"}'
ANY_VALUE = "{}"

# A20 rule 1, release v1
STORED_VALUE_BYTES_MAX = 1048576
JSON_DEPTH_MAX = 64
BOUNDS = {
    "wall_time_ms": 30000,
    "memory_bytes": 536870912,
    "output_bytes": 67108864,
    "process_count": 8,
}

# Each element's value fits every ceiling; the list of three does not.
ELEMENT_CODE = {
    # 400 000 bytes of text each: three make a list above 1 MiB.
    "bytes": "def run(inputs):\n    return {'y': 'a' * 400000}\n",
    # Nested exactly JSON_DEPTH_MAX deep: the list holding it is one deeper.
    "depth": (
        "def run(inputs):\n"
        "    value = []\n"
        f"    for _ in range({JSON_DEPTH_MAX - 1}):\n"
        "        value = [value]\n"
        "    return {'y': value}\n"
    ),
}
COUNT_CODE = "def run(inputs):\n    return {'n': len(inputs['z'])}\n"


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


def _edge(from_node, from_port, to_node, to_port):
    """A flow input or output endpoint has the empty node id (A05 rule 2)."""
    return {
        "from_node": from_node,
        "from_port": from_port,
        "to_node": to_node,
        "to_port": to_port,
        "guard": None,
    }


def _enum(value):
    return getattr(value, "value", value)


def _admitted(semantic_runtime, slot_id, inputs, outputs, case_inputs, code):
    contract_version_id = semantic_runtime.issue_contract_version(
        slot_id,
        purpose="A13 witness: a mapped value list above a ceiling",
        inputs=inputs,
        outputs=outputs,
        resource_bounds=BOUNDS,
    )
    semantic_runtime.add_trial_case(contract_version_id, inputs=case_inputs)
    submission = semantic_runtime.submit_implementation(contract_version_id, code)
    assert _enum(submission.verdict.verdict) == "admitted"
    return contract_version_id


@pytest.mark.parametrize("ceiling", ["bytes", "depth"])
def test_value_list_above_ceiling_fails_node(semantic_runtime, ceiling):
    """[witness: verification:kernel_a13_value_list_ceiling_fails_node]

    A13 Required test 12: three elements of a mapped node each produce a
    value within every ceiling, while the value list they make exceeds
    `stored_value_bytes_max`, or nests one level deeper than
    `json_depth_max`. Every element's record is `succeeded`, the list is not
    delivered, the node that takes it concludes `upstream_failed`, the flow
    output behind it is not produced, and the run ends `failed`.
    """
    element = _admitted(
        semantic_runtime,
        "a13_ceiling_element",
        inputs=[_port("x", "input", NUMBER, "open")],
        outputs=[_port("y", "output", ANY_VALUE)],
        case_inputs=[_value("x", "1")],
        code=ELEMENT_CODE[ceiling],
    )
    count = _admitted(
        semantic_runtime,
        "a13_ceiling_count",
        inputs=[_port("z", "input", ANY_VALUE, "open", cardinality="many")],
        outputs=[_port("n", "output", NUMBER)],
        case_inputs=[_value("z", "[1]")],
        code=COUNT_CODE,
    )
    composed = semantic_runtime.compose_flow_version(
        "a13_ceiling",
        purpose="A13 witness: a mapped value list above a ceiling",
        inputs=[_port("items", "input", NUMBER, "open", cardinality="many")],
        outputs=[_port("n", "output", NUMBER)],
        nodes=[
            {
                "node_id": "count",
                "kind": "function",
                "contract_version_id": count,
                "binding_id": None,
                "flow_version_id": None,
                "map_over": [],
            },
            {
                "node_id": "mapped",
                "kind": "function",
                "contract_version_id": element,
                "binding_id": None,
                "flow_version_id": None,
                "map_over": ["x"],
            },
        ],
        edges=[
            _edge("", "items", "mapped", "x"),
            _edge("mapped", "y", "count", "z"),
            _edge("count", "n", "", "n"),
        ],
        constants=[],
    )
    assert composed.proof.proven is True
    semantic_runtime.activate_flow_version(composed.flow_version.flow_version_id)

    run = semantic_runtime.start_run("a13_ceiling", inputs=[_value("items", "[1,2,3]")])
    assert _enum(run.status) == "failed", run

    page = semantic_runtime.page_records(
        "node_execution",
        {"filter_kind": "equals", "field": "run_id", "value": run.run_id},
        page_size=200,
    )
    trace = sorted(
        (r.node_id, r.map_index if r.map_index is not None else -1, _enum(r.status))
        for r in page.records.node_executions
    )
    # A15 rule 4: the elements' records stay `succeeded`; no record of the
    # mapped node states the failure; its dependant concludes upstream_failed.
    assert trace == [
        ("count", -1, "upstream_failed"),
        ("mapped", 0, "succeeded"),
        ("mapped", 1, "succeeded"),
        ("mapped", 2, "succeeded"),
    ]

    (output,) = run.outputs
    assert output.port == "n"
    assert _enum(output.output_kind) == "missing"
    assert _enum(output.reason) == "not_produced"

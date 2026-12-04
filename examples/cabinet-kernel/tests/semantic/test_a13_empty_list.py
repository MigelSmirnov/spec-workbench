"""Witness test for accepted decision A13 rules 3 and 6 (02_rules_runs.md).

A list delivered to a node's `map_over` port fits that port when every element
fits it, so an empty list always fits; a mapped node over an empty list whose
other inputs fit executes nothing and concludes succeeded, every output an
empty list of the highest class among the node's inputs — the list it mapped
over and every other input. The test carries the witness name its Required
test declares.

The Factory project supplies the ``semantic_runtime`` pytest fixture. It binds
these scenarios to the generated public operations of State 5 — named here by
their operation names, with arguments shaped as the State 6 models — without
changing the assertions below. Each test gets a fresh, empty kernel store.

Fixture surface used here:

- ``issue_contract_version``, ``add_trial_case``, ``submit_implementation``,
  as agent ``author``; ``compose_flow_version``, as agent ``author``;
  ``activate_flow_version``, ``start_run`` and ``page_records``, as the owner;
- capability ``sandbox_executions()``: every sandbox execution, observed from
  outside it, so that none happens over the empty list.
"""

import pytest

NUMBER = '{"type":"integer"}'
TEXT = '{"type":"string"}'

DOUBLE_X = "def run(inputs):\n    return {'y': inputs['x'] + inputs['x']}\n"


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


def _trace(semantic_runtime, run_id):
    """The run's NodeExecutions in store order (pages come newest first)."""
    page = semantic_runtime.page_records(
        "node_execution",
        {"filter_kind": "equals", "field": "run_id", "value": run_id},
        page_size=200,
    )
    return list(reversed(page.records.node_executions))


def _mapped_flow(semantic_runtime, with_tag):
    """A flow mapping `mapped` over flow input `items` into flow output
    `result`; with `with_tag`, the node's inputs `a` and `b` both take the
    `personal_data` flow input `tag`, so they name one StoredValue."""
    node_inputs = [_port("x", "input", NUMBER, "open")]
    case_inputs = [_value("x", "2")]
    flow_inputs = [_port("items", "input", NUMBER, "open", cardinality="many")]
    edges = [_edge("", "items", "mapped", "x"), _edge("mapped", "y", "", "result")]
    if with_tag:
        flow_inputs.append(_port("tag", "input", TEXT, "personal_data"))
        for name in ("a", "b"):
            node_inputs.append(_port(name, "input", TEXT, "personal_data"))
            case_inputs.append(_value(name, '"shared"'))
            edges.append(_edge("", "tag", "mapped", name))

    contract_version_id = semantic_runtime.issue_contract_version(
        "a13_empty_map_element",
        purpose="A13 witness: double an integer",
        inputs=node_inputs,
        outputs=[_port("y", "output", NUMBER)],
    )
    semantic_runtime.add_trial_case(contract_version_id, inputs=case_inputs)
    submission = semantic_runtime.submit_implementation(contract_version_id, DOUBLE_X)
    assert _enum(submission.verdict.verdict) == "admitted"

    composed = semantic_runtime.compose_flow_version(
        "a13_empty_map",
        purpose="A13 witness: map over a list that may be empty",
        inputs=flow_inputs,
        outputs=[_port("result", "output", NUMBER, cardinality="many")],
        nodes=[
            {
                "node_id": "mapped",
                "kind": "function",
                "contract_version_id": contract_version_id,
                "binding_id": None,
                "map_over": "x",
            }
        ],
        edges=edges,
        constants=[],
    )
    assert composed.proof.proven is True
    semantic_runtime.activate_flow_version(composed.flow_version.flow_version_id)


@pytest.mark.parametrize("with_tag", [False, True], ids=["mapped-only", "shared-value-id"])
def test_empty_mapped_list_succeeds(semantic_runtime, with_tag):
    """[witness: verification:kernel_a13_empty_mapped_list_succeeds]

    A13 Required test 11, A13-9 and A13-10: a flow maps an integer function
    node over an empty flow input list, alone and again with two further
    `personal_data` inputs fed from one flow input: no sandbox execution
    happens, the run ends `succeeded` with one NodeExecution `succeeded` for
    the node and no `map_index`, and its flow output is the empty list, of
    class `open` alone and `personal_data` with the further inputs; a list of
    two integers over the same flow runs two elements, each receiving one
    integer.
    """
    _mapped_flow(semantic_runtime, with_tag)
    tag = [_value("tag", '"shared"')] if with_tag else []
    expected_class = "personal_data" if with_tag else "open"

    # A13 rule 3, A13-9: the empty list fits the `one` integer port `x` it is
    # mapped over, since every element of it fits; judged as one value of the
    # port, `[]` would conclude the node `contract_violation`.
    executions_before = len(semantic_runtime.sandbox_executions())
    empty = semantic_runtime.start_run("a13_empty_map", inputs=[_value("items", "[]")] + tag)
    assert len(semantic_runtime.sandbox_executions()) == executions_before
    assert _enum(empty.status) == "succeeded", empty

    # A13 rule 6, A15 rule 1: one record of the node's own, without map_index.
    trace = _trace(semantic_runtime, empty.run_id)
    assert [(r.node_id, r.map_index, _enum(r.status)) for r in trace] == [
        ("mapped", None, "succeeded")
    ]

    # A13-10: the output is the empty list, not a list holding it, of the
    # highest class among the node's inputs. With `a` and `b` naming one
    # StoredValue, a class read that expects one record per input fails here.
    (output,) = empty.outputs
    assert (output.port, _enum(output.output_kind)) == ("result", "produced")
    assert output.value.json_text == "[]"
    assert _enum(output.value.disclosure_class) == expected_class

    # Control, A13 rule 3: over a non-empty list each element enters `x` as
    # that port's value.
    full = semantic_runtime.start_run("a13_empty_map", inputs=[_value("items", "[3,4]")] + tag)
    assert _enum(full.status) == "succeeded", full
    elements = sorted(
        (r for r in _trace(semantic_runtime, full.run_id) if r.node_id == "mapped"),
        key=lambda record: record.map_index,
    )
    assert [(r.map_index, _enum(r.status)) for r in elements] == [(0, "succeeded"), (1, "succeeded")]
    (full_output,) = full.outputs
    assert full_output.value.json_text == "[6,8]"
    assert _enum(full_output.value.disclosure_class) == expected_class

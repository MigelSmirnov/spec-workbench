"""A13 rule 6. Exercise empty mapping through the public runtime surface."""

import json

import pytest


def port(name, direction, schema, *, many=False, classification="open"):
    return {
        "name": name,
        "direction": direction,
        "value_schema": json.dumps({"type": schema}),
        "carriage": "value",
        "media_type": None,
        "cardinality": "many" if many else "one",
        "disclosure_class": classification if direction == "input" else None,
    }


def payload(name, value):
    return {"payload_kind": "json", "port": name, "json_text": json.dumps(value)}


def edge(source, output, destination, input_name):
    return {"from_node": source, "from_port": output, "to_node": destination,
            "to_port": input_name, "guard": None}


@pytest.mark.parametrize("shared_tag", [False, True], ids=["mapped-only", "shared-value-id"])
def test_mapping_over_empty_list(semantic_runtime, shared_tag):
    runtime = semantic_runtime
    node_inputs = [port("x", "input", "integer")]
    trial_inputs = [payload("x", 2)]
    flow_inputs = [port("items", "input", "integer", many=True)]
    run_inputs = [payload("items", [])]
    edges = [edge("", "items", "mapped", "x"), edge("mapped", "y", "", "result")]
    if shared_tag:
        flow_inputs.append(port("tag", "input", "string", classification="personal_data"))
        run_inputs.append(payload("tag", "shared"))
        for name in ("a", "b"):
            node_inputs.append(port(name, "input", "string", classification="personal_data"))
            trial_inputs.append(payload(name, "shared"))
            edges.append(edge("", "tag", "mapped", name))

    contract = runtime.issue_contract_version(
        "empty_map_element", purpose="Double an integer", inputs=node_inputs,
        outputs=[port("y", "output", "integer")],
    )
    runtime.add_trial_case(contract, inputs=trial_inputs)
    submission = runtime.submit_implementation(contract, """
def run(inputs):
    return {"y": inputs["x"] + inputs["x"]}
""")
    assert submission.verdict.verdict == "admitted"
    composed = runtime.compose_flow_version(
        "empty_map", purpose="Map over an empty integer list", inputs=flow_inputs,
        outputs=[port("result", "output", "integer", many=True)],
        nodes=[{"node_id": "mapped", "kind": "function", "contract_version_id": contract,
                "binding_id": None, "map_over": "x"}],
        edges=edges, constants=[],
    )
    assert composed.proof.proven
    runtime.activate_flow_version(composed.flow_version.flow_version_id)

    executions_before = len(runtime.sandbox_executions())
    run = runtime.start_run("empty_map", inputs=run_inputs)
    assert len(runtime.sandbox_executions()) == executions_before
    assert run.status == "succeeded", run
    trace = runtime.page_records(
        "node_execution", {"filter_kind": "equals", "field": "run_id", "value": run.run_id},
        page_size=10,
    ).records.node_executions
    assert [(r.node_id, r.map_index, r.status) for r in trace] == [
        ("mapped", None, "succeeded")
    ]
    output, = run.outputs
    assert (output.port, output.output_kind) == ("result", "produced")
    assert output.value.disclosure_class == ("personal_data" if shared_tag else "open")
    assert json.loads(output.value.json_text) == []

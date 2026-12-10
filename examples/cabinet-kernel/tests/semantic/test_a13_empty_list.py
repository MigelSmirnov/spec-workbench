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
  outside it, so that the mapped node runs none over the empty list.

The class of an empty file list is not shown by the trace, which shows a file
list by its files; a downstream node `count` that receives the list and
counts its files shows it instead: its output takes the highest class it
received (M21).
"""

import base64

import pytest

FILE_SCHEMA = "{}"
PHOTO = "image/png"
NUMBER = '{"type":"integer"}'
TEXT = '{"type":"string"}'

DOUBLE_X = (
    "def run(inputs):\n"
    "    return {'y': inputs['x'] + inputs['x'], 'p': b'photo'}\n"
)
COUNT_FILES = "def run(inputs):\n    return {'n': len(inputs['files'])}\n"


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


def _file_port(name, direction, disclosure_class=None, cardinality="one"):
    return {
        "name": name,
        "direction": direction,
        "value_schema": FILE_SCHEMA,
        "carriage": "file",
        "media_type": PHOTO,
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
    """A flow mapping `mapped` over flow input `items`: its value output `y`
    feeds flow output `result`, its file output `p` feeds node `count`, whose
    count of files feeds flow output `counted`. With `with_tag`, the mapped
    node's inputs `a` and `b` both take the `personal_data` flow input `tag`,
    so they name one StoredValue, and `count` declares the class the mapped
    node's file list then carries: a proof refuses a class above the one an
    input accepts (A05 rule 1, phase 8)."""
    files_class = "personal_data" if with_tag else "open"
    node_inputs = [_port("x", "input", NUMBER, "open")]
    case_inputs = [_value("x", "2")]
    flow_inputs = [_port("items", "input", NUMBER, "open", cardinality="many")]
    edges = [
        _edge("", "items", "mapped", "x"),
        _edge("mapped", "y", "", "result"),
        _edge("mapped", "p", "count", "files"),
        _edge("count", "n", "", "counted"),
    ]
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
        outputs=[_port("y", "output", NUMBER), _file_port("p", "output")],
    )
    semantic_runtime.add_trial_case(contract_version_id, inputs=case_inputs)
    submission = semantic_runtime.submit_implementation(contract_version_id, DOUBLE_X)
    assert _enum(submission.verdict.verdict) == "admitted"

    count_version_id = semantic_runtime.issue_contract_version(
        "a13_empty_map_count",
        purpose="A13 witness: count a list of files",
        inputs=[_file_port("files", "input", files_class, cardinality="many")],
        outputs=[_port("n", "output", NUMBER)],
    )
    semantic_runtime.add_trial_case(
        count_version_id,
        inputs=[
            {
                "payload_kind": "file_list",
                "port": "files",
                "contents_base64": [base64.b64encode(b"photo").decode("ascii")],
            }
        ],
    )
    submission = semantic_runtime.submit_implementation(count_version_id, COUNT_FILES)
    assert _enum(submission.verdict.verdict) == "admitted"

    composed = semantic_runtime.compose_flow_version(
        "a13_empty_map",
        purpose="A13 witness: map over a list that may be empty",
        inputs=flow_inputs,
        outputs=[
            _port("counted", "output", NUMBER),
            _port("result", "output", NUMBER, cardinality="many"),
        ],
        nodes=[
            {
                "node_id": "count",
                "kind": "function",
                "contract_version_id": count_version_id,
                "binding_id": None,
                "flow_version_id": None,
                "map_over": [],
            },
            {
                "node_id": "mapped",
                "kind": "function",
                "contract_version_id": contract_version_id,
                "binding_id": None,
                "flow_version_id": None,
                "map_over": ["x"],
            },
        ],
        edges=edges,
        constants=[],
    )
    assert composed.proof.proven is True
    semantic_runtime.activate_flow_version(composed.flow_version.flow_version_id)


@pytest.mark.parametrize("with_tag", [False, True], ids=["mapped-only", "shared-value-id"])
def test_empty_mapped_list_succeeds(semantic_runtime, with_tag):
    """[witness: verification:kernel_a13_empty_mapped_list_succeeds]

    A13 Required test 11, A13-9 and A13-10: a flow maps a function node with
    a value output and a file output over an empty flow input list, alone and
    again with two further `personal_data` inputs fed from one flow input.
    The mapped node executes nothing, the run ends `succeeded` with one
    NodeExecution `succeeded` for the node and no `map_index`, and every
    output is the empty list: the value output reaches flow output `result`
    as `[]`, the file output names no file and node `count` receives it as an
    empty list; both are of class `open` alone and `personal_data` with the
    further inputs. A list of two integers over the same flow runs two
    elements, each receiving one integer.
    """
    _mapped_flow(semantic_runtime, with_tag)
    tag = [_value("tag", '"shared"')] if with_tag else []
    expected_class = "personal_data" if with_tag else "open"

    # A13 rule 3, A13-9: the empty list fits the `one` integer port `x` it is
    # mapped over, since every element of it fits; judged as one value of the
    # port, `[]` would conclude the node `contract_violation`. Only `count`,
    # which is not mapped, executes.
    executions_before = len(semantic_runtime.sandbox_executions())
    empty = semantic_runtime.start_run("a13_empty_map", inputs=[_value("items", "[]")] + tag)
    assert _enum(empty.status) == "succeeded", empty
    assert len(semantic_runtime.sandbox_executions()) == executions_before + 1

    # A13 rule 6, A15 rule 1: one record of the node's own, without map_index.
    trace = _trace(semantic_runtime, empty.run_id)
    assert sorted((r.node_id, r.map_index, _enum(r.status)) for r in trace) == [
        ("count", None, "succeeded"),
        ("mapped", None, "succeeded"),
    ]

    # A13-10, every output: the value output is the empty list, the file
    # output a list of no files.
    (mapped,) = [r for r in trace if r.node_id == "mapped"]
    shown = {port.port: list(port.items) for port in mapped.outputs}
    assert sorted(shown) == ["p", "y"]
    assert shown["p"] == []
    (y_item,) = shown["y"]
    assert y_item.json_text == "[]"
    assert _enum(y_item.disclosure_class) == expected_class

    # The flow output is the empty list, not a list holding it, of the
    # highest class among the node's inputs. With `a` and `b` naming one
    # StoredValue, a class read that expects one record per input fails here.
    outputs = {output.port: output for output in empty.outputs}
    assert sorted(outputs) == ["counted", "result"]
    result = outputs["result"]
    assert _enum(result.output_kind) == "produced"
    assert result.value.json_text == "[]"
    assert _enum(result.value.disclosure_class) == expected_class

    # The empty file list carries the same class: `count` received no file
    # and its output takes the class of what it received (M21).
    counted = outputs["counted"]
    assert counted.value.json_text == "0"
    assert _enum(counted.value.disclosure_class) == expected_class

    # Control, A13 rule 3: over a non-empty list each element enters `x` as
    # that port's value.
    full = semantic_runtime.start_run("a13_empty_map", inputs=[_value("items", "[3,4]")] + tag)
    assert _enum(full.status) == "succeeded", full
    elements = sorted(
        (r for r in _trace(semantic_runtime, full.run_id) if r.node_id == "mapped"),
        key=lambda record: record.map_index,
    )
    assert [(r.map_index, _enum(r.status)) for r in elements] == [(0, "succeeded"), (1, "succeeded")]
    full_outputs = {output.port: output for output in full.outputs}
    assert full_outputs["result"].value.json_text == "[6,8]"
    assert _enum(full_outputs["result"].value.disclosure_class) == expected_class
    assert full_outputs["counted"].value.json_text == "2"
    assert _enum(full_outputs["counted"].value.disclosure_class) == expected_class


@pytest.mark.parametrize("target", ["function", "operation"])
def test_empty_list_from_billing(semantic_runtime, target):
    """[witness: verification:kernel_a13_empty_list_from_billing]

    Billing writes once and produces the empty list on its output port.
    A mapped consumer receives that list with no element to execute or approve.
    """
    rt = semantic_runtime
    billing = rt.stub_service()
    billing.on("POST", "/invoices", status=200, json={"items": []})
    notify = rt.stub_service()
    notify.on("POST", "/notify", status=200, json={"result": "sent"})

    def configure(service, stub, path, effect):
        rt.manifest.write_record(service, {
            "service": service,
            "capabilities": [{
                "name": service, "exposed_as": {"http_api": ["POST " + path]},
                "effect_class": effect, "idempotency_key": None,
            }],
            "instances": [{
                "instance_name": "local", "api_base_url": stub.base_url,
                "required_headers": None, "instance_class": "local_dev",
            }],
        })
        rt.installation.select_instance(service, "local")
        rt.installation.set_credential(service, "X-Api-Key", "fixture-key-" + service)

    title = _port("title", "input", TEXT, "open")
    items = _port("items", "output", TEXT, "open", cardinality="many")
    item = _port("item", "input", TEXT, "open")
    result = _port("result", "output", TEXT, "open")
    configure("billing", billing, "/invoices", "draft-write")
    configure("notify", notify, "/notify", "external-effect")

    def accepted(service, inputs, outputs):
        proposed = rt.propose_binding(service, service, inputs=inputs, outputs=outputs)
        return rt.accept_binding(proposed.binding_id).binding_id

    bill = {"node_id": "bill", "kind": "operation", "contract_version_id": None,
            "binding_id": accepted("billing", [title], [items]), "flow_version_id": None, "map_over": []}
    consume = {"node_id": "consume", "kind": target, "contract_version_id": None,
               "binding_id": None, "flow_version_id": None, "map_over": ["item"]}
    if target == "operation":
        consume["binding_id"] = accepted("notify", [item], [result])
    else:
        version = rt.issue_contract_version(
            "echo_item", purpose="Echo one item", inputs=[item],
            outputs=[_port("result", "output", TEXT)],
        )
        rt.add_trial_case(version, inputs=[_value("item", '"sample"')])
        submission = rt.submit_implementation(
            version, "def run(inputs):\n    return {'result': inputs['item']}\n"
        )
        assert _enum(submission.verdict.verdict) == "admitted"
        consume["contract_version_id"] = version

    flow = rt.compose_flow_version(
        "bill_then_map", purpose="Process the items returned by Billing",
        inputs=[title], outputs=[_port("results", "output", TEXT, cardinality="many")],
        nodes=[bill, consume], edges=[_edge("", "title", "bill", "title"),
            _edge("bill", "items", "consume", "item"), _edge("consume", "result", "", "results")],
        constants=[],
    )
    assert flow.proof.proven is True
    rt.activate_flow_version(flow.flow_version.flow_version_id)
    before = len(rt.sandbox_executions())
    run = rt.start_run("bill_then_map", inputs=[_value("title", '"invoice"')])
    assert len(billing.requests) == 1
    assert billing.requests[0].body == b'{"title":"invoice"}'
    assert notify.requests == []
    assert len(rt.sandbox_executions()) == before
    by_run = {"filter_kind": "equals", "field": "run_id", "value": run.run_id}
    assert not rt.page_records("approval", by_run, page_size=200).records.approvals
    assert _enum(run.status) == "succeeded", run
    assert [(r.node_id, r.map_index, _enum(r.status)) for r in _trace(rt, run.run_id)] == [
        ("bill", None, "succeeded"), ("consume", None, "succeeded"),
    ]
    (output,) = run.outputs
    assert output.port == "results"
    assert _enum(output.output_kind) == "produced"
    assert output.value.json_text == "[]"

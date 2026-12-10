"""Witness tests for accepted decision A25 (02_rules_processes.md).

Labels are text the owner or an author sets whole on a flow or a slot; a
listing of flows or slots filters by one label, compared by code point; a
listing item gives the target's id, purpose, current labels, active version
or that none is active, its ports' names and cardinalities, and for a flow
its highest effect class.

The Factory project supplies the ``semantic_runtime`` pytest fixture. It binds
these scenarios to the generated public operations of State 5 — named here by
their operation names, with arguments shaped as the State 6 models — without
changing the assertions below. Each test gets a fresh, empty kernel store.

Fixture surface used here:

- ``issue_contract_version``, ``add_trial_case``, ``submit_implementation``,
  ``compose_flow_version``, as agent ``author``; ``activate_flow_version``, as
  the owner;
- ``set_labels(target, labels)``, ``list_flows(label=None, page_size=None,
  continuation_token=None)``, ``list_slots(...)``, each with ``actor=`` where
  the actor matters;
- capability ``store_dump()``: a LabelSet is not a listable record type
  (``LISTABLE_RECORD_TYPES``), so "records nothing" is read as "the store's
  bytes are unchanged" and "records one LabelSet" as "they changed and the
  listing shows the new set".
"""

import pytest

NUMBER = '{"type":"integer"}'

OWNER = {"kind": "owner", "agent_name": None}
AUTHOR = {"kind": "agent", "agent_name": "author"}
HELPER = {"kind": "agent", "agent_name": "helper"}

COPY_X = "def run(inputs):\n    return {'y': inputs['x']}\n"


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


def _function_node(node_id, contract_version_id):
    return {
        "node_id": node_id,
        "kind": "function",
        "contract_version_id": contract_version_id,
        "binding_id": None,
        "flow_version_id": None,
        "map_over": [],
    }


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


def _flow_target(flow_id):
    return {"target_kind": "flow", "target_id": flow_id}


def _slot_target(slot_id):
    return {"target_kind": "slot", "target_id": slot_id}


def _function(rt, slot_id):
    """An admitted, active function of one integer `x` to one integer `y`."""
    contract_version_id = rt.issue_contract_version(
        slot_id,
        purpose=f"A25 witness: {slot_id}",
        inputs=[_port("x", "input", disclosure_class="open")],
        outputs=[_port("y", "output")],
    )
    rt.add_trial_case(contract_version_id, inputs=[_value("x", "1")])
    submission = rt.submit_implementation(contract_version_id, COPY_X)
    assert _enum(submission.verdict.verdict) == "admitted"
    return contract_version_id


def _flow(rt, flow_id, contract_version_id, *, in_port="item", out_port="result",
          activate=True):
    """A flow passing `in_port` through one function node to `out_port`."""
    composed = rt.compose_flow_version(
        flow_id,
        purpose=f"A25 witness: {flow_id}",
        inputs=[_port(in_port, "input", disclosure_class="open")],
        outputs=[_port(out_port, "output")],
        nodes=[_function_node("step", contract_version_id)],
        edges=[_edge("", in_port, "step", "x"), _edge("step", "y", "", out_port)],
        constants=[],
    )
    assert composed.proof.proven is True
    if activate:
        rt.activate_flow_version(composed.flow_version.flow_version_id)
    return composed.flow_version.flow_version_id


def _listed_flows(rt, label=None):
    return {item.flow_id: item for item in rt.list_flows(label=label, page_size=50).flows}


def _listed_slots(rt, label=None):
    return {item.slot_id: item for item in rt.list_slots(label=label, page_size=50).slots}


def test_label_set_replaces_whole_set(semantic_runtime):
    """[witness: verification:kernel_a25_label_set_replaces_whole_set]

    A25 Required test 1, A25-1 and A25-2: setting `{"photo","video"}` on a
    flow records one LabelSet; setting `{"video","photo"}` records nothing;
    setting `{}` removes both.
    """
    rt = semantic_runtime
    _flow(rt, "a25_album", _function(rt, "a25_copy"))
    target = _flow_target("a25_album")

    # A25-2: never labelled, the flow's current set is empty.
    assert tuple(_listed_flows(rt)["a25_album"].labels) == ()

    before = rt.store_dump()
    labels = rt.set_labels(target, ["photo", "video"], actor=OWNER)
    assert sorted(labels) == ["photo", "video"]
    assert rt.store_dump() != before
    assert sorted(_listed_flows(rt)["a25_album"].labels) == ["photo", "video"]

    # A25 rule 2, A25-1: the same set in another order is the same set of
    # texts; it records nothing and answers the current set.
    before = rt.store_dump()
    labels = rt.set_labels(target, ["video", "photo"], actor=AUTHOR)
    assert sorted(labels) == ["photo", "video"]
    assert rt.store_dump() == before

    # The empty set removes every label, and the flow is then listed by no
    # label it had.
    labels = rt.set_labels(target, [], actor=OWNER)
    assert tuple(labels) == ()
    assert tuple(_listed_flows(rt)["a25_album"].labels) == ()
    assert "a25_album" not in _listed_flows(rt, "photo")
    assert "a25_album" not in _listed_flows(rt, "video")
    assert "a25_album" in _listed_flows(rt)


def test_labels_compared_by_code_point(semantic_runtime):
    """[witness: verification:kernel_a25_labels_compared_by_code_point]

    A25 Required test 2, A25-3 and A25-4: a flow labelled `Photo` is not
    listed by `photo`; a flow and a slot both named `resize` keep separate
    labels.
    """
    rt = semantic_runtime
    contract = _function(rt, "resize")
    _flow(rt, "a25_upper", contract)
    _flow(rt, "resize", contract)

    rt.set_labels(_flow_target("a25_upper"), ["Photo"], actor=OWNER)
    # A25-3: no case folding.
    assert "a25_upper" not in _listed_flows(rt, "photo")
    assert set(_listed_flows(rt, "Photo")) == {"a25_upper"}

    # A25 rule 1, M34: the target is a kind and an id; equal ids of two kinds
    # are two targets.
    rt.set_labels(_flow_target("resize"), ["flow-side"], actor=OWNER)
    rt.set_labels(_slot_target("resize"), ["slot-side"], actor=AUTHOR)
    assert tuple(_listed_flows(rt)["resize"].labels) == ("flow-side",)
    assert tuple(_listed_slots(rt)["resize"].labels) == ("slot-side",)
    assert set(_listed_flows(rt, "slot-side")) == set()
    assert set(_listed_slots(rt, "flow-side")) == set()
    assert set(_listed_flows(rt, "flow-side")) == {"resize"}
    assert set(_listed_slots(rt, "slot-side")) == {"resize"}


def test_label_refusals_record_nothing(semantic_runtime):
    """[witness: verification:kernel_a25_label_refusals_record_nothing]

    A25 Required test 3: a label that repeats in the request, or is empty, is
    refused and nothing is recorded; a request from an agent without the
    author right is refused as `not_permitted`. A target never labelled is
    listed by no label and shows no labels.
    """
    rt = semantic_runtime
    _flow(rt, "a25_target", _function(rt, "a25_slot"))
    target = _flow_target("a25_target")
    rt.set_labels(target, ["kept"], actor=OWNER)

    for labels in (["a", "b", "a"], ["a", ""]):
        before = rt.store_dump()
        with pytest.raises(Exception) as exc:
            rt.set_labels(target, labels, actor=OWNER)
        assert exc.value.code == "refused"
        assert rt.store_dump() == before
    assert tuple(_listed_flows(rt)["a25_target"].labels) == ("kept",)

    # A16 rule 3: setting labels needs the author right.
    before = rt.store_dump()
    with pytest.raises(Exception) as exc:
        rt.set_labels(target, ["other"], actor=HELPER)
    assert exc.value.code == "not_permitted"
    assert rt.store_dump() == before

    # A25 rule 1, first in order: an unknown target is an unknown reference,
    # even with a label that would be refused.
    with pytest.raises(Exception) as exc:
        rt.set_labels(_flow_target("a25_absent"), ["x", "x"], actor=OWNER)
    assert exc.value.code == "unknown_reference"

    # A slot never labelled: listed without a label, by no label, with none.
    slots = _listed_slots(rt)
    assert tuple(slots["a25_slot"].labels) == ()
    assert "a25_slot" not in _listed_slots(rt, "kept")
    assert "a25_slot" not in _listed_slots(rt, "")


def test_listed_flow_without_active_version(semantic_runtime):
    """A25 Required test 4 (A25 rule 4; no formal invariant states the item's
    facts, so the test binds no witness): a listed flow with no active version shows that none
    is active, the ports of its last version and its highest effect class.
    """
    rt = semantic_runtime
    contract = _function(rt, "a25_inactive_fn")
    _flow(rt, "a25_inactive", contract, in_port="first_in", out_port="first_out",
          activate=False)
    _flow(rt, "a25_inactive", contract, in_port="last_in", out_port="last_out",
          activate=False)

    item = _listed_flows(rt)["a25_inactive"]
    assert item.purpose == "A25 witness: a25_inactive"
    assert item.active_flow_version_id is None
    # A25 rule 4: names and cardinalities, no value schemas, of the last
    # version composed.
    assert sorted((p.name, _enum(p.direction), _enum(p.cardinality)) for p in item.ports) == [
        ("last_in", "input", "one"),
        ("last_out", "output", "one"),
    ]
    assert not any(hasattr(p, "value_schema") for p in item.ports)
    assert _enum(item.highest_effect_class) == "read"

    # Control: once a version is active, the item names it.
    active = _flow(rt, "a25_inactive", contract, in_port="last_in", out_port="last_out")
    assert _listed_flows(rt)["a25_inactive"].active_flow_version_id == active

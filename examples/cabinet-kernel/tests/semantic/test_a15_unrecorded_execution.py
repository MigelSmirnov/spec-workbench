"""Witness tests for a function execution whose NodeExecution the store refused.

A15 rule 1: a function execution whose record the store refused writes none;
the kernel stops and recovery executes it again (K-09, A03 rule 7), and the
attempt number counts only recorded attempts. A18 rule 4: a completed file a
record names is never overwritten, while a spooled file no record names, left
by a change that failed, is replaced at its position (A15 rule 3: only a retry
of the same attempt number writes a position again). Each test carries the
witness name its Required test declares.

The Factory project supplies the ``semantic_runtime`` pytest fixture. It binds
these scenarios to the generated public operations of State 5 — named here by
their operation names, with arguments shaped as the State 6 models — without
changing the assertions below. Each test gets a fresh, empty kernel store.

Between the kernel's own end and ``restart()`` no kernel answers a call: a
test reads there only what the fixture reads from outside the kernel, and the
records once the restarted kernel has recovered.

Fixture surface used here, as in the A15 witnesses:

- ``issue_contract_version``, ``add_trial_case``, ``submit_implementation``
  (agent ``author``); ``compose_flow_version`` and ``activate_flow_version``;
- ``start_run(flow_id, inputs)``; ``page_records`` for runs and node
  executions; ``read_spooled_file(file)``;
- ``sandbox_executions()``, ``run_spool(run_id)``, ``kernel_exited()``,
  ``restart()``;
- ``spooled_runs()``: the run_ids that have a spool directory, read from the
  data directory while the kernel is stopped;
- ``faults.node_execution_store_fails(nth)``: the store call writing the nth
  NodeExecution counted from now fails with nothing written, after the
  execution it records has published its files;
- ``faults.rewrite_spool_file(run_id, relative_path, content)``: while the
  kernel is stopped, replaces the bytes of a file in the run's spool, keeping
  its mode;
- ``spool_file_path(run_id, relative_path)``: the file's full path, for
  read-only inspection.
"""

import base64
import json
import os

import pytest

TEXT = '{"type":"string"}'
NUMBER = '{"type":"integer"}'
FILE_SCHEMA = "{}"
PHOTO = "image/png"

# A20 rule 1, release v1: every bound at its ceiling.
CEILING_BOUNDS = {
    "wall_time_ms": 30000,
    "memory_bytes": 536870912,
    "output_bytes": 67108864,
    "process_count": 8,
}

ECHO_CODE = """
def run(inputs):
    return {"y": inputs["x"]}
"""

# A file of exactly `n` bytes (n >= 5), starting with b"crash".
SIZED_FILE_CODE = """
def run(inputs):
    return {"photo": b"crash" + bytes(inputs["n"] - 5)}
"""

CHECK_CODE = """
def run(inputs):
    photo = inputs["photo"]
    if photo.startswith(b"crash"):
        raise ValueError("unreadable photo")
    return {"size": len(photo)}
"""

FILE_BYTES = 16


def _v(x):
    return getattr(x, "value", x)


def _port(name, direction, schema, disclosure_class=None):
    return {
        "name": name,
        "direction": direction,
        "value_schema": schema,
        "carriage": "value",
        "media_type": None,
        "cardinality": "one",
        "disclosure_class": disclosure_class,
    }


def _file_port(name, direction, disclosure_class=None):
    return {
        "name": name,
        "direction": direction,
        "value_schema": FILE_SCHEMA,
        "carriage": "file",
        "media_type": PHOTO,
        "cardinality": "one",
        "disclosure_class": disclosure_class,
    }


def _json(port, value):
    return {"payload_kind": "json", "port": port, "json_text": json.dumps(value)}


def _file(port, content):
    return {
        "payload_kind": "file",
        "port": port,
        "content_base64": base64.b64encode(content).decode("ascii"),
    }


def _function(semantic_runtime, slot_id, inputs, outputs, code, trial_inputs,
              resource_bounds=None):
    """A contract version with one passing trial case and an admitted, active
    implementation."""
    extra = {} if resource_bounds is None else {"resource_bounds": resource_bounds}
    contract_version_id = semantic_runtime.issue_contract_version(
        slot_id, purpose=f"A15 witness: {slot_id}", inputs=inputs, outputs=outputs, **extra
    )
    semantic_runtime.add_trial_case(contract_version_id, inputs=trial_inputs)
    submission = semantic_runtime.submit_implementation(contract_version_id, code)
    assert _v(submission.verdict.verdict) == "admitted"
    assert submission.activation is not None
    return contract_version_id


def _fn_node(node_id, contract_version_id):
    return {
        "node_id": node_id,
        "kind": "function",
        "contract_version_id": contract_version_id,
        "binding_id": None,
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


def _active_flow(semantic_runtime, flow_id, inputs, outputs, nodes, edges):
    composed = semantic_runtime.compose_flow_version(
        flow_id,
        purpose=f"A15 witness: {flow_id}",
        inputs=inputs,
        outputs=outputs,
        nodes=nodes,
        edges=edges,
        constants=[],
    )
    assert composed.proof.proven is True
    flow_version_id = composed.flow_version.flow_version_id
    semantic_runtime.activate_flow_version(flow_version_id)
    return flow_version_id


def _runs_of(semantic_runtime, flow_version_id):
    page = semantic_runtime.page_records(
        "run",
        {"filter_kind": "equals", "field": "flow_version_id", "value": flow_version_id},
        page_size=200,
    )
    return list(reversed(page.records.runs))


def _trace(semantic_runtime, run_id):
    """The run's NodeExecutions in store order."""
    page = semantic_runtime.page_records(
        "node_execution",
        {"filter_kind": "equals", "field": "run_id", "value": run_id},
        page_size=200,
    )
    return list(reversed(page.records.node_executions))


def _steps(trace, node_id):
    return [(e.attempt_number, _v(e.status)) for e in trace if e.node_id == node_id]


def _spooled_key(item):
    key = item.spooled_file
    return {
        "run_id": key.run_id,
        "producer_node_id": key.producer_node_id,
        "map_index": key.map_index,
        "attempt_number": key.attempt_number,
        "producer_port": key.producer_port,
        "list_index": key.list_index,
    }


def _failed_store_stops_kernel(semantic_runtime, flow_id, inputs):
    """Start a run whose first NodeExecution the store refuses: the request
    answers internal_error and the kernel process ends (A13 rule 7)."""
    semantic_runtime.faults.node_execution_store_fails(nth=1)
    with pytest.raises(Exception) as exc:
        semantic_runtime.start_run(flow_id, inputs=inputs)
    assert exc.value.code == "internal_error"
    assert semantic_runtime.kernel_exited() is not None


def test_unrecorded_execution_runs_again(semantic_runtime):
    """[witness: verification:kernel_a15_unrecorded_execution_runs_again]

    A15 Required test 7: A function execution whose NodeExecution the store
    refused leaves no record and stops the kernel; recovery executes the
    element again, and its record carries attempt number 1, as if the
    unrecorded execution had never been.
    """
    echo = _function(
        semantic_runtime,
        "a15_unrecorded",
        [_port("x", "input", TEXT, "open")],
        [_port("y", "output", TEXT)],
        ECHO_CODE,
        [_json("x", "ok")],
    )
    flow_version = _active_flow(
        semantic_runtime,
        "a15_unrecorded",
        inputs=[_port("word", "input", TEXT, "open")],
        outputs=[_port("said", "output", TEXT)],
        nodes=[_fn_node("f", echo)],
        edges=[_edge("", "word", "f", "x"), _edge("f", "y", "", "said")],
    )
    baseline = len(semantic_runtime.sandbox_executions())

    _failed_store_stops_kernel(semantic_runtime, "a15_unrecorded", [_json("word", "ledger")])

    # Control: the element did execute — one sandbox execution — so the one
    # record below is not an execution that never ran before the kernel ended.
    assert len(semantic_runtime.sandbox_executions()) == baseline + 1

    assert semantic_runtime.restart().started is True

    # A03 rule 7, A14 rule 5: recovery executes the element again — after the
    # start probe (A03 rule 8) — and the run succeeds.
    assert len(semantic_runtime.sandbox_executions()) == baseline + 3
    (recovered,) = _runs_of(semantic_runtime, flow_version)
    assert _v(recovered.status) == "succeeded"
    # A15 rule 1: the refused record wrote none, and nothing stands in for it —
    # the trace holds the recovered execution's record alone. M23: the attempt
    # number counts recorded attempts only.
    assert _steps(_trace(semantic_runtime, recovered.run_id), "f") == [(1, "succeeded")]


def test_unnamed_spool_file_replaced_named_kept(semantic_runtime):
    """[witness: verification:kernel_a18_unnamed_spool_file_replaced_named_kept]

    A18 Required test 7: A spooled file no record names, left by a function
    execution whose record the store refused, is replaced at its position when
    recovery executes that function element again and writes the same
    position; once a record names the file, a start leaves it unchanged while
    its run keeps its spool.
    """
    sized = _function(
        semantic_runtime,
        "a18_sized",
        [_port("n", "input", NUMBER, "open")],
        [_file_port("photo", "output")],
        SIZED_FILE_CODE,
        [_json("n", 8)],
        resource_bounds=CEILING_BOUNDS,
    )
    check = _function(
        semantic_runtime,
        "a18_check",
        [_file_port("photo", "input", "open")],
        [_port("size", "output", NUMBER)],
        CHECK_CODE,
        [_file("photo", b"ok-photo")],
    )
    flow_version = _active_flow(
        semantic_runtime,
        "a18_spool_replace",
        inputs=[_port("n", "input", NUMBER, "open")],
        outputs=[_port("size", "output", NUMBER)],
        nodes=[_fn_node("a_file", sized), _fn_node("b_check", check)],
        edges=[
            _edge("", "n", "a_file", "n"),
            _edge("a_file", "photo", "b_check", "photo"),
            _edge("b_check", "size", "", "size"),
        ],
    )

    _failed_store_stops_kernel(semantic_runtime, "a18_spool_replace", [_json("n", FILE_BYTES)])

    # The kernel is stopped: the run is found by its spool directory. The
    # execution published its file before its record was refused: a file no
    # record names, at the position of attempt 1 (A15 rule 3).
    (run_id,) = semantic_runtime.spooled_runs()
    (left,) = semantic_runtime.run_spool(run_id)

    # Other bytes of the same size at that position, which `check` would
    # accept: if the retry kept them, `b_check` would succeed.
    stranger = b"stranger" + bytes(FILE_BYTES - 8)
    semantic_runtime.faults.rewrite_spool_file(run_id, left, stranger)

    assert semantic_runtime.restart().started is True

    # A18 rule 4: the retry of attempt 1 replaced the unnamed file at its
    # position, so the record names the file the function wrote and the next
    # node read those bytes and crashed on them.
    (recovered,) = _runs_of(semantic_runtime, flow_version)
    assert recovered.run_id == run_id
    trace = _trace(semantic_runtime, run_id)
    # A15 rule 1: no record of the refused execution — the one record of
    # `a_file` is the retry's.
    assert _steps(trace, "a_file") == [(1, "succeeded")]
    assert _steps(trace, "b_check") == [(1, "crashed")]
    assert _v(recovered.status) == "failed"
    assert semantic_runtime.run_spool(run_id) == [left]
    (record,) = [e for e in trace if e.node_id == "a_file"]
    (photo_port,) = [p for p in record.outputs if p.port == "photo"]
    (item,) = photo_port.items
    written = b"crash" + bytes(FILE_BYTES - 5)
    assert semantic_runtime.read_spooled_file(_spooled_key(item)).content == written

    # A18 rule 4: a file a record names is never overwritten. The failed run
    # keeps its spool (A14 rule 4), so a start leaves the file where it is,
    # the same file with the same bytes.
    path = semantic_runtime.spool_file_path(run_id, left)
    before = os.stat(path)
    assert semantic_runtime.restart().started is True
    after = os.stat(path)
    assert (after.st_ino, after.st_mtime_ns, after.st_size) == (
        before.st_ino,
        before.st_mtime_ns,
        before.st_size,
    )
    assert semantic_runtime.read_spooled_file(_spooled_key(item)).content == written

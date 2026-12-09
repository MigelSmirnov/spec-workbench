"""Witness tests for accepted decision A23 (02_rules_functions.md).

No exchange directory outlives a start: every exchange directory is made in
the exchange area of the data directory; no process of an environment
outlives the kernel process; the next start removes everything left in the
exchange area, touching nothing outside it, and a leftover it cannot remove
stops the start with a reason naming that entry by its full path. Each test
carries the witness name its Required test declares.

The Factory project supplies the ``semantic_runtime`` pytest fixture. It binds
these scenarios to the generated public operations of State 5 — named here by
their operation names, with arguments shaped as the State 6 models — without
changing the assertions below. Each test gets a fresh, empty kernel store.

Fixture surface used here:

- ``issue_contract_version``, ``add_trial_case``, ``submit_implementation``,
  ``try_implementation``, ``read_slot`` and ``read_contract_version``, as in
  the A03 witnesses;
- ``sandbox_executions()`` (``exchange_directory`` and
  ``exchange_area_entries`` of each execution) and ``host_scratch_directory()``;
- ``restart()``, ``stop()``, ``KernelStopped``;
- ``exchange_area``: the exchange area's path below the data directory
  (``STORE_EXCHANGE_AREA_DIRECTORY``), written by a test only while the
  kernel is stopped;
- ``kill_during_sandbox_execution(nth)`` and the handle it returns;
- ``faults.unremovable_exchange_entry(name)``,
  ``faults.environment_setup_fails(nth)`` and ``faults.place_entry(relative_path,
  content=None)``.
"""

import json
import os
import socket
import time

import pytest

TEXT = '{"type":"string"}'

# Bounds below the A20 rule 1 ceilings (release v1: wall_time_ms 30000,
# process_count 8). The wall deadline is long enough that the fixture kills
# the kernel while the code still runs, never after the deadline ended it.
BOUNDS = {
    "wall_time_ms": 20000,
    "memory_bytes": 268435456,
    "output_bytes": 1024,
    "process_count": 4,
}

CONFORMING = """
def run(inputs):
    return {"y": inputs["x"]}
"""

# Two processes in the environment, both running until something ends them:
# the code itself never returns.
SPINNING = """
def run(inputs):
    import os
    if os.fork() == 0:
        while True:
            pass
    while True:
        pass
"""

# How long the test waits for the environment's processes to end once the
# kernel has ended: a margin for a slow host, not a part of the decision.
PROCESS_END_S = 5.0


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


def _json(port, value):
    return {"payload_kind": "json", "port": port, "json_text": json.dumps(value)}


def _value(enum_or_value):
    return getattr(enum_or_value, "value", enum_or_value)


def _function(semantic_runtime, slot_id):
    """A function of one text input `x` and one output `y`, with one case."""
    contract_version_id = semantic_runtime.issue_contract_version(
        slot_id,
        purpose=f"A23 witness: {slot_id}",
        inputs=[_port("x", "input", TEXT, "open")],
        outputs=[_port("y", "output", TEXT)],
        resource_bounds=dict(BOUNDS),
    )
    semantic_runtime.add_trial_case(contract_version_id, inputs=[_json("x", "hello")])
    return contract_version_id


def _entries(directory):
    return sorted(os.listdir(directory))


def test_kernel_death_leaves_no_environment_process(semantic_runtime):
    """[witness: verification:kernel_a23_kernel_death_leaves_no_environment_process]

    A23 Required test 1: When the kernel process is killed during an
    execution, no process of that environment remains.
    """
    cv = _function(semantic_runtime, "a23_kill")

    killed = semantic_runtime.kill_during_sandbox_execution(nth=1)
    with pytest.raises(semantic_runtime.KernelStopped):
        # Admission executes the one case: the spinning code never returns.
        semantic_runtime.submit_implementation(cv, SPINNING)

    # Control: the kill came while the environment ran the code — both its
    # processes were there — so an empty list below is not a kill that came
    # before the environment existed.
    assert len(killed.processes_at_kill) >= 2

    # A23 rule 2, INV-A23-1: no process of the environment outlives the
    # kernel process, although nothing of the kernel ran after SIGKILL.
    deadline = time.monotonic() + PROCESS_END_S
    left = killed.processes_now()
    while left and time.monotonic() < deadline:
        time.sleep(0.1)
        left = killed.processes_now()
    assert left == []

    # What the killed execution could leave is the content of the exchange
    # area (A23 rule 2), and the next start removes it (rule 3).
    assert killed.exchange_directory is not None
    assert os.path.dirname(killed.exchange_directory) == str(semantic_runtime.exchange_area)
    started = semantic_runtime.restart()
    assert started.started is True
    assert not os.path.lexists(killed.exchange_directory)


def test_start_removes_exchange_leftovers(semantic_runtime):
    """[witness: verification:kernel_a23_start_removes_exchange_leftovers]

    A23 Required test 2: A directory, a file, a named pipe, a Unix-domain
    socket and a symbolic link to a file outside the data directory, placed in the exchange area while
    the kernel is stopped, are gone once the kernel accepts requests; the
    link's target stays, and a file and a directory placed beside the area in
    the data directory are unchanged.
    """
    # Something in the store outside the exchange area, to see it kept.
    cv = _function(semantic_runtime, "a23_leftovers")
    semantic_runtime.stop()

    outside = semantic_runtime.host_scratch_directory()
    target = outside / "a23-target.txt"
    target.write_text("kept\n", encoding="utf-8")
    kept_directory = outside / "a23-kept"
    kept_directory.mkdir()
    (kept_directory / "inner.txt").write_text("kept too\n", encoding="utf-8")

    area = semantic_runtime.exchange_area
    # Beside the area, in the data directory: outside the area, so the start
    # leaves them as they are (A18 rule 4: nothing else is removed).
    beside_file = semantic_runtime.faults.place_entry("a23-beside.txt", b"beside\n")
    beside_directory = semantic_runtime.faults.place_entry("a23-beside-directory")
    # Private like every entry of the data directory (A18 rule 2), so the
    # start's privacy check passes and only the exchange area is in question.
    semantic_runtime.faults.place_entry("a23-beside-directory/inner.txt", b"beside too\n")
    assert beside_file.parent == area.parent == beside_directory.parent
    left_directory = area / "left-directory"
    left_directory.mkdir()
    (left_directory / "file.txt").write_text("left\n", encoding="utf-8")
    # A link inside a left directory, to a directory outside: removing the
    # left directory must not go through it.
    os.symlink(kept_directory, left_directory / "link-to-directory")
    (area / "left-file.txt").write_text("left\n", encoding="utf-8")
    os.symlink(target, area / "left-link")
    os.mkfifo(area / "left-fifo")
    # A Unix-domain socket: bound, so the entry exists, and closed, so no
    # process holds it.
    left_socket = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    left_socket.bind(str(area / "left-socket"))
    left_socket.close()
    # Control: the entries are there before the start.
    assert _entries(area) == [
        "left-directory", "left-fifo", "left-file.txt", "left-link", "left-socket"
    ]

    started = semantic_runtime.restart()
    assert started.started is True

    # A23 rule 3: the start removed every entry left in the area, of any kind.
    assert _entries(area) == []
    # A23 rule 3: a link is removed as a link and never followed — its target
    # and a directory reached through a link stay, unchanged.
    assert target.read_text(encoding="utf-8") == "kept\n"
    assert _entries(kept_directory) == ["inner.txt"]
    assert (kept_directory / "inner.txt").read_text(encoding="utf-8") == "kept too\n"
    assert beside_file.read_bytes() == b"beside\n"
    assert _entries(beside_directory) == ["inner.txt"]
    assert (beside_directory / "inner.txt").read_bytes() == b"beside too\n"
    # A23 rule 3: the removal touches nothing outside the area — the store
    # still holds what it held.
    assert semantic_runtime.read_contract_version(cv).contract_version_id == cv


def test_unremovable_leftover_stops_start(semantic_runtime):
    """[witness: verification:kernel_a23_unremovable_leftover_stops_start]

    A23 Required test 3: An entry of the exchange area that the kernel cannot
    remove makes the start fail with a reason naming it by its full path, and
    no request is accepted.
    """
    # Control: on this installation the kernel starts again, so the failed
    # start below comes from the leftover.
    _function(semantic_runtime, "a23_unremovable")
    assert semantic_runtime.restart().started is True
    semantic_runtime.stop()

    stuck = semantic_runtime.faults.unremovable_exchange_entry("a23 stuck entry")
    area = semantic_runtime.exchange_area
    # An entry after it in name order, which the kernel can remove.
    (area / "b-loose.txt").write_text("left\n", encoding="utf-8")

    outcome = semantic_runtime.restart()

    # A23 rule 4: the kernel does not start; State 5 serve_kernel: a stopped
    # start exits non-zero and names its reason on standard error, here the
    # entry by its full path.
    assert outcome.started is False
    assert outcome.exit_code not in (None, 0)
    assert str(stuck) in outcome.stderr
    assert os.path.dirname(str(stuck)) == str(area)
    # State 7 probe_sandbox: an entry that cannot be removed does not stop the
    # removal of the others.
    assert _entries(area) == [os.path.basename(str(stuck))]


def test_concluded_execution_leaves_no_directory(semantic_runtime):
    """[witness: verification:kernel_a23_concluded_execution_leaves_no_directory]

    A23 Required test 4: Once an execution has concluded with its cleanup
    confirmed — a `crashed` one whose environment could not be set up
    included (A03 rule 5) — its exchange directory no longer exists while the
    kernel goes on accepting requests, and while no execution is in progress
    the exchange area holds no exchange directory the kernel made; while one
    is in progress the area holds only that execution's exchange directory.
    """
    cv = _function(semantic_runtime, "a23_concluded")
    # Counted from here: the start probe's execution (A03 rule 8) is before.
    baseline = len(semantic_runtime.sandbox_executions())

    # One execution that passes (admission), ...
    submission = semantic_runtime.submit_implementation(cv, CONFORMING)
    assert submission.activation is not None
    # ... and one whose environment cannot be set up: the code never loads,
    # the execution is `crashed` (A03 rule 5).
    semantic_runtime.faults.environment_setup_fails(nth=1)
    (crashed,) = semantic_runtime.try_implementation(
        submission.implementation.implementation_id
    )
    assert _value(crashed.outcome) == "crashed"

    executions = semantic_runtime.sandbox_executions()[baseline:]
    assert len(executions) == 2
    area = str(semantic_runtime.exchange_area)
    for observed in executions:
        # A23 rule 1: the exchange directory was made in the exchange area.
        assert os.path.dirname(observed.exchange_directory) == area
        # While it ran, the area held that directory and nothing else: the
        # execution before it left none behind.
        assert observed.exchange_area_entries == [
            os.path.basename(observed.exchange_directory)
        ]
        # A03 rule 7, A23: a concluded execution leaves no directory.
        assert not os.path.lexists(observed.exchange_directory)

    # INV-A23-1: the kernel goes on accepting requests, and with no execution
    # in progress the area holds no directory the kernel made.
    assert semantic_runtime.read_slot("a23_concluded").current_contract_version_id == cv
    assert _entries(area) == []

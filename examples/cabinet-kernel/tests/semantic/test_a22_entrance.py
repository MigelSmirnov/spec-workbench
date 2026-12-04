"""Witness test for accepted decision A22 (02_rules_installation.md).

An idle client never holds the entrance: a connection carries one request and
ends with that request's answer, so a client that keeps its side open after
the answer delays no other client. The test carries the witness name its
Required test declares.

The Factory project supplies the ``semantic_runtime`` pytest fixture. It binds
these scenarios to the generated public operations of State 5 — named here by
their operation names, with arguments shaped as the State 6 models — without
changing the assertions below. Each test gets a fresh, empty kernel store.

Fixture surface used here:

- capability ``mcp_connection()``: a client connection to the MCP entrance
  that the test holds open; ``request(operation, request, *, timeout_s)``
  sends one request on it without asking the kernel to close after the
  answer, and ``ended_by_kernel(timeout_s)`` says whether the kernel ends the
  connection while the test sends nothing on it.
"""

# The kernel ends a connection with its answer (A22 rule 1), not after a wait:
# its end reaches the client at once, and two seconds only absorb a slow host.
# A kernel that waits for the next request on the connection never ends it.
ENDED_WITHIN_S = 2.0
# How long an answer to a request on an empty store may take on a slow host;
# a client held behind an idle connection waits without end.
ANSWERED_WITHIN_S = 30.0


def test_idle_client_does_not_hold_entrance(semantic_runtime):
    """[witness: verification:kernel_a22_idle_client_does_not_hold_entrance]

    A22 Required test 1, INV-A22-1: a first client sends a request, receives
    its answer and keeps its side of the connection open without sending
    anything; a second client then sends a request and receives its answer,
    and the first client finds its connection ended by the kernel after the
    one answer.
    """
    first = semantic_runtime.mcp_connection()
    first_answer = first.request("list_records", {"record_type": "slot"}, timeout_s=ANSWERED_WITHIN_S)
    assert list(first_answer.records.slots) == []

    # The first client keeps its side open and sends nothing. The kernel ends
    # the connection after the one answer, before any second client connects:
    # no later request is read from it, and it holds nothing of the entrance.
    assert first.ended_by_kernel(ENDED_WITHIN_S), (
        "the kernel kept the first client's connection open after its answer: "
        "the next request it reads may only come from that client (INV-A22-1)"
    )

    # A second client, while the first never closed its side, is read and
    # answered in its turn.
    second = semantic_runtime.mcp_connection()
    second_answer = second.request("list_records", {"record_type": "slot"}, timeout_s=ANSWERED_WITHIN_S)
    assert list(second_answer.records.slots) == []
    assert second.ended_by_kernel(ENDED_WITHIN_S)

# State 2 — Cabinet Kernel process and label rules

Draft of 2026-12-09. Rules for composing, activating and reading processes
(K-18) and for labelling and listing flows and function slots (K-19). A process
is read from the kernel's records and never executed; a label is text the
kernel compares and never interprets.

## Accepted decision A24 — a process is read from the runs, the same records giving the same answer

New (K-18, 2026-12-09). Receives from State 0 the owner's decisions of round-25
on alternatives (T12), order (T15) and versions (T17), and from State 1 the
subject as a value digest (T24, M33) and the store positions of a run (M19).

### Normative rules

1. Composing a process version is an agent's with the author right (A16 rule
   3). It is refused before anything is kept, the first failing in this order:
   the process's purpose as A01 rule 5 checks a flow's; no step; a `step_id`
   that is empty or repeats; a step with no flow; an `after` naming a `step_id`
   the version does not hold; a step naming a flow the kernel does not hold
   (State 0's unknown reference, A16 rule 1); steps that form a cycle over
   `after`, named by the smallest `step_id` on a cycle (A05 rule 2). Within a
   check, steps by `step_id` and flows by `flow_id`. Port names are not
   checked against any flow version: a step names a flow, not a version
   (M31). Composing equal content again returns the version already held and
   its first author (A01).
2. Activating a process version is the owner's alone; an agent's request is
   refused and nothing is kept (A16 rule 3). It is not proven. Activating the
   active version again returns its activation and records nothing; any other
   version records a ProcessActivation M32 that replaces the previous one at
   once; its instant comes from the kernel's one clock (A19).
3. A state read names a process and a subject by its value digest (M33). It is
   refused, before anything is read, the first failing in this order: the
   process is unknown; it has no active version; no StoredValue of that digest
   is held. It is read on the active version, within one request, from the
   store as it stands between two changes (A13 rule 1, A18): no change is seen
   in part.
4. A run R qualifies for a step S when all hold: R's flow is one of S's flows;
   R ended `succeeded`; the flow version R executed (M19, pinned at start, A12)
   has a flow input named S's `subject_port` and a flow output named S's
   `carrying_port`; and R's answer holds a value on that output, not a reason
   (A13 rule 7). R takes the subject in by the digest of its input value on
   `subject_port` and carries it on by the digest of its output value there.
   Which version is active now plays no part (T17). A run whose executed
   version lacks `subject_port` takes in the digests of all its flow input
   values, so a run of a version that renamed that port is still found.
5. R counts for a first step — one with an empty `after` — when it qualifies
   and takes in the subject's digest. R counts for any other step S when it
   qualifies for S and, for at least one step P in S's `after`, some run Q
   counting for P carries on the digest R takes in and Q's `ended_position`
   is below R's `started_position` (M19, K-17); a Q that ended with no
   `ended_position` precedes every R whose `started_position` is recorded,
   and an R with none follows no Q (M19). A run that started before
   every such Q ended does not count, even on an equal digest (T15). When
   counting runs of P carry on different digests, a run of S counts by
   matching any one of them; the kernel picks no winner (T12). A run may
   count for several steps.
6. Each step of the version takes exactly one state, the first that holds:
   1. `done`, when some run counts for it, with every counting run in store
      order;
   2. `not_reached`, when some step in its `after` is not `done`;
   3. `waiting` because a run waits, when a run of one of its flows rests
      `awaiting_approval` or `pending`, its executed version has both the
      step's ports, it took in on `subject_port` a digest rule 5 accepts, and
      it started after the predecessor run rule 5 names ended — every
      condition of rules 4–5 but its success and its produced output —, with
      each such run and its WaitingPoints (M20);
   4. `waiting` because a run executed an incompatible version, when a run of
      one of its flows ended `succeeded` on a version that lacks its
      `subject_port` or its `carrying_port`, took in a digest rule 5 accepts
      (rule 4 says which digests such a run takes in), and started as rule 5
      asks (T17), with each such run;
   5. `waiting` because no flow of the step has an active version;
   6. `waiting` because every active version of its flows lacks its
      `subject_port` or its `carrying_port`, with each such flow and version;
   7. `ready`, with each flow whose active version has both ports, that
      version and its activation's `highest_effect_class` (M18).
   A run that failed, was refused or was cancelled changes no step's state:
   the step stays where the other rules put it, and the kernel retries
   nothing.
7. Steps are answered by `step_id`, runs by store order. The answer gives the
   subject's digest and class (M33), runs by `run_id`, flows by `flow_id` and
   versions by id; it carries no value. An agent gets it as the owner does:
   it already sees every value of a run as a digest when the value is
   `personal_data` (A07 rule 4), and the answer adds none.
8. A state read records nothing, starts, schedules and retries no run, and
   grants nothing: a step runs only as a run of its flow does, under A06, A10
   and A12. The same records give the same answer.
9. Reading a process, by the owner or any agent, answers the Process M29,
   its active version M30 with its steps and the ProcessActivation M32 that
   made it active, or that none is active; an unknown process is refused as
   an unknown reference (A16 rule 1). Active is the version of the process's
   latest ProcessActivation in store order. Processes and process versions
   are listed as other records are (A16 rule 6), a version never activated
   included; that is how the owner finds what to activate. The answers carry
   no value, so an agent gets them as the owner does; reading records
   nothing.

### Formal invariants

```text
A24-1: compose(process_version) refused -> nothing_kept
A24-2: activate(process_version) by agent -> refused AND nothing_kept
A24-3: qualifies(R, S) <-> R.flow IN S.flows AND R.status = succeeded
       AND has_ports(R.flow_version, S.subject_port, S.carrying_port)
       AND produced(R, S.carrying_port)
A24-4: counts(R, S, d) <-> qualifies(R, S) AND (
         (S.after = {} AND digest(R.in) = d)
         OR exists P IN S.after, Q: counts(Q, P, d) AND digest(Q.out) = digest(R.in)
                                    AND precedes(Q, R))
       precedes(Q, R) <-> R.started_position != none AND
         (Q.ended_position = none OR Q.ended_position < R.started_position)
A24-5: state(records) = state(records)                (a function of the records)
A24-6: read_state -> no_record_written AND no_run_started
A24-7: active(process) = version named by the latest ProcessActivation of process,
       or none; read(process) -> no_record_written
```

### Required tests

1. A24-1: A process version with a cycle over `after` is refused naming its
   smallest step on the cycle, and one naming an unknown flow is refused as an
   unknown reference; nothing is kept for either. The owner's and a
   non-authoring agent's requests to compose a valid version are refused as
   `not_permitted` and keep nothing.
   [witness: verification:kernel_a24_compose_refusals_keep_nothing]
2. A24-2: An agent's request to activate a process version is refused and
   nothing is kept; the owner's activates it, and asking again records
   nothing.
   [witness: verification:kernel_a24_activation_owner_only_idempotent]
3. A24-4: Step B ran yesterday on `actions-42` and succeeded; step A, its
   predecessor, succeeded today carrying on `actions-42`. B is not `done`; a
   run of B started after A ended makes it `done`.
   [witness: verification:kernel_a24_successor_after_predecessor_ended]
4. A24-4: Two runs of a first step's two flows succeed on one subject and
   carry on different values; a run of the next step taking in either one
   makes that step `done`.
   [witness: verification:kernel_a24_any_predecessor_digest_counts]
5. A24-3: A step done by a run on version v1 stays `done` after v2 of its flow
   is activated. In a second history with no run on v1, a run on v2, whose
   subject port was renamed, does not count, and the step is `waiting`
   naming that run as one of an incompatible version.
   [witness: verification:kernel_a24_executed_version_decides]
6. A24-5, A24-6: Two reads of a subject with no change between them give equal
   answers; neither writes a record nor starts a run, and a step `ready` with
   a `draft-write` flow is still not run until a run is started.
   [witness: verification:kernel_a24_state_read_writes_nothing]
7. A24-3: A step whose only matching run rests `awaiting_approval` is `waiting` with
   that run and its WaitingPoint; after the owner refuses the effect, the step
   is `ready`.
   [witness: verification:kernel_a24_waiting_run_then_refused_effect]
8. A24-4, M19: A predecessor's run that ended before the kernel kept store
   positions, carrying on `actions-42`, makes a run of the next step started
   after the update count; a run of the next step that started before the
   update, with no `started_position`, does not count, whatever it took in.
   [witness: verification:kernel_a24_runs_before_store_positions]
9. A24-7: Two versions of a process are composed and none is activated. The
   owner and an agent both list the process and both versions with their
   steps, and reading the process answers that none is active. The owner
   activates the first version, then the second: each read answers the
   version activated last with its activation, and both versions stay
   listed. Versions listed by another process's name are not among them,
   reading an unknown process is an unknown reference, and no read or
   listing writes a record.
   [witness: verification:kernel_a24_processes_found_and_read]

### Consequence

The owner and an agent ask the kernel where a document stands and what can
run next, and get the same answer from the same records, while every step
still runs only as an ordinary, approved run.

## Accepted decision A25 — labels are text set whole, and a listing filters by one

New (K-19, 2026-12-09).

### Normative rules

1. Setting labels is the owner's or an agent's with the author right (A16 rule
   3). The request names a target — a flow or a slot, and which (M34) — and
   the whole new set. It is refused, the first failing in this order: the
   target is unknown (A16 rule 1); a label is empty; a label repeats. A label
   is any other text within `bounded_text_bytes_max` (A16 rule 4).
2. The set replaces the target's labels at once. A set equal to the current
   one, compared as sets of texts, records nothing and returns the current
   one; otherwise one LabelSet M34 is recorded, its instant from the kernel's
   one clock (A19). The empty set removes every label.
3. Labels are compared as text: equal exactly when their code points are
   equal (A05 rule 2), with no case folding and no normalization. The kernel
   gives them no meaning and checks no vocabulary.
4. Listing flows and listing slots are list operations of A16 rule 6, by the
   store position of each target's creation. With a label, a target is listed
   when its current labels hold it; without one, every target is. Each item
   gives its id, purpose and current labels, and the facts M02 and M12 name
   for a listed slot and flow: its active version or that none is active, its
   ports' names and cardinalities without value schemas, and for a flow its
   highest effect class.
5. Labels and listings carry no value, so A07 hides nothing in them.

### Formal invariants

```text
A25-1: set_labels(target, S) AND S = current(target) -> nothing_recorded
A25-2: current(target) = labels(last LabelSet(target)) OR {}
A25-3: label_equal(a, b) <-> codepoints(a) = codepoints(b)
A25-4: listed(target, label) <-> label IN current(target)
```

### Required tests

1. A25-1, A25-2: Setting `{"photo","video"}` on a flow records one LabelSet;
   setting `{"video","photo"}` records nothing; setting `{}` removes both.
   [witness: verification:kernel_a25_label_set_replaces_whole_set]
2. A25-3, A25-4: A flow labelled `Photo` is not listed by `photo`; a flow and a
   slot both named `resize` keep separate labels.
   [witness: verification:kernel_a25_labels_compared_by_code_point]
3. A25-2, A25-4: A label that repeats in the request, or is empty, is refused and nothing is
   recorded; a request from an agent without the author right is refused as
   `not_permitted`. A target never labelled is listed by no label and shows
   no labels.
   [witness: verification:kernel_a25_label_refusals_record_nothing]
4. A listed flow with no active version shows that none is active, the ports of
   its last version and its highest effect class.

### Consequence

An agent finds the flows and functions it needs by the owner's and its own
words, without the kernel deciding what those words mean.

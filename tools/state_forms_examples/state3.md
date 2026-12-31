# State 3 — Tool library module responsibilities

## `loans`

### Owns

- the rule that a tool has one holder (A1) and every change of M01.

### Knows

- the store it writes through.

### Hides

- how two simultaneous attempts are put in order.

### Must not own

- what the window shows.

### Candidate public capabilities

```text
lend_tool
return_tool
```

### Trace inputs

- A1

### Depth assessment

- kind: deep
- hidden mechanism: the ordering of attempts and the check of the current holder.

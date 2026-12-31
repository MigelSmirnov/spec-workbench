# State 4 — Tool library reviewed flows

## `flow:lend_tool`

### Trigger

The owner chooses a tool and a neighbour and lends it.

### Boundary

The window hands the choice to `module:loans`, which alone decides.

### Steps

1. `capability:loans.lend_tool` checks that the tool has no holder (A1) and records the loan.
2. The window shows the tool as lent.

### Outcomes

- One new loan, and the tool shown with its holder.

### Errors

- The tool is already lent: `module:loans` refuses and names the holder; nothing is recorded.

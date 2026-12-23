# State 5 — Tool library public module operations

## `public_op:loans.lend_tool`

### Owner

`module:loans`.

### Callers

`boundary:window`.

### Inputs

The tool and the neighbour's name.

### Outputs

The loan that was recorded.

### Observable effect

The tool has a holder.

### Enforces

A1 rules 1 and 2.

### Errors

The tool is already lent: a refusal that names the holder.

### State impact

One loan is added; a refusal changes nothing.

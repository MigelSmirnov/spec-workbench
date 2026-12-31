# State 1 — Tool library domain models

## Model M01 — Loan

### Meaning

One lending of one tool to one neighbour (R0-01). It carries the tool, the neighbour's name, the day it
was lent and, once returned, the day of the return. The owner creates it by lending and closes it by
taking the tool back; nobody else changes it.

### Identity

entity

### Identity evidence

- Substitution: two loans of the same tool to the same neighbour are different events.
- Continuity: the loan stays the same one when it is returned.
- Identified by: an identifier the product mints when the tool is lent.

### Source of truth

The owner's action in the window, on the one computer the product runs on (R0-03).

### Lifecycle candidate

lent → returned. A returned loan never changes.

### Persistence candidate

Durable: the history is kept (R0-02).

### Open questions

None.

# State 0 — Tool library: product frame

## Product statement

The owner of a workshop lends tools to neighbours and must know, at any moment, who holds what.

## Actors and trust boundaries

- **Owner**: the only user of the window; decides every loan.
- **Neighbour**: borrows; has no access to the product.
- The window talks to the service on the same computer; nothing accepts connections from outside it.

## Primary actions

Inputs and outputs stand in the action. A failure the owner has not decided names its open question.

| Action | Actor | Observable output | Failure |
|---|---|---|---|
| Lend a tool to a neighbour | Owner | The tool is shown as lent, with the neighbour and the day | The tool is already lent: nothing changes and the holder is shown |
| Take a tool back | Owner | The tool is shown as free; the loan stays in the history | The tool is not lent: nothing changes and that is said |

## Decisions

### R0-01 — a tool has one holder at a time

Lending a lent tool is refused; the owner takes it back first.

### R0-02 — stored: every loan, finished ones too

The tool, the neighbour's name and both days. A finished loan is never deleted by the product.

### R0-03 — constraint: one computer, no network

## Carried to later states

- State 2: a tool lent for more than 30 days is marked (the owner named the number early).

## Open questions

### OQ-01 — does the owner need a reminder of a tool that was not returned?

Without one the owner looks at the list; nothing else depends on the answer.

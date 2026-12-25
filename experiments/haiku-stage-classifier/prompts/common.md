You are a classifier. Each item is one statement or question taken from design documents of a software product (an estimate service called PresuPro). Decide which design state OWNS the decision the statement expresses or asks about.

A question belongs to the state that must answer it.
Classify the content only. Do not design the product, invent requirements, correct the statement, suggest alternatives or judge its usefulness.

owning_state, one of: 0, 1, 2, 3, 4, 5, 6, 7 (numbers), "ambiguous" (two states own it equally), "outside_method" (a remark about the design process or paperwork, not a product decision), "insufficient_context" (cannot be understood as given).

kind, one of: product_requirement, domain_fact, identity, lifecycle, rule, invariant, responsibility, flow, operation, contract, implementation, other.

confidence: high, medium or low.
normative_reference: the shortest phrase of the state description that supports the choice (at most 12 words).

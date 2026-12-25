
## State 1 card authoring

When the project's PROJECT_INDEX entry declares `state1_format: cards`,
the authoring response carries `model_cards`. Work in the editable checkout.
For a new model use `python tools/design_model_cards.py create CASE M01 > draft.json`.
For edits use `revise CASE M01` instead. Use a fresh draft path outside CASE.
Keep its base, question list and operation intact. Fill the model name and
all 18 answers. S1-09 takes value, entity or UNRESOLVED. For the latter give a
BLOCK: question in S1-18. Explain inapplicable checks. S1-05, S1-06 and S1-11
are design checks kept on the card. Only entities need an identity source
rendered from S1-10. Do not copy prompts or invent business rules to fill gaps.

For existing 01_models.md, `migrate CASE` opens a blank batch for all current
IDs. Review the old text including its preamble, preserve the original in Git,
and transfer supported facts into answers before submission. No automatic
approval of legacy prose. Preview a migration in a disposable copy first.

Run `python tools/design_model_cards.py submit CASE draft.json`. Review the diff
and commit 01_model_cards.json with generated 01_models.md. Use `verify CASE`
to compare them. After reviewing any manual drift, `render CASE` replaces
the Markdown from cards. Run State 1 lint on the result. Unresolved identity
still blocks progression. Verification checks completeness and exact rendering,
not whether a claim follows from a requirement.

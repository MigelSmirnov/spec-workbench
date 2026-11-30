# Registry — the owner page from declared templates (2026-11-30)

The owner decided on 2026-11-30 to stop generating the owner page by model.
Every Route B drew it differently, and twice in one day a regeneration broke
a form OTK did not see:

- release f80dfa4d wrote `stated_version` and `confirmation_value` empty, and
  every correction and confirmation was refused. The cause was in the spec,
  fixed by 22790462.
- release aa2dc29d minted a request id for `create_project` alone, so
  `record_customer`, `add_room` and `publish_pointer` were refused as missing
  it. The cause was generation: the note asks for every form.

The semantic tests submit their own requests, never the page's forms, so
neither defect failed a check. Both releases are promoted only to keep the
lineage (323314a2, 63685391); neither is for the owner.

## Decisions (owner, 2026-11-30)

1. **The page is rendered by `owner_pages`**, emitted by the Factory's
   `python_html_pages_v1` from `rules.html_pages_backend`
   (`70_html_pages_closure.json`). `_render_owner_page` keeps the HTTP
   response (headers, cookie, status) and asks `owner_pages` for the body.
2. **The templates write each form's fields themselves.** A field's name, its
   value from the answer's path (`card.revision`, `card.object_facts.address`),
   a hidden field for what the page gives, and the request id from the
   `mint_identity` port. The layout follows the approved mockup
   <https://claude.ai/artifact/AmaE52zS7GqTqJVUF5T3qT>: project list with
   the new-project form, project card, Customer card, erasure confirmation.
   Every other owner answer kind follows the same style. The page text is
   Russian only.
3. **`OWNER_ACTION_FIELDS` is the reference; `owner_form_fields` leaves the
   design** (a542ff42). The owner first chose to keep the module as the
   test's reference. But State 5 admits no public operation without a
   caller module, and SPEC_STANDARD §15.3.1 gives data that no module reads
   only two homes: a data-provider constant, or a `rules` policy a Factory
   gate reads. So the table stays, and the module, its contract and
   `70_field_projection_closure.json` go. A test renders every template on
   every answer kind and checks two things: each form's field names are
   exactly the table's rows for its action, and `owner_form_values` reads
   the form back into the values it was rendered to carry. This is the
   check that was missing.
4. **Label tables only for values of closed vocabularies**: project status,
   object kind, Customer kind, language, refusal code and kind, audit action,
   pointer status, service name, principal kind, mapping field, import
   defect. One row model, `PageLabel {key, text}`. Field labels and button
   texts are template text.
5. Customer names beside projects, the Customer pick and the "project for
   this Customer" link need answers to carry more (State 5). That comes
   after the page works.

## Tools this needs (open PRs, the owner merges)

- spec-workbench #230: the data room reads `field_projection` v2.
- spec-workbench #231: `html_pages_backend` is a standard backend; the
  projector places its module and derives its imports from label tables and
  ports.
- code-factory #290: `{% for position, name in expr %}` binds an item's
  position from zero; the import forms name `import_choices.picks.0.…`.

After they merge: merge `origin/main` into `agent/registry` (spec-workbench)
and into `registry-line` (code-factory), then run the steps below.

## Order of work

1. State 1: M36 `PageLabel`; data provider: the label tables (data room
   `create` / `add_rows`, preview, apply).
2. State 3: module `owner_pages` (owns the page body's layout; knows models,
   data_provider, model_fields for `model_items`, random_values for
   `mint_identity`); `owner_interface` knows `owner_pages`. State 4 flows
   name it where they name the owner page. State 5:
   `public_op:owner_pages.render_owner_page`. State 6: its contract
   `(request: OwnerRequest, answer: OperationAnswer, csrf_value: str | None) -> str`
   and `70_html_pages_closure.json`.
3. State 7: `_render_owner_page`'s notes about controls, fields and forms
   are replaced by one note: the body is what `render_owner_page` answers.
   The security note keeps headers and the cookie.
4. The template test (decision 3) as a semantic test; also the walk through
   the page's forms that the TEST_EVIDENCE note already describes, which
   the current test does not do.
5. Rounds on every changed state, imports, Stage 8.1, export, Route B, and
   the browser walk of the 2026-11-30 handoff (step 8).

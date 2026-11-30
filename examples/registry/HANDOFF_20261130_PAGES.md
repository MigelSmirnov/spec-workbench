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

6. **Security headers on every response** (owner, 2026-11-30 — all four,
   though Registry is used locally, since it holds customers' personal
   data). A19 rule 2: each owner page, refusal, sign-in page and service
   answer carries `RESPONSE_SECURITY_HEADERS` (`Cache-Control: no-store`,
   `Referrer-Policy: no-referrer`, `X-Frame-Options: DENY`,
   `X-Content-Type-Options: nosniff`); `OWNER_CONTENT_SECURITY_POLICY` is
   `script-src 'none'; frame-ancestors 'none'`. Registry serves no static
   resource, so nothing is exempt. No-store is guaranteed sent; what a
   browser keeps otherwise (back-forward cache) is the browser's. A19-4,
   Required test 10, witness `registry_a19_responses_carry_security_headers`.
   So that no response escapes the headers, the listener writes none of its
   own: malformed framing (RFC 9112 §6) and a surface raising on a wiring
   fault both close the connection with no response, the latter with one
   value-free line on standard error.
7. **The import mapping is asked for by POST** (R0-29, A16 rule 1): its
   values never appear in a URL.

## State on 2026-11-30, end of day

The case is ready to export: States 1-7 closed by their rounds, Stage 8.1
recorded (706d5fdf), Stage 9 admission passes every check but FA007 (the
update itself) against a Factory with #290 and #291. What changed beyond
the decisions above:

- `OWNER_ACTION_FIELDS` and its neighbours are not a test's reference but
  the html_pages emitter's: IR schema version 2 (`forms`) holds every form
  and link of the templates against `OWNER_ACTIONS`, `OWNER_ACTION_FIELDS`,
  `OWNER_ACTION_CONTROLS`, `CONFIRMED_OWNER_ACTIONS` and
  `OWNER_NAVIGATION_ACTIONS` at emission (owner: the check belongs to the
  emitter, not to a Registry gate). A test note could not name them: State 7
  refused it, as owner_interface never imports them.
- M31 and `PROJECT_STATUS_CONFIRMATIONS` were retired (owner): only the
  generated page read them.
- `_read_form_path` and `_write_form_path` were removed with the page code
  that called them.
- The templates' source is `experiments/registry/owner_pages/templates.py`;
  write the closure from it, never edit the JSON by hand. `check.py`
  renders all 30 answer kinds on a stand.
- The workbench projector does not retire a module, model or rule; those
  entries were removed from `global_spec.json` by hand (a tool gap).

## Release of 2026-11-30 (end of day)

Route B ran on accepted spec 0398d843 (spec-workbench agent/registry
6d58792f). Verification 20261130_234202 PASS (117 checks, 0 failed),
OTK audit ok, lineage equivalence proven; promoted in code-factory
`agent/registry` cf3f664c. A19 tests 8-10 (labels, totality, security
headers) and the walk through the page's own forms passed in that run.

On the way:

- merged: spec-workbench #230, #231, #232; code-factory #290, #291, #292,
  #293. GitHub CI did not start (the account's payments), so each was
  checked by its suites run locally against main: the failures are the
  same on both (41).
- #292: Route B's planner had taken a retired module (owner_form_fields)
  for an unknown changed one.
- the first export left test_owner_pages.py behind; it is now declared in
  71_semantic_test_export.json (decision A19).
- verification run 20261130_230932 blocked on three test defects, not on
  the product; #232 and #293 fixed them, and labels may be changed on a
  test release (`configure_release(PROJECT_STATUS_LABELS=…)`).

## Next, in this order

1. Walk the release in a browser (handoff of 2026-11-30, step 8): every
   owner action from the pages, and the four security headers in the
   browser's own view of a response.
2. Bring the release to the home server: `platform/home_server/release.py
   build`, then `install.py` as `cabinet` (not done).
3. Then the State 5 work on answers: Customer names beside projects, the
   Customer pick, a "project for this Customer" link.

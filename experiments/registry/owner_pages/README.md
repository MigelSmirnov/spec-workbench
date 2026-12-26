# The owner page's templates

`templates.py` is the source of `examples/registry/70_html_pages_closure.json`'s
`backend_ir`: the templates are written here as Python strings, with the
option and alias helpers they use, and written into the closure as JSON.

A change made in the closure first, as State 6's revisions are, is carried
here too: `templates.BACKEND_IR == closure["backend_ir"]` must hold, or the
next build from here would undo it (2026-12-26: it lacked the five fiscal
fields).

`stand.py` emits `owner_pages` (and `data_provider`) from the case's
specification with a Code Factory checkout that has `python_html_pages_v1`
and `{% for position, name in … %}` (code-factory #290), beside the app of
the latest promoted release; `check.py` renders every owner answer kind on
it and checks each form against `OWNER_ACTIONS` and `OWNER_ACTION_FIELDS`:
its path and method, its fields equal to the action's rows, the CSRF field
on every change and on no read. It is the core of the template test the
`_render_owner_page` TEST_EVIDENCE note describes; that test belongs in
`tests/semantic/`.

The paths at the top of `stand.py` name the local checkouts of 2026-11-30.

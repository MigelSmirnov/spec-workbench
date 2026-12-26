# State 5 — Registry public module operations: actions and surfaces

## Status

Draft of 2026-11-01. The operations of `operations`, which runs every action,
of the two surfaces `service_api` and `owner_interface`, and of
`instance_lifecycle`, which starts the instance. Every one follows
`50_public_apis_0_conventions.md`.

## `public_op:operations.perform_service_operation`

### Owner

`module:operations`. Run one service operation: stages (1) and (2), the one
transaction, the record's module, the answer's class (A04 rules 4, 6; A09).

### Callers

`module:service_api`.

### Inputs

The presented token; the operation, one of A09 rule 2's; its inputs, or
that they are not of the wire format; for Kernel, the agent session the
request's envelope names beside the token, never among the operation's
inputs (R0-53).

### Outputs

The operation's answer — `validate`, `context`, the project card, the
project list, rooms, pointers, the latest pointer, the billing read, the
session's access, the agent projection, a written room or pointer, a
registered or ended session, a pending request — or a refusal of the closed
set.

### Observable effect

For an accepted change, the change, committed in one transaction; nothing
for a read or a refusal. A service operation writes no audit entry (M09).

### Enforces

Stage (1): `service_access.identify_service` and
`service_access.service_may_call`. Stage (2), for Kernel: the registration
checked for the token only (A10 rule 1); every other call through
`agent_sessions.check_agent_call`, a withdrawal's pointer resolved first by
`artifact_pointers.project_of_pointer` — an unknown pointer answered
`not_found` (`agent_call_refused`) without the session's check, the same
answer as any refusal of it (A08 rule 7, A10 rule 3). Every Kernel call runs
in a write transaction (A10 rule 6); every other read in
`store.read_in_transaction`, every change in `store.run_in_transaction`,
each given as its open store the one `store.opened_store` gives (each of the
three declared in `module_internal["operations"]["store"]`), with the
instant of
`clock.recorded_now`. The agent projection joins
`projects.read_agent_view` with `artifact_pointers.published_pointers`. An
answer's class is `personal_data` when one of the fields the imported
`PERSONAL_DATA_FIELDS` constant lists holds a value in it, nested views
included, and `business_confidential` otherwise, never `open` (owner,
2026-11-17); an answer above `service_access.highest_class_of_service` is
refused whole (A09 rule 4). No stage is re-ordered and no check added after stage (2).

### Errors

`unauthenticated`, `not_permitted` (`outside_service_rights`,
`answer_above_class`), `not_found` (`agent_call_refused`, and stage (3)'s),
and the record's module's refusals unchanged; `internal_error`.

### State impact

One transaction per call.

## `public_op:operations.perform_owner_operation`

### Owner

`module:operations`. Run one owner request: sign-in and sign-out, the
confirmation step, the upload and the mapping, and every owner action in
its one transaction with its entry and confirmation id (A04, A13, A14, A16).

### Callers

`module:owner_interface`.

### Inputs

The session identity from the cookie; the CSRF value; the request — which
action or page, its target, its stated revision or access version, its
values, a confirmation value; for sign-in the credential; for an upload the
file part's declared length, which `upload_framing.read_upload_head`
derived, or none, and the file part as an unread stream that ends where the
part ends, which `owner_interface` hands on without reading and this
operation passes, unread, to `migration_import.read_import_mapping`, which
alone consumes it within the request.

### Outputs

The answer the page renders — a card, a list, a mapping, a confirmation
step, an accepted change, the newest backup from
`backups.newest_backup_instant` in the backup location
`configuration.give_backup_location` gives — its instant, that there is
none, or that the location could not be listed, each answered and rendered
as itself, never as another (A18 rule 1) — or a refusal of the closed set.

### Observable effect

For an accepted change: the change and, when the action changed state and
M09 lists it, its audit entry with, for a confirmed action, its
confirmation id, all in one transaction; for a
session's runtime change, that change; nothing for a read or a refusal
beyond what A13 says a refused request does to its session.

### Enforces

Stage (1) through `owner_sessions.admit_owner_request` — the import lock
first for a request that reads or changes an uploaded file — and, where one
is asked, `owner_sessions.take_confirmation`; sign-in alone through
`owner_sessions.sign_in_owner`. The transaction through
`store.run_in_transaction`, on the store `store.opened_store` gives, with one
instant and today from `clock`. The
compositions: an erasure with `agent_sessions.drop_project_from_sessions`
and, deleting whole, `artifact_pointers.delete_pointers_of_project`; a grant
through a request with `projects.validate_project_reference`; the import
through `migration_import`, closed by `record_migration_closure`, then
`owner_sessions.drop_uploaded_files`. The import's confirmation binds the
upload's number and digest with the picks: when the step is shown, those of
the upload `owner_sessions.read_uploaded_file` gives under the import lock,
which the step's form then carries; when it is submitted, those the form
carried, which `migration_import.confirm_import` checks against the kept
upload — so a step whose file a later upload replaced passes the
confirmation and is refused `file_not_kept`, and one whose import another
session accepted is refused `import_closed` (A13 rule 6, A16 rules 2, 8;
owner, 2026-11-24). The entry through
`audit_log.append_audit_entry` only when the action changed state and M09
lists it — the row of the imported `OWNER_AUDIT_ACTIONS` constant for the
action, with a customer mark's transition or a project erasure's kind, and
for an answer to an access request only when it granted a project (M09;
owner, 2026-11-24) — and for an erasure of old entries after
`audit_log.erase_audit_entries_before` whatever it removed (A15 rules 4, 6);
the confirmation id from `random_values.mint_identity` only then (A14 rule
5). No owner answer is refused for its class.

### Errors

Every code of the closed set, from the module that decided it. A request
that names no owner action — `owner_interface` handed it on with no action,
having matched no route — is checked at stage (1) as a read and then
refused `invalid_request` (`outside_closed_list`) at stage (4) (owner,
2026-11-24). The owner holds no rights row, so a route that names no action
is a value outside the closed list. This is unlike the service API: there an
operation no row names is outside the service's rights (A09 rule 1) and is
refused `not_permitted` (`outside_service_rights`) at stage (1).

### State impact

One transaction per change; runtime state of the session.

## `public_op:service_api.serve_service_request`

### Owner

`module:service_api`. The service API's transport for the four services
(R0-27, R0-28).

### Callers

`boundary:service_client`, `module:instance_lifecycle`.

### Inputs

One HTTP request on the service API's listener: the token, the operation
and, for Kernel, the agent session in the header the imported
`SERVICE_AGENT_SESSION_HEADER` constant names, apart from the operation's
inputs; the inputs in the wire format States 5 and 6
declare. Kernel fills the session from its own run context and never from a
value the agent's flow supplies (R0-53); Registry relies on it as it relies
on Kernel naming the session.

### Outputs

One response in that wire format, v1's (owner, 2026-11-17): the answer, or
the refusal's code, stage and kinds. An answer is written as its fields with
no `answer_kind` or `view_kind` on the wire; `validate` and `context` are
their v1 bodies, field for field (R0-04). Instants are ISO 8601 text in UTC
ending in `Z`, dates ISO 8601 dates, decimals JSON strings in the stored form
(`"45.00"`). The HTTP status is the imported `SERVICE_ANSWER_STATUS` for an
answer and, for a refusal, its code's in the imported
`REFUSAL_HTTP_STATUSES` — v1's: `not_found` 404, `internal_error` 500, every
other code 422. Every answer, accepted or refused, carries each header field
of the imported `RESPONSE_SECURITY_HEADERS` constant exactly once with its declared value (A19 rule 2).
Every failure the design names is answered by it — a request's as its
refusal, a store's as `internal_error` (A04 rule 4); any other exception
is a wiring fault of the release, which this operation does not catch: it
raises, and the listener closes the connection with no response written
(`instance_lifecycle`). So this output is owed for every request but one
met by such a fault.

### Observable effect

None of its own.

### Enforces

Nothing is reachable without a token; every request goes to
`operations.perform_service_operation`; it checks nothing and holds no rule
(State 3). Not served in an owner-only start (A17 rule 1).

### Errors

None of its own: it refuses nothing. An operation name that is not one of
A09 rule 2's reaches `operations`, which refuses it at stage (1) as outside
the service's rights (`not_permitted`, `outside_service_rights`), whatever
token it carries once the token is valid; inputs that are not of the wire
format — a body that cannot be read as it, a field it does not declare, a
value of another shape than its field's — are answered stage (1) first and
then `invalid_request` (`outside_closed_list`) at stage (4). A declared
field left out is not a wire-format failure: it reaches the operation as
absent, and its module answers it (`missing_value`, A02). Every refusal is
`operations`'.

### State impact

None of its own.

## `public_op:owner_pages.render_owner_page`

### Owner

`module:owner_pages`. The body of the owner's pages, rendered from declared
templates (R0-29, A19; owner, 2026-11-30).

### Callers

`module:owner_interface`.

### Inputs

The owner's request a page answers, the answer an operation gave it — a
refusal among them — and the page's CSRF value, which `owner_sessions`
gives for the page's session, or none for a page made without one or whose
session ended while the request was carried out (OR-09).

### Outputs

The text of one HTML page: for each kind of owner answer its own page, the
controls of the actions the owner can take from it and every form's
fields, written by the templates; for a refusal the refusal, and the
sign-in form when its code is the UNAUTHENTICATED member of
`= models.RefusalCode`. Every page offers the navigation of the owner
interface but the sign-in page and the signed-out page. The page is
emitted from declared templates, which write every form's field names,
every action's method and path, the target's parameter and the CSRF
field's name as their own text (owner, 2026-11-30): a form's fields are
exactly the owner action fields of its action (M35), at every position a
tuple of its values holds, each named as its owner form field reads it back
(M29), so `owner_form_values` reads the form into the values it was
rendered to carry; an action is addressed by its route (M27). That the
templates' texts are these is checked against the release's tables by
the Factory's checks of the release, not by this operation. A value of a labelled
vocabulary is shown by its label, the text of its row in one of the
imported constants `PROJECT_STATUS_LABELS`, `OBJECT_KIND_LABELS`, `CUSTOMER_KIND_LABELS`, `CUSTOMER_LANGUAGE_LABELS`, `PROJECT_ERASURE_LABELS`, `CUSTOMER_TRANSITION_LABELS`, `CONFIRMED_ACTION_LABELS`, `POINTER_STATUS_LABELS`, `SERVICE_NAME_LABELS`, `PRINCIPAL_KIND_LABELS`, `RECORD_KIND_LABELS`, `MAPPING_FIELD_LABELS`, `REFUSAL_CODE_LABELS`, `AUDIT_ACTION_LABELS`, `IMPORT_DEFECT_LABELS` and `REFUSAL_KIND_LABELS`, and sent by a form as the value itself (A19
rules 1 and 5). A project's status is shown by its label both in its badge's
content and in the badge's title attribute, the one place a label stands
in an attribute. Its words are Russian (owner, 2026-11-30).
A time is shown in the time zone `Europe/Madrid`, to the minute. The form of
a date, the form of a time and the time zone are the three values of
`formats` in `70_html_pages_closure.json`, whose owner is `owner_pages`, and
not constants of `data_provider` (OR-09).

### Observable effect

None.

### Enforces

Every value written as text escaped for its place, no element or attribute
made from it, and no script in the page (A19 rules 1, 2). A create form
carries a request id from `random_values.mint_identity` made when it is
rendered (A01 rule 1). Every form of an action whose route (M27) is
a change carries the CSRF value it is given in the CSRF field, and every
other form, a read's GET form
and the sign-in form among them, none (A13 rules 4, 5, 7). When it is given
none because the session ended while the request was carried out, the page is
rendered whole all the same: no form is left out, and the CSRF field of each
form of a change is empty (OR-09). Every form states
the version of what it acts on — a project's or a Customer's revision, an
agent session's access version, a confirmation step's shown version — and
a confirmation step's form its confirmation value (A04, A12 rule 3, A13
rule 6). No personal value or secret in a URL (R0-29). The newest backup's
instant on its page (A18 rule 1).

### Errors

None: every answer has its page. A value that is no member of its
vocabulary, or a label table without its row, cannot be rendered and fails
the call as a fault of the release (A19 rule 5).

### State impact

Touches no record, no clock and no setting. It is not pure: rendering a
create form takes a request id from `random_values.mint_identity`, which
reads Registry's random source, so two renderings of one create page carry
two request ids.

## `public_op:owner_interface.serve_owner_request`

### Owner

`module:owner_interface`. The owner interface: server-rendered, script-free
forms over the owner's operations (R0-29, A19).

### Callers

`boundary:owner_browser`, `module:instance_lifecycle`.

### Inputs

One HTTP request from the owner's browser: the session cookie, the form's
fields with their CSRF value, a confirmation value where the step carries
one, the revision or access version the rendered card carried; for an
upload, a multipart body whose first part is the CSRF field and whose second
is the file (owner, 2026-11-17). `upload_framing.read_upload_head` reads
the body's head alone and answers the CSRF value and the file part's
declared length; `owner_interface` hands that length and the file part, as
an unread stream that ends where the part ends, to
`operations.perform_owner_operation`, without reading or buffering it. A
head of another form gives no CSRF value, and the upload is refused at stage
(1) before any byte of the file is read. An upload arrives, for the session
check, once its head has been read (A13 rule 2). The body reaches
`owner_interface` as a stream that ends where HTTP's framing ends it — after
its `Content-Length` bytes, or at a chunked body's last chunk
(`instance_lifecycle`'s listener). A19 rule 4's counting applies to the
bytes of the file part the stream gives, and comes first: once the file part
has given more than the limit, the answer is `file_too_large`, whatever
follows. Only a file whose bytes end, within the limit, before its closing
delimiter is refused as `file_unreadable` (A19 rule 4 and Required test 4,
restated 2026-11-24).
The import's mapping is asked for by a POST whose picks, names, aliases and
Customer values are in its `application/x-www-form-urlencoded` body, never
in its URL (A16 rule 1, R0-29): its `OWNER_ACTIONS` row is not a change, so
the request carries no CSRF value, and it touches the uploaded file the
session keeps.
The action is the row of the imported `OWNER_ACTIONS` constant whose method
and path are the request's, and that row says whether the request is a
change, whether it touches an uploaded file — the confirmation step
touching one only when the action it confirms is the import — and whether it
is the sign-out (OR-07); the target is
the query parameter the imported `OWNER_TARGET_PARAMETER` constant names;
the CSRF value is the form field the imported `OWNER_CSRF_FIELD` constant
names; it passes the other ordinary form fields to `owner_form_values` to
decode according to the release's field definitions (owner, 2026-11-29); the session is the cookie the imported `OWNER_SESSION_COOKIE_NAME`
constant names (owner, 2026-11-24). A request whose body, upload head or
form cannot be read is handed on with no values, no CSRF value and no
credential, nothing partly read kept: it is admitted or refused by the
ordinary checks, a change refused at stage (1) for its missing CSRF value,
a sign-in as a missing credential (owner, 2026-11-24; option (a) of the
question State 4 round-51 and round-55 T3 carried to State 7).

### Outputs

Every owner response, including the sign-in page and every refusal, carries
exactly one field named `Content-Type` under case-insensitive HTTP field-name
matching, with the value `text/html; charset=utf-8`. Its body is the HTML page that
`owner_pages.render_owner_page` renders for the
request, the answer or refusal and the session's CSRF value, under a
content security policy forbidding any script and any frame around the
page, with each header field of the imported `RESPONSE_SECURITY_HEADERS`
constant exactly once with its declared value (A19 rule 2) — the sign-in page for a request without a valid
session.
Every failure the design names is answered by it — a request's as its
refusal, a store's as `internal_error` (A04 rule 4); any other exception
is a wiring fault of the release, which this operation does not catch: it
raises, and the listener closes the connection with no response written
(`instance_lifecycle`). So this output is owed for every request but one
met by such a fault.
Its HTTP status is the imported `SERVICE_ANSWER_STATUS` constant for an
answer and, for a refusal, its code's row of the imported
`REFUSAL_HTTP_STATUSES` constant, as the service API's (owner, 2026-11-24).
What the page holds is `owner_pages.render_owner_page`'s.

### Observable effect

On sign-in, the session cookie set: not readable by scripts, only to
the owner interface's own host name (A13 rule 1, 2026-11-25), always
HTTPS-only (A13 rule 1; owner, 2026-11-17), and never sent with a request another site started (`SameSite=Strict`; owner,
2026-11-24). Registry never expires or deletes the cookie: an ended session's
cookie is refused at the session check and replaced by the next sign-in, so
no answer, however late it arrives, can remove a newer session's cookie.
Two sign-ins of one browser whose answers cross make two valid sessions;
the browser keeps the cookie it received last, and the other session,
carried by no cookie, ends by its limits (A13 rule 2).
After an upload's answer, whatever it was — accepted, or refused before any
or after some bytes were read — the unread remainder of the body is
discarded without being read into anything and the connection its listener
accepted is closed by the listener's staged close (State 6, "The
listeners"); a connection that carried an upload is never reused. A proxy or TLS terminator in front of Registry is the host's
(Explicit exclusions).

### Enforces

The page's body is the one `owner_pages.render_owner_page` renders, given
the CSRF value `owner_sessions.give_session_csrf` gives for the page's
session (A13 rule 5), so the page's forms, request ids, stated versions and
labels are its (A01, A04, A12, A13, A19 rules 1 and 5); this operation adds
the content security policy, the header fields of
`RESPONSE_SECURITY_HEADERS` (A19 rule 2) and the session cookie (A13 rules
1, 7). The owner gives from the page every value the owner operations take
from the owner (A03 rule 1, A16 rule 1, R0-84, A15). Every check is
`operations`'.

### Errors

Renders every refusal of the closed set. Refuses nothing itself: a request
it cannot read is answered by `operations` as any other, never by a closed
connection instead of an answer (owner, 2026-11-24).

### State impact

None of its own.

## `public_op:instance_lifecycle.start_instance`

### Owner

`module:instance_lifecycle`. Start Registry in A17's order and keep it
running (A17 rule 2, A13 rule 2, A18 rule 1).

### Callers

`boundary:host_process`.

### Inputs

None; the host starts the process.

### Outputs

A running instance, or a stopped start with one diagnostic naming the first
failed item and never its value.

### Observable effect

In order: `configuration.load_configuration`;
`backups.probe_backup_location`; `store.open_store`; the owner interface's
listener and then, unless the start is owner-only, the service API's, each
at its address in the loaded configuration (A17 rule 1); then the surfaces answer; then two
passes: `owner_sessions.end_expired_sessions` every imported
`SESSION_PASS_SECONDS` and, except in an owner-only start,
`backups.run_daily_backup_if_due` every imported `BACKUP_LOOK_SECONDS`, each
from the start as Conventions, "Passes", says.

### Enforces

Nothing is served until every check passed; a listener that cannot be
opened closes the one already opened and has `store.discard_new_store`
remove a store this start made new (A17 rule 2); a restart ends every owner
session (A13 rule 2). It decides no check.

### Errors

The diagnostic of the first failed step; the start stops.

### State impact

Opens the store and the listeners; starts the passes.

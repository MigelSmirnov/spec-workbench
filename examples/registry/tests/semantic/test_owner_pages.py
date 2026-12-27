"""Witness tests of the owner's pages, rendered from declared templates (owner, 2026-11-30).

The owner reaches Registry only through the pages: every change is made by
sending a form the page holds, and the owner writes nothing into a form but
values in the fields it offers. These tests do exactly that and nothing
else — no request is built here, every one is a page's form or link — so a
page whose form lacks a field, holds a wrong value or posts to the wrong
place fails here, as it fails the owner. The one exception is the last two
tests: they send a page's form with one empty field left out, or changed,
because every form writes every field of its action and so no page leaves
one out by itself (OR-09). (On 2026-11-30 two generated pages
passed every test that built its own requests: one sent every correction
with no stated version, the next sent three create forms with no request
id.)

``test_labels_shown_escaped`` witnesses A19 Required test 8; the walk is
the evidence ``_render_owner_page``'s [TEST_EVIDENCE] note asks for.

The Factory project ``registry`` supplies the ``semantic_runtime`` fixture
(``RUNTIME_SURFACE.md``). Surface used here: ``owner_http(method, path,
query=None, form=None, cookie=..., raw_body=None, content_type=None)`` ->
``(status, html, headers)``; ``sign_in()``; ``stop()``, ``start()``,
``configure_release(**constants)``; ``export_file(projects=..., rooms=...,
pointers=...)``; ``service("cabinet_kernel", ...)`` with
``register_agent_session``, ``request_project_access`` and
``read_session_access``, for the agent's side of an access request.
"""

import uuid
from html.parser import HTMLParser
from urllib.parse import parse_qsl, urlsplit

# Rows of the release's label tables (70_data_provider_closure.json, M36).
STATUS_ACTIVE = "Активный"
OBJECT_KIND_APARTMENT = "Квартира"
CUSTOMER_KIND_PERSON = "Частное лицо"
CUSTOMER_LANGUAGE_ES = "Испанский"
REFUSAL_NOT_FOUND = "Не найдено"
REFUSAL_UNKNOWN_PROJECT = "проект не найден"
AUDIT_PROJECT_CREATED = "Проект создан"
ERASURE_ANONYMISE = "Обезличить"
ERASURE_DELETE_WHOLE = "Удалить полностью"
STATUS_ARCHIVED = "В архиве"
POINTER_PUBLISHED = "Опубликована"
POINTER_SUPERSEDED = "Заменена"
SERVICE_PRESUPRO = "PresuPro"
REFUSAL_BOUND_ELSEWHERE = "подтверждение относится к другому действию"

KERNEL = "cabinet_kernel"  # State 6 ServiceName
ALIAS_FIELD = "import_choices.picks.0.alias"  # OWNER_FORM_FIELDS, at position 0

HOSTILE = "<zq zq='1'>&\"</zq>"
HOSTILE_TAG = "zq"
# The five fiscal fields a Customer's forms offer (OWNER_FORM_FIELDS, OR-01),
# as recorded and as corrected, the province emptied: invented values.
CUSTOMER_FISCAL = {
    "customer.fiscal_address": "Calle Inventada 12, 3B",
    "customer.fiscal_postal_code": "03999",
    "customer.fiscal_city": "Villaprueba",
    "customer.fiscal_province": "Provincia Ficticia",
    "customer.fiscal_country": "País Imaginario",
}
CUSTOMER_FISCAL_CORRECTED = {
    "customer.fiscal_address": "Avenida Supuesta 7",
    "customer.fiscal_postal_code": "04998",
    "customer.fiscal_city": "Puebloensayo",
    "customer.fiscal_province": "",
    "customer.fiscal_country": "País Supuesto",
}
TODAY = "2026-01-05"  # the fixture's wall clock (RUNTIME_SURFACE.md, "Time")


class _Page(HTMLParser):
    """A page as a browser without script reads it: its forms, links, text and elements."""

    def __init__(self, html):
        super().__init__(convert_charrefs=True)
        self.forms, self.links, self.texts, self.elements = [], [], [], []
        self.own_links = []  # the links outside the navigation every page offers
        self.fieldsets = []  # each with its fields' values, its text and its list items' texts
        self._form = self._select = self._option = self._fieldset = None
        self._in_nav = False
        self.feed(html)
        self.close()

    def handle_starttag(self, tag, attrs):
        a = {key: value if value is not None else "" for key, value in attrs}
        self.elements.append((tag, a))
        if tag == "nav":
            self._in_nav = True
        elif tag == "fieldset":
            self._fieldset = {"values": {}, "text": "", "items": []}
            self.fieldsets.append(self._fieldset)
        elif tag == "li" and self._fieldset is not None:
            self._fieldset["items"].append("")
        elif tag == "input" and self._fieldset is not None and a.get("name"):
            self._fieldset["values"][a["name"]] = a.get("value", "")
        elif tag == "a" and a.get("href") and not self._in_nav:
            self.own_links.append(a["href"])
        if tag == "form":
            self._form = {"method": (a.get("method") or "get").upper(), "action": a.get("action", ""),
                          "enctype": a.get("enctype", ""), "fields": []}
            self.forms.append(self._form)
        elif tag == "input" and self._form is not None and a.get("name"):
            self._form["fields"].append({"name": a["name"], "type": a.get("type", "text").lower(),
                                         "value": a.get("value", ""), "checked": "checked" in a})
        elif tag == "select" and self._form is not None and a.get("name"):
            self._select = {"name": a["name"], "type": "select", "value": None, "options": []}
            self._form["fields"].append(self._select)
        elif tag == "option" and self._select is not None:
            self._option = {"value": a.get("value"), "selected": "selected" in a, "text": ""}
        elif tag == "a" and a.get("href"):
            self.links.append(a["href"])

    def handle_data(self, data):
        if self._option is not None:
            self._option["text"] += data
        if self._fieldset is not None:
            self._fieldset["text"] += data
            if self._fieldset["items"]:
                self._fieldset["items"][-1] += data
        if data.strip():
            self.texts.append(data.strip())

    def handle_endtag(self, tag):
        if tag == "option" and self._option is not None:
            value = self._option["value"] if self._option["value"] is not None else self._option["text"]
            self._select["options"].append((value, self._option["text"].strip()))
            if self._option["selected"] or self._select["value"] is None:
                self._select["value"] = value
            self._option = None
        elif tag == "select":
            self._select = None
        elif tag == "form":
            self._form = None
        elif tag == "nav":
            self._in_nav = False
        elif tag == "fieldset":
            self._fieldset = None

    def text(self):
        return " ".join(self.texts)

    def forms_to(self, path, **hidden):
        """The forms posting to a path, whose hidden fields hold the given values."""
        found = []
        for form in self.forms:
            if urlsplit(form["action"]).path != path:
                continue
            fields = {f["name"]: f["value"] for f in form["fields"] if f["type"] == "hidden"}
            if all(fields.get(name) == value for name, value in hidden.items()):
                found.append(form)
        return found

    def link_to(self, path):
        return [href for href in self.links if urlsplit(href).path == path]

    def holds(self, value):
        """Whether the value stands anywhere on the page, in text or in an attribute."""
        return value in "".join(self.texts) or any(
            value in held for _, attrs in self.elements for held in attrs.values())


def _query(href):
    """The parameters of a link or a form's address, an empty one included, as a browser sends them."""
    return dict(parse_qsl(urlsplit(href).query, keep_blank_values=True))


class _Browser:
    def __init__(self, rt):
        self.rt = rt
        self.status, self.page = None, None

    def _load(self, status, html, headers):
        content_types = [value for name, value in headers.items() if name.lower() == "content-type"]
        assert content_types == ["text/html; charset=utf-8"], content_types
        self.status, self.page = status, _Page(html)
        return self.page

    def get(self, href):
        parts = urlsplit(href)
        status, html, headers = self.rt.owner_http("GET", parts.path, query=_query(href) or None)
        return self._load(status, html, headers)

    def submit(self, form, values=None, file=None):
        """Send a form as the page holds it, changing only fields it offers the owner."""
        values = dict(values or {})
        offered = {f["name"]: f for f in form["fields"]}
        for name, value in values.items():
            field = offered.get(name)
            assert field is not None, f"the form to {form['action']} offers no field {name}"
            assert field["type"] != "hidden", f"{name} is the page's, not the owner's"
            if field["type"] == "select":
                assert value in [v for v, _ in field["options"]], f"{value!r} is not offered for {name}"
        pairs = {}
        for field in form["fields"]:
            name, kind = field["name"], field["type"]
            if kind == "file":
                continue
            if kind == "radio":
                if name in values:
                    pairs[name] = values[name]
                elif field["checked"] and name not in pairs:
                    pairs[name] = field["value"]
                continue
            pairs[name] = values.get(name, field["value"])
        parts = urlsplit(form["action"])
        query = _query(form["action"])
        if form["enctype"] == "multipart/form-data":
            boundary = "page-" + uuid.uuid4().hex
            body = b"".join(
                f"--{boundary}\r\nContent-Disposition: form-data; name=\"{name}\"\r\n\r\n{value}\r\n".encode()
                for name, value in pairs.items())
            body += (f"--{boundary}\r\nContent-Disposition: form-data; name=\"file\"; filename=\"export.json\"\r\n"
                     "Content-Type: application/json\r\n\r\n").encode() + file + f"\r\n--{boundary}--\r\n".encode()
            status, html, headers = self.rt.owner_http(form["method"], parts.path, query=query or None, raw_body=body,
                                                 content_type=f"multipart/form-data; boundary={boundary}")
        elif form["method"] == "GET":
            status, html, headers = self.rt.owner_http("GET", parts.path, query={**query, **pairs} or None)
        else:
            status, html, headers = self.rt.owner_http("POST", parts.path, query=query or None, form=pairs)
        return self._load(status, html, headers)


def _ok(browser, what):
    assert browser.status == 200, f"{what}: {browser.status} {browser.page.text()[:400]}"
    return browser.page


def _one(forms, what):
    assert len(forms) == 1, f"{what}: {len(forms)} forms"
    return forms[0]


def _target(form):
    return dict(parse_qsl(urlsplit(form["action"]).query))["target"]


def _confirm(browser, start_form, values, path, what):
    """Ask for a confirmation step from a page's form, then confirm it with the step's own form."""
    _ok(browser.submit(start_form, values) and browser, f"{what}: step")
    return _ok(browser.submit(_one(browser.page.forms_to(path), f"{what}: confirm form")) and browser, what)


def _record_customer(browser, name):
    page = _ok(browser.get(browser.get("/?list_choice=").link_to("/list_customers")[0]) and browser, "customers")
    form = _one(page.forms_to("/record_customer"), "record_customer")
    page = _ok(browser.submit(form, {"customer.name": name, "customer.customer_kind": "person",
                                     "customer.language": "es", **CUSTOMER_FISCAL}) and browser, "record a Customer")
    return _target(_one(page.forms_to("/correct_customer"), "correct_customer"))


def _customer_fiscal(page):
    """The five fiscal fields as the Customer card's correction form holds them."""
    fields = _one(page.forms_to("/correct_customer"), "correct_customer")["fields"]
    return {f["name"]: f["value"] for f in fields if f["name"].startswith("customer.fiscal_")}


def _create_project(browser, name, customer_ref):
    page = _ok(browser.get("/?list_choice=") and browser, "projects")
    form = _one(page.forms_to("/create_project"), "create_project")
    page = _ok(browser.submit(form, {"project.display_name": name, "project.customer_ref": customer_ref,
                                     "project.address": "Carrer de Prova 1", "project.object_kind": "apartment"})
               and browser, "create a project")
    return page, _target(_one(page.forms_to("/correct_project"), "correct_project"))


def test_owner_walks_every_change_through_page_forms(semantic_runtime):
    rt = semantic_runtime
    credential = "registry-page-walk-" + uuid.uuid4().hex
    rt.stop()
    rt.configure(owner_credential=credential)
    rt.start()
    browser = _Browser(rt)
    login = browser.get("/")
    form = _one(login.forms_to("/sign_in"), "sign-in form")
    assert any(field["name"] == "presented_credential" and field["type"] == "password"
               for field in form["fields"])
    signed_in = browser.submit(form, {"presented_credential": credential})
    assert browser.status == 200 and signed_in.link_to("/")
    # The fixture retains a cookie for subsequent requests through sign_in().
    rt.sign_in()

    # A Customer, then a project naming it.
    customer_ref = _record_customer(browser, "Clienta Prova")
    page, project_id = _create_project(browser, "Piso Prova", customer_ref)

    # Open the card through the page's own links, then correct only its alias.
    # The card shows the editable facts as input/select values, not text nodes.
    listing = _ok(browser.get(page.link_to("/")[0]) and browser, "project list")
    card_link = _one([
        href for href in listing.link_to("/read_project")
        if dict(parse_qsl(urlsplit(href).query)).get("target") == project_id
    ], "the project's card link")
    page = _ok(browser.get(card_link) and browser, "the project's card")

    def correction_fields(card):
        form = _one(card.forms_to("/correct_project"), "correct_project")
        assert form["method"] == "POST"
        assert _target(form) == project_id
        fields = {field["name"]: field["value"] for field in form["fields"]}
        assert len(fields) == len(form["fields"]), "duplicate correction fields"
        facts = {name: value for name, value in fields.items() if name.startswith("project.")}
        return form, facts, int(fields["stated_version"])

    form, before, version = correction_fields(page)
    assert before == {
        "project.display_name": "Piso Prova",
        "project.alias": "",
        "project.customer_ref": customer_ref,
        "project.address": "Carrer de Prova 1",
        "project.object_kind": "apartment",
        "project.floor_area": "",
        "project.rooms_count": "",
        "project.floor": "",
    }
    page = _ok(browser.submit(form, {"project.alias": "prova"}) and browser, "correct the project")
    assert "Изменения сохранены." in page.texts
    expected = {**before, "project.alias": "prova"}
    _, after, changed_version = correction_fields(page)
    assert after == expected
    assert changed_version == version + 1
    assert "Piso Prova" in page.texts

    page = _ok(browser.get(card_link) and browser, "read the corrected project again")
    _, saved, saved_version = correction_fields(page)
    assert saved == expected
    assert saved_version == changed_version
    assert "Piso Prova" in page.texts

    # The Customer's correction, reached from the project's card.
    page = _ok(browser.get(browser.page.link_to("/read_customer")[0]) and browser, "the Customer's card")
    assert _customer_fiscal(page) == CUSTOMER_FISCAL
    page = _ok(browser.submit(_one(page.forms_to("/correct_customer"), "correct_customer"),
                              {"customer.phone": "+34 600 000 001", **CUSTOMER_FISCAL_CORRECTED})
               and browser, "correct the Customer")
    assert _customer_fiscal(page) == CUSTOMER_FISCAL_CORRECTED
    assert "+34 600 000 001" in {f["value"] for form in page.forms for f in form["fields"]}

    # Restrict, lift, end and resume, each from the form the card offers.
    for transition in ("restrict", "lift", "end", "resume"):
        form = _one(browser.page.forms_to("/mark_customer", transition=transition), transition)
        _ok(browser.submit(form) and browser, transition)

    # Archive, then erase by anonymise; a second project archived and erased whole.
    for name, erasure in (("Piso Prova", "anonymise"), ("Piso Dos", "delete_whole")):
        if name == "Piso Dos":
            _, project_id = _create_project(browser, name, customer_ref)
        page = _ok(browser.get(f"/read_project?target={project_id}") and browser, "the card")
        _confirm(browser, _one(page.forms_to("/show_confirmation", confirm_action="archive_project"), "archive"),
                 None, "/archive_project", f"archive {name}")
        page = _ok(browser.get(f"/read_project?target={project_id}") and browser, "the archived card")
        form = _one(page.forms_to("/show_confirmation", confirm_action="erase_project"), "erase")
        page = _confirm(browser, form, {"erasure": erasure}, "/erase_project", f"erase {name}")
        assert (ERASURE_ANONYMISE if erasure == "anonymise" else ERASURE_DELETE_WHOLE) in page.text()

    # The audit entries before today, erased from the audit page.
    page = _ok(browser.get(browser.get("/?list_choice=").link_to("/read_audit")[0]) and browser, "the audit")
    _confirm(browser, _one(page.forms_to("/show_confirmation", confirm_action="erase_audit_entries"), "audit"),
             {"erase_before": TODAY}, "/erase_audit_entries", "erase audit entries")

    # The import of two projects naming one v1 customer value, from the upload form on.
    v1 = dict(status="active", customer_ref="cliente-v1", created_at="2024-03-01T10:00:00+00:00",
              updated_at="2024-03-01T10:00:00+00:00", archived_at=None)
    content = rt.export_file(projects=[
        {"project_id": "v1-a", "name": "Casa A", "address": "Calle A 1, Valencia", **v1},
        {"project_id": "v1-b", "name": "Casa B", "address": "Calle B 2, Valencia", **v1},
    ], rooms=[], pointers=[])
    page = browser.get("/?list_choice=")
    page = _ok(browser.submit(_one(page.forms_to("/upload_import"), "upload"), file=content) and browser, "upload")
    form = [f for f in page.forms_to("/show_import_mapping")
            if sum(1 for x in f["fields"] if x["name"].endswith(".project_id")) == 2]
    page = _ok(browser.submit(_one(form, "both projects")) and browser, "the mapping")
    mapping = _one(page.forms_to("/show_import_mapping"), "the mapping's form")
    page = _ok(browser.submit(mapping, {"import_choices.customers.0.name": "Cliente Importado",
                                        "import_choices.customers.0.customer_kind": "person"})
               and browser, "the mapping with the Customer's values")
    _confirm(browser, _one(page.forms_to("/show_confirmation", confirm_action="confirm_import"), "import"),
             None, "/confirm_import", "confirm the import")
    listed = _ok(browser.get("/?list_choice=") and browser, "projects").text()
    assert "Casa A" in listed and "Casa B" in listed


def test_labels_shown_escaped(semantic_runtime):
    """A19 Required test 8: a labelled value is shown by its label, sent by its form as the value; a
    label holding markup is shown as text in content and in an attribute."""
    rt = semantic_runtime
    rt.sign_in()
    browser = _Browser(rt)
    customer_ref = _record_customer(browser, "Clienta Etiqueta")
    page = browser.page
    assert CUSTOMER_KIND_PERSON in page.text() and "person" not in page.texts
    kind = next(f for form in page.forms_to("/correct_customer") for f in form["fields"]
                if f["name"] == "customer.customer_kind")
    assert ("person", CUSTOMER_KIND_PERSON) in kind["options"] and kind["value"] == "person"
    language = next(f for form in page.forms_to("/correct_customer") for f in form["fields"]
                    if f["name"] == "customer.language")
    assert ("es", CUSTOMER_LANGUAGE_ES) in language["options"] and language["value"] == "es"

    page, project_id = _create_project(browser, "Piso Etiqueta", customer_ref)
    kind = next(f for f in _one(page.forms_to("/correct_project"), "correct")["fields"]
                if f["name"] == "project.object_kind")
    assert ("apartment", OBJECT_KIND_APARTMENT) in kind["options"] and kind["value"] == "apartment"
    page = browser.get("/?list_choice=")
    assert STATUS_ACTIVE in page.text() and "active" not in page.texts

    browser.get("/read_project?target=no-such-project")
    assert browser.status != 200
    assert REFUSAL_NOT_FOUND in browser.page.text() and REFUSAL_UNKNOWN_PROJECT in browser.page.text()
    assert "not_found" not in browser.page.text() and "unknown_project" not in browser.page.text()

    page = browser.get("/read_audit")
    assert AUDIT_PROJECT_CREATED in page.text() and "project_created" not in page.texts

    # A label holding markup, on a test release: shown as that text in content and in an attribute.
    rt.stop()
    rt.configure_release(PROJECT_STATUS_LABELS=[{"key": "active", "text": HOSTILE},
                                                {"key": "archived", "text": "В архиве"}])
    assert rt.start() is None
    rt.sign_in()
    browser = _Browser(rt)
    page = _ok(browser.get("/?list_choice=") and browser, "project list on the label test release")
    assert HOSTILE in page.texts
    assert HOSTILE_TAG not in [tag for tag, _ in page.elements]
    assert all(HOSTILE_TAG not in attrs for _, attrs in page.elements)
    assert any(tag == "span" and attrs.get("title") == HOSTILE for tag, attrs in page.elements)


def _shown_projects(page):
    """The projects a list page links to, by id."""
    return {_query(href)["target"] for href in page.link_to("/read_project")}


def test_project_list_leads_to_archived_and_back(semantic_runtime):
    """R0-03, OR-09: the list of projects leaves archived ones out; the page's own link, beside the
    navigation every page offers, leads to the list with them, and that page's own link back."""
    rt = semantic_runtime
    rt.sign_in()
    browser = _Browser(rt)
    _, kept = _create_project(browser, "Piso Activo", "")
    page, archived = _create_project(browser, "Piso Archivado", "")
    _confirm(browser, _one(page.forms_to("/show_confirmation", confirm_action="archive_project"), "archive"),
             None, "/archive_project", "archive a project")

    def follow_own_link(page, list_choice):
        href = _one([href for href in page.own_links if urlsplit(href).path == "/"], "the list's own link")
        assert _query(href).get("list_choice", "") == list_choice
        return _ok(browser.get(href) and browser, f"the list by {href}")

    active = _ok(browser.get(browser.page.link_to("/")[0]) and browser, "the project list")
    assert _shown_projects(active) == {kept}
    assert not active.holds("Piso Archivado") and STATUS_ARCHIVED not in active.text()

    with_archived = follow_own_link(active, "with_archived")
    assert _shown_projects(with_archived) == {kept, archived}
    assert "Piso Archivado" in with_archived.text() and STATUS_ARCHIVED in with_archived.text()

    back = follow_own_link(with_archived, "")
    assert _shown_projects(back) == {kept}
    assert not back.holds("Piso Archivado")


def _kernel(rt, session, operation, inputs=None):
    answer = rt.service(KERNEL, operation, inputs, kernel_session=session)
    assert answer["answer_kind"] != "refused", (operation, answer)
    return answer


def _access(rt, session):
    """The session's access as Kernel reads it."""
    return _kernel(rt, session, "read_session_access")["access"]


def test_access_request_declined_and_granted_from_session_page(semantic_runtime):
    """R0-64, OR-08: declining from the session's page clears the pending request and changes neither
    the projects granted nor the active one; granting from the same page still works."""
    rt = semantic_runtime
    rt.sign_in()
    browser = _Browser(rt)
    _, north = _create_project(browser, "Piso Norte", "")
    _, south = _create_project(browser, "Piso Sur", "")

    def answer_form(session, kind):
        """The form of the session's page that answers its pending request, reached by links."""
        page = _ok(browser.get(browser.page.link_to("/list_sessions")[0]) and browser, "the sessions")
        assert f"Solicitud de {session}" in page.text()
        href = _one([h for h in page.link_to("/read_session") if _query(h).get("target") == session],
                    "the session's link")
        page = _ok(browser.get(href) and browser, "the session's page")
        return _one(page.forms_to("/answer_access_request", **{"access_answer.answer_kind": kind}), kind)

    def ask(session):
        _kernel(rt, session, "request_project_access", {"request_text": f"Solicitud de {session}"})
        access = _access(rt, session)
        assert access["request_pending"] is True
        return access

    def decline(session):
        """Send the decline form as the page holds it: only the request goes, and the version moves by one."""
        before = ask(session)
        form = answer_form(session, "decline")
        # A decline has no other value (DeclineAnswer): the form writes none for the grant's fields.
        values = {f["name"]: f["value"] for f in form["fields"]}
        assert values.get("access_answer.make_active", "") == ""
        assert values.get("access_answer.project_id", "") == ""
        page = _ok(browser.submit(form) and browser, "decline")
        assert page.forms_to("/answer_access_request") == []
        assert _access(rt, session) == {**before, "request_pending": False,
                                        "access_version": before["access_version"] + 1}
        listed = _ok(browser.get(page.link_to("/list_sessions")[0]) and browser, "the sessions")
        assert f"Solicitud de {session}" not in listed.text()

    # A session holding nothing: declined, it still holds nothing.
    _kernel(rt, "sesion-vacia", "register_agent_session")
    decline("sesion-vacia")
    access = _access(rt, "sesion-vacia")
    assert access["granted_project_ids"] == [] and access["active_project_id"] is None

    # Control: granting from the same page, made active.
    _kernel(rt, "sesion-obra", "register_agent_session")
    ask("sesion-obra")
    form = answer_form("sesion-obra", "grant")
    _ok(browser.submit(form, {"access_answer.project_id": north, "access_answer.make_active": "true"})
        and browser, "grant")
    access = _access(rt, "sesion-obra")
    assert access["granted_project_ids"] == [north] and access["active_project_id"] == north
    assert access["request_pending"] is False

    # A session holding an active project: declined, it keeps both.
    decline("sesion-obra")
    access = _access(rt, "sesion-obra")
    assert access["granted_project_ids"] == [north] and access["active_project_id"] == north

    # Control: a grant by the form's default choice joins the project and leaves the active one.
    ask("sesion-obra")
    form = answer_form("sesion-obra", "grant")
    _ok(browser.submit(form, {"access_answer.project_id": south}) and browser, "grant by the default choice")
    access = _access(rt, "sesion-obra")
    assert set(access["granted_project_ids"]) == {north, south} and access["active_project_id"] == north


def _v1_project(project_id, name, customer_ref=None):
    """An active project of the import file (State 6 "The import file")."""
    return dict(project_id=project_id, name=name, address="Calle Inventada 5", status="active",
                customer_ref=customer_ref, created_at="2024-03-01T10:00:00+00:00",
                updated_at="2024-03-01T10:00:00+00:00", archived_at=None)


def _upload(browser, content):
    page = _ok(browser.get("/?list_choice=") and browser, "projects")
    return _ok(browser.submit(_one(page.forms_to("/upload_import"), "upload"), file=content) and browser, "upload")


def _picks(form):
    """The projects a form asks the mapping for."""
    return [f["value"] for f in form["fields"] if f["name"].startswith("import_choices.picks.")
            and f["name"].endswith(".project_id")]


def test_import_mapping_shows_records_and_links_of_the_picks(semantic_runtime):
    """A16 rule 1, OR-09: the mapping's page shows with each picked project its rooms and pointers and
    with each Customer the projects it will link, nothing of a project not picked, and text of the
    file as text (A19 rule 1)."""
    rt = semantic_runtime
    rt.sign_in()
    browser = _Browser(rt)

    def pointer(pointer_id, project_id, version, status, created_at, superseded_at=None, payload_ref=None):
        return dict(pointer_id=pointer_id, project_id=project_id, artifact_type="estimate",
                    owner_service="presupro", version=version, status=status,
                    uri=f"https://presupro.example/{pointer_id}", payload_ref=payload_ref,
                    content_digest=None, created_at=created_at, superseded_at=superseded_at)

    def room(room_id, project_id, name, created_at):
        return dict(room_id=room_id, project_id=project_id, name=name, created_at=created_at)

    # Two projects of one v1 customer, whose value is markup, and one of another.
    names = {"v1-norte": HOSTILE, "v1-sur": "Casa Sur", "v1-oeste": "Casa Oeste"}
    linked = {HOSTILE: ["v1-norte", "v1-sur"], "cliente-oeste": ["v1-oeste"]}
    content = rt.export_file(
        projects=[_v1_project(pid, name, next(c for c, pids in linked.items() if pid in pids))
                  for pid, name in names.items()],
        rooms=[room("v1-hab-cocina", "v1-norte", "Cocina", "2024-03-01T11:00:00+00:00"),
               room("v1-hab-hostil", "v1-norte", HOSTILE, "2024-07-01T11:00:00+00:00"),
               room("v1-hab-terraza", "v1-sur", "Terraza", "2024-03-01T11:00:00+00:00"),
               room("v1-hab-garaje", "v1-oeste", "Garaje", "2024-03-01T11:00:00+00:00")],
        pointers=[pointer("v1-ref-uno", "v1-norte", "1", "superseded", "2024-03-02T10:00:00+00:00",
                          superseded_at="2024-07-04T10:30:00+00:00", payload_ref=HOSTILE),
                  pointer("v1-ref-dos", "v1-norte", "2", "published", "2024-07-04T10:30:00+00:00"),
                  pointer("v1-ref-tres", "v1-oeste", "1", "published", "2024-03-02T10:00:00+00:00")])
    # What the page shows of each record, times in Europe/Madrid to the minute (OR-09).
    records = {
        "v1-norte": [("v1-hab-cocina", "Cocina", "01.03.2024 12:00"),
                     ("v1-hab-hostil", HOSTILE, "01.07.2024 13:00"),
                     ("v1-ref-uno", "estimate", "v1 ", POINTER_SUPERSEDED, SERVICE_PRESUPRO, HOSTILE,
                      "https://presupro.example/v1-ref-uno", "02.03.2024 11:00", "04.07.2024 12:30"),
                     ("v1-ref-dos", "estimate", "v2 ", POINTER_PUBLISHED, SERVICE_PRESUPRO,
                      "https://presupro.example/v1-ref-dos", "04.07.2024 12:30")],
        "v1-sur": [("v1-hab-terraza", "Terraza", "01.03.2024 12:00")],
        "v1-oeste": [("v1-hab-garaje", "Garaje", "01.03.2024 12:00"),
                     ("v1-ref-tres", "estimate", "v1 ", POINTER_PUBLISHED, SERVICE_PRESUPRO,
                      "https://presupro.example/v1-ref-tres", "02.03.2024 11:00")],
    }
    upload = _upload(browser, content)
    # The choice the upload page offers: all projects of the file, or one of them (R0-79, OR-09). It
    # lists them by project_id by code point, not in the file's order (State 7 read_import_mapping).
    forms = {tuple(_picks(form)): form for form in upload.forms_to("/show_import_mapping")}
    assert sorted(forms) == sorted([tuple(sorted(names)), *((pid,) for pid in names)])

    for picks, form in forms.items():
        page = _ok(browser.submit(form) and browser, f"the mapping of {picks}")
        assert HOSTILE_TAG not in [tag for tag, _ in page.elements]
        assert all(HOSTILE_TAG not in attrs for _, attrs in page.elements)

        def group(suffix, value):
            return _one([g for g in page.fieldsets
                         if value in [v for n, v in g["values"].items() if n.endswith(suffix)]], value)

        for pid in picks:
            shown = group(".project_id", pid)
            assert names[pid] in shown["values"].values()
            for record_id, *facts in records[pid]:
                item = _one([i for i in shown["items"] if record_id in i], record_id)
                assert [fact for fact in facts if fact not in item] == [], (record_id, item)
            # The project's own records only, though others are picked beside it.
            for other in set(names) - {pid}:
                assert [r[0] for r in records[other] if r[0] in shown["text"]] == [], (pid, other)
        for v1_value, pids in linked.items():
            brought = [pid for pid in pids if pid in picks]
            if brought:
                shown = group(".v1_value", v1_value)
                assert v1_value in shown["text"]
                assert [pid for pid in names if pid in shown["text"]] == brought, v1_value
            else:
                assert not page.holds(v1_value), v1_value
        for pid in set(names) - set(picks):
            for value in (pid, *(record[0] for record in records[pid])):
                assert not page.holds(value), (picks, value)


def _with_field(form, name, value):
    """The page's form with one of its fields left out (`None`) or holding another value."""
    assert [f["value"] for f in form["fields"] if f["name"] == name] == [""], f"{name} is not an empty field"
    fields = [f if f["name"] != name else {**f, "value": value} for f in form["fields"]]
    return {**form, "fields": [f for f in fields if f["value"] is not None]}


def _clean_mapping_form(browser, rt):
    """Upload one project, whose alias nobody gives, and answer its mapping's form that asks for the step."""
    upload = _upload(browser, rt.export_file(projects=[_v1_project("v1-sola", "Casa Sola")], rooms=[], pointers=[]))
    form = [f for f in upload.forms_to("/show_import_mapping") if _picks(f) == ["v1-sola"]][0]
    page = _ok(browser.submit(form) and browser, "the mapping")
    return _one(page.forms_to("/show_confirmation", confirm_action="confirm_import"), "accept the import")


def _step_form(browser, form):
    page = _ok(browser.submit(form) and browser, "the import's confirmation step")
    return _one(page.forms_to("/confirm_import"), "confirm the import")


def _imported(browser):
    return "v1-sola" in _shown_projects(_ok(browser.get("/?list_choice=") and browser, "projects"))


def test_field_left_out_at_the_step_and_empty_at_submission_confirms(semantic_runtime):
    """A13 rule 6, OR-09: a field left out when the step is asked for and given empty by the step's own
    form is one and the same input. Control: a value really different is bound elsewhere."""
    rt = semantic_runtime
    rt.sign_in()
    browser = _Browser(rt)
    ask = _with_field(_clean_mapping_form(browser, rt), ALIAS_FIELD, None)

    page = browser.submit(_with_field(_step_form(browser, ask), ALIAS_FIELD, "otro"))
    assert browser.status == 422 and REFUSAL_BOUND_ELSEWHERE in page.text()
    assert not _imported(browser)

    _ok(browser.submit(_step_form(browser, ask)) and browser, "confirm the import")
    assert _imported(browser)


def test_field_empty_at_the_step_and_left_out_at_submission_confirms(semantic_runtime):
    """A13 rule 6, OR-09, the reverse: given empty by the mapping's own form, left out at the submission."""
    rt = semantic_runtime
    rt.sign_in()
    browser = _Browser(rt)
    confirm = _step_form(browser, _clean_mapping_form(browser, rt))
    _ok(browser.submit(_with_field(confirm, ALIAS_FIELD, None)) and browser, "confirm the import")
    assert _imported(browser)

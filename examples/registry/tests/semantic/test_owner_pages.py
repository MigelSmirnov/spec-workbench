"""Witness tests of the owner's pages, rendered from declared templates (owner, 2026-11-30).

The owner reaches Registry only through the pages: every change is made by
sending a form the page holds, and the owner writes nothing into a form but
values in the fields it offers. These tests do exactly that and nothing
else — no request is built here, every one is a page's form or link — so a
page whose form lacks a field, holds a wrong value or posts to the wrong
place fails here, as it fails the owner. (On 2026-11-30 two generated pages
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
pointers=...)``.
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
        self._form = self._select = self._option = None
        self.feed(html)
        self.close()

    def handle_starttag(self, tag, attrs):
        a = {key: value if value is not None else "" for key, value in attrs}
        self.elements.append((tag, a))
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
        status, html, headers = self.rt.owner_http("GET", parts.path, query=dict(parse_qsl(parts.query)) or None)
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
        query = dict(parse_qsl(parts.query))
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

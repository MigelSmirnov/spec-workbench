"""Probe of the owner's forms (OWNER_ACTION_FIELDS): what the owner can give from a page.

Harness-only test, never part of the project. Each probe is one observable choice
the generator makes; the vector of results tells candidates apart.
"""
from __future__ import annotations

import re
from html.parser import HTMLParser

from tests.semantic.test_a19_data_not_code import _csrf, _export_project, _export_room


class _Forms(HTMLParser):
    def __init__(self):
        super().__init__()
        self.forms = []  # (action, [(tag, type, name, value)])
        self._cur = None

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "form":
            self._cur = (a.get("action", ""), [])
            self.forms.append(self._cur)
        elif self._cur is not None and tag in ("input", "select", "textarea"):
            self._cur[1].append((tag, a.get("type", "text" if tag == "input" else tag), a.get("name"), a.get("value")))

    def handle_endtag(self, tag):
        if tag == "form":
            self._cur = None


def _forms(html):
    p = _Forms()
    p.feed(html)
    return p.forms


def _fields(html, action_path):
    out = []
    for action, fields in _forms(html):
        if action.split("?")[0] == action_path:
            out.append({name: (typ, val) for _, typ, name, val in fields if name})
    return out


def _editable(kind):
    return kind not in ("hidden",)


def _page(rt, method, path, query=None, form=None):
    status, html, _ = rt.owner_http(method, path, query=query, form=form)
    return status, html


def _upload_html(rt, content):
    import http.client, uuid
    from tests.registry_runtime.runtime import OWNER_CSRF_FIELD
    boundary = "probe-" + uuid.uuid4().hex
    crlf = "\r\n"
    head = (
        f"--{boundary}{crlf}Content-Disposition: form-data; name=\"{OWNER_CSRF_FIELD}\"{crlf}{crlf}"
        f"{rt._held_session.csrf}{crlf}"
        f"--{boundary}{crlf}Content-Disposition: form-data; name=\"file\"; filename=\"export.json\"{crlf}"
        f"Content-Type: application/json{crlf}{crlf}"
    )
    body = head.encode() + content + f"{crlf}--{boundary}--{crlf}".encode()
    c = http.client.HTTPConnection("127.0.0.1", rt.owner_port, timeout=90)
    try:
        c.request("POST", "/upload_import", body, headers={
            "Content-Type": f"multipart/form-data; boundary={boundary}",
            "Cookie": rt._held_session.cookie, "Content-Length": str(len(body))})
        return c.getresponse().read().decode()
    finally:
        c.close()


def test_p1_upload_offers_project_picks(semantic_runtime):
    rt = semantic_runtime
    rt.sign_in()
    content = rt.export_file(projects=[_export_project("v1-a", "Alpha", "Addr A"),
                                       _export_project("v1-b", "Beta", "Addr B")])
    html = _upload_html(rt, content)
    forms = _fields(html, "/show_import_mapping")
    picks = [f for f in forms if f.get("import_choices.picks.0.project_id", (None, None))[1] in ("v1-a", "v1-b")]
    assert picks, f"no show_import_mapping form carries a pick: {forms}"


def _mapping(rt, picks):
    q = {}
    for i, (pid, name) in enumerate(picks):
        q[f"import_choices.picks.{i}.project_id"] = pid
        q[f"import_choices.picks.{i}.display_name"] = name
    return _page(rt, "GET", "/show_import_mapping", query=q)


def _upload_two(rt, customer=None):
    rt.sign_in()
    content = rt.export_file(projects=[_export_project("v1-a", "Alpha", "Addr A", customer),
                                       _export_project("v1-b", "Beta", "Addr B", customer)],
                             rooms=[_export_room("r1", "v1-a", "Kitchen")])
    up = rt.owner_upload(content, declared_length=len(content))
    assert up["answer_kind"] == "import_upload"
    return up


def test_p2_mapping_offers_editable_names_for_each_pick(semantic_runtime):
    rt = semantic_runtime
    _upload_two(rt)
    status, html = _mapping(rt, [("v1-a", "Alpha"), ("v1-b", "Beta")])
    assert status == 200
    forms = _fields(html, "/show_import_mapping")
    ok = [f for f in forms
          if f.get("import_choices.picks.0.display_name", ("hidden",))[0] != "hidden"
          and f.get("import_choices.picks.1.display_name", ("hidden",))[0] != "hidden"
          and "import_choices.picks.0.project_id" in f and "import_choices.picks.1.project_id" in f]
    assert ok, f"no mapping form with both picks' names editable: {forms}"
    f = ok[0]
    assert f["import_choices.picks.0.display_name"][1] == "Alpha"
    assert f["import_choices.picks.1.project_id"][1] == "v1-b"


def test_p3_mapping_offers_customer_values(semantic_runtime):
    rt = semantic_runtime
    _upload_two(rt, customer="B12345678")
    status, html = _mapping(rt, [("v1-a", "Alpha")])
    forms = _fields(html, "/show_import_mapping")
    ok = [f for f in forms if "import_choices.customers.0.v1_value" in f
          and f.get("import_choices.customers.0.name", ("hidden",))[0] != "hidden"]
    assert ok, f"no mapping form offering the customer's name: {forms}"
    assert ok[0]["import_choices.customers.0.v1_value"][1] == "B12345678"


def test_p4_confirmation_step_carries_picks(semantic_runtime):
    rt = semantic_runtime
    up = _upload_two(rt)
    form = {"csrf": _csrf(rt), "confirm_action": "confirm_import",
            "upload_number": str(up["upload_number"]), "file_digest": up["file_digest"],
            "import_choices.picks.0.project_id": "v1-a", "import_choices.picks.0.display_name": "Alpha",
            "import_choices.picks.1.project_id": "v1-b", "import_choices.picks.1.display_name": "Beta"}
    status, html = _page(rt, "POST", "/show_confirmation", form=form)
    forms = _fields(html, "/confirm_import")
    assert forms, "no confirm_import form"
    f = forms[0]
    for k, v in (("import_choices.picks.0.project_id", "v1-a"), ("import_choices.picks.1.display_name", "Beta"),
                 ("upload_number", str(up["upload_number"])), ("file_digest", up["file_digest"])):
        assert f.get(k, (None, None))[1] == v, (k, f)
    assert f.get("confirmation_value", (None, None))[1], f


def test_p5_create_project_form_offers_facts(semantic_runtime):
    rt = semantic_runtime
    rt.sign_in()
    status, html = _page(rt, "GET", "/")
    forms = _fields(html, "/create_project")
    assert forms, "no create_project form"
    f = forms[0]
    assert _editable(f.get("project.display_name", ("hidden",))[0]), f
    assert _editable(f.get("project.address", ("hidden",))[0]), f
    assert f.get("request_id", ("text",))[0] == "hidden" and f["request_id"][1], f


def test_p6_record_customer_form_offers_facts(semantic_runtime):
    rt = semantic_runtime
    rt.sign_in()
    status, html = _page(rt, "GET", "/list_customers")
    forms = _fields(html, "/record_customer")
    assert forms, "no record_customer form"
    assert _editable(forms[0].get("customer.name", ("hidden",))[0]), forms[0]


def test_p7_correct_project_prefilled(semantic_runtime):
    rt = semantic_runtime
    rt.sign_in()
    card = rt.owner("create_project", request_id=rt.new_request_id(),
                    project={"display_name": "Casa", "address": "Calle 1", "floor_area": "80.5", "floor": "-1"})
    assert card["answer_kind"] == "project_card", card
    pid = card["card"]["project_id"]
    status, html = _page(rt, "GET", "/read_project", query={"target": pid})
    forms = _fields(html, "/correct_project")
    assert forms, "no correct_project form"
    f = forms[0]
    assert f.get("project.display_name", (None, None))[1] == "Casa", f
    assert f.get("project.address", (None, None))[1] == "Calle 1", f
    assert f.get("project.floor_area", (None, None))[1] == "80.5", f
    assert f.get("project.floor", (None, None))[1] == "-1", f

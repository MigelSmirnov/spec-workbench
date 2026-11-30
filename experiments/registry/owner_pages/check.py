"""Render every owner answer kind and check each form against OWNER_ACTION_FIELDS (the template test's core)."""
import re
import sys
from datetime import date, datetime, timezone
from decimal import Decimal
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit, parse_qsl

import stand

root = stand.build()
pages, M = stand.load(root)
import app.data_provider as D  # noqa: E402

NOW = datetime(2026, 11, 30, 10, 0, tzinfo=timezone.utc)
ROUTES = {r.path: r for r in D.OWNER_ACTIONS}
ROWS = {}
for r in D.OWNER_ACTION_FIELDS:
    ROWS.setdefault(r.action.value, set()).add(r.field)
CONFIRMED = {r.confirm_action.value: r.owner_action.value for r in D.CONFIRMED_OWNER_ACTIONS}


class Forms(HTMLParser):
    def __init__(self):
        super().__init__()
        self.forms, self.links, self.form = [], [], None

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "form":
            self.form = {"method": a.get("method", "get"), "action": a.get("action"), "fields": []}
            self.forms.append(self.form)
        elif tag in ("input", "select") and self.form is not None and a.get("name"):
            if a.get("type") == "radio" and a["name"] in self.form["fields"]:
                return
            self.form["fields"].append(a["name"])
        elif tag == "a" and a.get("href"):
            self.links.append(a["href"])

    def handle_endtag(self, tag):
        if tag == "form":
            self.form = None


def pattern(name):
    return re.sub(r"\.\d+(?=\.|$)", ".#", name)


def check(label, html):
    p = Forms()
    p.feed(html)
    problems = []
    for f in p.forms:
        route = ROUTES.get(urlsplit(f["action"]).path)
        if route is None:
            problems.append(f"form to unknown path {f['action']}")
            continue
        action = route.action.value
        names = [n for n in f["fields"] if n not in ("csrf", "file")]
        expected = set(ROWS.get(action, set()))
        if action == "show_confirmation":
            confirm = None
            for n in f["fields"]:
                pass
            m = re.search(r'name="confirm_action" value="([a-z_]+)"', html)
            # the confirmed action's rows come with it
            values = [x for x in re.findall(r'name="confirm_action" value="([a-z_]+)"', html)]
            expected |= set().union(*(ROWS.get(CONFIRMED[v], set()) for v in values)) if values else set()
        got = {pattern(n) for n in names}
        if route.is_change and "csrf" not in f["fields"]:
            problems.append(f"{action}: change form without csrf")
        if not route.is_change and "csrf" in f["fields"]:
            problems.append(f"{action}: read form with csrf")
        if (f["method"].upper()) != route.method:
            problems.append(f"{action}: method {f['method']} != {route.method}")
        extra, missing = got - expected, expected - got
        # a form over an empty tuple holds none of its positions
        missing = {m for m in missing if ".#." not in m}
        if extra or missing:
            problems.append(f"{action}: extra {sorted(extra)} missing {sorted(missing)}")
    for href in p.links:
        path = urlsplit(href).path
        if path not in ROUTES:
            problems.append(f"link to unknown path {href}")
    print(("OK   " if not problems else "FAIL ") + label, f"forms={len(p.forms)}")
    for x in problems:
        print("     ", x)
    (root / f"{label}.html").write_text(html, encoding="utf-8")
    return not problems


def req(target=None, **values):
    return M.OwnerRequest(action=None, target=target, values=M.OwnerValues(**values))


room = M.RoomView(room_id="r1", name="Кухня <b>", added_at=NOW)
facts = M.Object(address="Carrer de Ponent 13", object_kind=M.ObjectKind("apartment"), floor_area_m2=Decimal("78.5"), rooms_count=3, floor=2)
card = M.ProjectCard(project_id="p-1", display_name="Piso Ponent 13", alias="ponent13", status=M.ProjectStatus("active"),
                     customer_ref="c-1", object_facts=facts, revision=3, created_at=NOW, last_changed_at=NOW, archived_on=None,
                     rooms=(room,))
archived = card.model_copy(update={"status": M.ProjectStatus("archived"), "archived_on": date(2026, 11, 2)})
detail = M.CustomerDetail(customer_ref="c-1", name="Клиент А", customer_kind=M.CustomerKind("person"), phone="+34", email=None,
                          language=M.CustomerLanguage("es"), tax_id=None, legal_name=None, revision=4, created_at=NOW,
                          last_changed_at=NOW, restricted_at=NOW, relationship_ended_on=None)
access = M.SessionAccess(session_id="s-1", granted_project_ids=("p-1", "p-2"), active_project_id="p-1", request_pending=True, access_version=7)
pick = M.ImportPick(project_id="v1-a", display_name="A", alias=None)
cust = M.ImportCustomerValue(v1_value="Juan", name="Juan", customer_kind="person", is_tax_id=False)
mapping = M.ImportMapping(projects=(M.MappedProject(project_id="v1-a", display_name="A", alias=None, rooms=(), pointers=()),
                                    M.MappedProject(project_id="v1-b", display_name="B", alias="b", rooms=(), pointers=())),
                          customers=(M.MappedCustomer(v1_value="Juan", name="Juan", customer_kind="person", is_tax_id=False, project_ids=("v1-a",)),),
                          malformed=(), conflicts=(), missing=(), form_failures=(), clean=True)
principal = M.ActingPrincipal(principal_kind=M.PrincipalKind("owner"), service=None, session_id=None)
pointer = M.PointerView(pointer_id="pt-1", project_id="p-1", artifact_type="estimate", version=1, status=M.PointerStatus("published"),
                        owner_service=M.ServiceName("presupro"), uri="https://x", payload_ref=None, content_digest=None,
                        publisher=M.PrincipalPublisher(principal=principal), published_at=NOW, superseded_at=None,
                        withdrawn_by=None, withdrawn_at=None)
entry = M.AuditEntry(sequence_number=1, recorded_at=NOW, principal=principal, action=M.AuditAction("project_created"),
                     subject=M.ProjectSubject(project_id="p-1"), outcome=M.AuditOutcome("accepted"), contract_version="1",
                     release_version="1", confirmation_id=None, erased_before=None)
refusal = M.Refusal(code=M.RefusalCode("stale"), stage=5,
                    failures=(M.RefusalFailure(kind=M.RefusalKind("stale_revision"), path=(M.PathElement(name="stated_revision", position=None),)),))
unauth = M.Refusal(code=M.RefusalCode("unauthenticated"), stage=1, failures=(M.RefusalFailure(kind=M.RefusalKind("no_owner_session"), path=()),))

CASES = {
    "project_list": (req(), M.ProjectListAnswer(items=(M.ProjectListItem(project_id="p-1", display_name="Piso", alias=None,
        status=M.ProjectStatus("archived"), customer_ref=None, last_changed_at=NOW, archived_on=date(2026, 11, 2)),))),
    "project_list_empty": (req(), M.ProjectListAnswer(items=())),
    "project_card": (req("p-1"), M.ProjectCardAnswer(card=card, changed=True)),
    "project_card_archived": (req("p-1"), M.ProjectCardAnswer(card=archived, changed=None)),
    "project_anonymised": (req("p-1"), M.ProjectCardAnswer(card=M.AnonymisedProject(project_id="p-1", status=M.ProjectStatus("archived")), changed=None)),
    "project_erased": (req("p-1"), M.ProjectErasedAnswer(project_id="p-1", erasure=M.ProjectErasure("anonymise"), changed=True)),
    "room": (req("p-1"), M.RoomAnswer(room=room, changed=True)),
    "pointers": (req("p-1"), M.PointersAnswer(pointers=(pointer,))),
    "pointer": (req("pt-1"), M.PointerAnswer(pointer=pointer, changed=True)),
    "customer_list": (req(), M.CustomerListAnswer(items=(M.ListedCustomer(customer_ref="c-1", name="Клиент А", restricted_at=None, relationship_ended_on=None),
                                                       M.ErasedCustomer(customer_ref="c-2", erased_at=NOW)))),
    "customer": (req("c-1"), M.CustomerAnswer(customer=detail, changed=True)),
    "customer_erased": (req("c-2"), M.CustomerAnswer(customer=M.ErasedCustomer(customer_ref="c-2", erased_at=NOW), changed=None)),
    "session_list": (req(), M.SessionListAnswer(items=(M.SessionListItem(registered_at=NOW, access=access, request_text="нужен p-3"),))),
    "session_access": (req("s-1"), M.SessionAccessAnswer(access=access, changed=None, project_joined=None)),
    "session_ended": (req("s-1"), M.SessionEndedAnswer()),
    "audit": (req(), M.AuditViewAnswer(entries=(entry,))),
    "audit_erased": (req(), M.AuditErasedAnswer(removed=3)),
    "import_upload": (req(), M.ImportUploadAnswer(file_digest="d", upload_number=1, projects=(M.ExportProjectSummary(project_id="v1-a", status="active"),
                                                                                              M.ExportProjectSummary(project_id="v1-b", status="archived")))),
    "import_mapping": (req(), M.ImportMappingAnswer(file_digest="d", mapping=mapping)),
    "import_accepted": (req(), M.ImportAcceptedAnswer(file_digest="d", projects=(M.ImportedProjectResult(project_id="p-9", display_name="A", alias=None, status=M.ProjectStatus("active")),),
                                                      customers=(M.MadeCustomer(v1_value="Juan", customer_ref="c-9"),))),
    "confirm_archive": (req("p-1"), M.ConfirmationStepAnswer(action=M.ConfirmedAction("archive_project"), target="p-1", shown_version=3,
                                                             inputs=M.NoConfirmationInputs(), confirmation_value="cv")),
    "confirm_erase": (req("p-1"), M.ConfirmationStepAnswer(action=M.ConfirmedAction("erase_project"), target="p-1", shown_version=4,
                                                           inputs=M.ErasureInputs(erasure=M.ProjectErasure("delete_whole")), confirmation_value="cv")),
    "confirm_import": (req(), M.ConfirmationStepAnswer(action=M.ConfirmedAction("confirm_import"), target=None, shown_version=None,
                                                       inputs=M.ImportInputs(upload_number=1, file_digest="d", import_choices=M.ImportChoices(picks=(pick,), customers=(cust,))),
                                                       confirmation_value="cv")),
    "confirm_audit": (req(), M.ConfirmationStepAnswer(action=M.ConfirmedAction("erase_audit_entries"), target=None, shown_version=None,
                                                      inputs=M.AuditErasureInputs(erase_before=date(2026, 11, 1)), confirmation_value="cv")),
    "backup_found": (req(), M.NewestBackupAnswer(newest=M.NewestBackupFound(made_at=NOW))),
    "backup_none": (req(), M.NewestBackupAnswer(newest=M.NoBackup())),
    "signed_in": (req(), M.SignedInAnswer(session_id="x", csrf_value="y")),
    "signed_out": (req(), M.SignedOutAnswer()),
    "refused": (req("p-1"), M.RefusedAnswer(refusal=refusal)),
    "unauthenticated": (req(), M.RefusedAnswer(refusal=unauth)),
}

ok = True
for label, (request, answer) in CASES.items():
    csrf = None if label in ("signed_out", "unauthenticated") else "CSRF<&>"
    try:
        html = pages.render_owner_page(request=request, answer=answer, csrf_value=csrf)
    except Exception as exc:  # noqa: BLE001
        print("ERR  ", label, type(exc).__name__, str(exc)[:300])
        ok = False
        continue
    ok &= check(label, html)
print("ALL OK" if ok else "PROBLEMS")

from datetime import date, datetime
from decimal import Decimal
from enum import Enum
from html import escape
from urllib.parse import parse_qsl, urlencode

from app.data_provider import CONFIRMED_OWNER_ACTIONS, CONTENT_LENGTH_HEADER, CONTENT_TYPE_HEADER, OWNER_ACTIONS, OWNER_ACTION_CONTROLS, OWNER_ACTION_FIELDS, OWNER_CONTENT_SECURITY_POLICY, OWNER_CONTENT_SECURITY_POLICY_HEADER, OWNER_COOKIE_HEADER, OWNER_CSRF_FIELD, OWNER_FORM_FIELDS, OWNER_FORM_MEDIA_TYPE, OWNER_FORM_PATH_SEPARATOR, OWNER_FORM_POSITION_MARK, OWNER_NAVIGATION_ACTIONS, OWNER_SESSION_COOKIE_ATTRIBUTES, OWNER_SESSION_COOKIE_NAME, OWNER_SET_COOKIE_ATTRIBUTE_SEPARATOR, OWNER_SET_COOKIE_HEADER, OWNER_TARGET_PARAMETER, PROJECT_STATUS_CONFIRMATIONS, REFUSAL_HTTP_STATUSES, SERVICE_ANSWER_STATUS, TEXT_ENCODING
from app.given_values import read_digits_text
from app.model_fields import model_items
from app.models import AnonymisedProject, AuditViewAnswer, BackupsUnlisted, ByteStream, ConfirmationStepAnswer, ConfirmedAction, CustomerAnswer, CustomerDetail, CustomerListAnswer, CustomerTransition, FormValueKind, HeaderField, HttpRequest, HttpResponse, ImportMappingAnswer, ImportUploadAnswer, NewestBackupAnswer, NewestBackupFound, NoBackup, OperationAnswer, OwnerAction, OwnerAdmission, OwnerControlKind, OwnerFormCarrier, OwnerFormSource, OwnerRequest, OwnerValues, PathElement, PointerStatus, PointersAnswer, ProjectCard, ProjectCardAnswer, ProjectErasure, ProjectListAnswer, ProjectStatus, RefusalCode, RefusedAnswer, SessionAccessAnswer, SessionListAnswer, SignedInAnswer, SignedOutAnswer, UploadBody, UploadHead
from app.operations import perform_owner_operation
from app.owner_sessions import give_session_csrf
from app.random_values import mint_identity
from app.upload_framing import MultipartFileBody, read_upload_head


def _read_form_path(text: str) -> tuple[PathElement, ...]:
    parts = text.split(OWNER_FORM_PATH_SEPARATOR)
    result = []
    for part in parts:
        position = read_digits_text(part)
        if position is None:
            result.append(PathElement(name=part, position=None))
        else:
            result.append(PathElement(name=None, position=position))
    return tuple(result)


def _read_owner_request(request: HttpRequest, body: ByteStream) -> OwnerRequest:
    action = None
    for route in OWNER_ACTIONS:
        if route.method == request.method and route.path == request.path:
            action = route.action
            break

    def empty() -> OwnerRequest:
        return OwnerRequest(
            action=action,
            confirmation_value=None,
            csrf_value=None,
            declared_length=None,
            presented_credential=None,
            stated_version=None,
            target=None,
            values=OwnerValues(
                access_answer=None,
                confirm_action=None,
                customer=None,
                end_date=None,
                erase_before=None,
                erasure=None,
                file_digest=None,
                import_choices=None,
                list_choice=None,
                make_active=None,
                pointer=None,
                project=None,
                project_id=None,
                request_id=None,
                room_name=None,
                transition=None,
                upload_number=None,
            ),
        )

    def matching_row(path: tuple[PathElement, ...]):
        for row in OWNER_FORM_FIELDS:
            row_path = _read_form_path(row.name)
            if len(row_path) != len(path):
                continue
            matches = True
            for expected, actual in zip(row_path, path):
                if expected.name == OWNER_FORM_POSITION_MARK:
                    if actual.position is None:
                        matches = False
                        break
                elif expected.name != actual.name or actual.position is not None:
                    matches = False
                    break
            if matches:
                return row
        return None

    def read_value(row, text: str):
        if row.reads_as == FormValueKind.TEXT:
            return text
        if row.reads_as == FormValueKind.INTEGER:
            value = read_digits_text(text)
            if value is None:
                raise ValueError
            return value
        if row.reads_as == FormValueKind.BOOLEAN:
            if text == "true":
                return True
            if text == "false":
                return False
            raise ValueError
        if row.reads_as == FormValueKind.MEMBER:
            if text == "":
                raise ValueError
            return text
        raise ValueError

    def insert(tree: dict, path: tuple[PathElement, ...], value: object) -> None:
        current = tree
        for index, element in enumerate(path):
            key = element.name if element.name is not None else element.position
            if key is None:
                raise ValueError
            if index == len(path) - 1:
                if key in current:
                    raise ValueError
                current[key] = value
            else:
                existing = current.get(key)
                if existing is None:
                    child = {}
                    current[key] = child
                    current = child
                elif isinstance(existing, dict):
                    current = existing
                else:
                    raise ValueError

    def finish(value: object) -> object:
        if not isinstance(value, dict):
            return value
        keys = tuple(value.keys())
        integer_keys = tuple(key for key in keys if isinstance(key, int) and not isinstance(key, bool))
        text_keys = tuple(key for key in keys if isinstance(key, str))
        if integer_keys and text_keys:
            raise ValueError
        if integer_keys:
            if min(integer_keys) < 0 or set(integer_keys) != set(range(max(integer_keys) + 1)):
                raise ValueError
            return tuple(finish(value[index]) for index in range(max(integer_keys) + 1))
        return {key: finish(item) for key, item in value.items()}

    try:
        target_pairs = parse_qsl(
            request.query,
            keep_blank_values=True,
            encoding=TEXT_ENCODING,
            errors="strict",
        )
        target_values = [value for name, value in target_pairs if name == OWNER_TARGET_PARAMETER]
        target = target_values[0] if len(target_values) == 1 else None

        if request.method == "GET":
            pairs = target_pairs
        elif request.method == "POST":
            content_types = [
                field.value
                for field in request.headers
                if field.name.lower() == CONTENT_TYPE_HEADER.lower()
            ]
            if len(content_types) != 1:
                pairs = ()
            else:
                media_type = content_types[0].split(";", 1)[0].strip().lower()
                if media_type != OWNER_FORM_MEDIA_TYPE.lower():
                    pairs = ()
                else:
                    chunks = []
                    while True:
                        chunk = body.read(65536)
                        if not chunk:
                            break
                        chunks.append(chunk)
                    form_text = b"".join(chunks).decode(TEXT_ENCODING, errors="strict")
                    pairs = parse_qsl(
                        form_text,
                        keep_blank_values=True,
                        encoding=TEXT_ENCODING,
                        errors="strict",
                    )
        else:
            pairs = ()

        csrf_values = [value for name, value in pairs if name == OWNER_CSRF_FIELD]
        if len(csrf_values) > 1:
            raise ValueError
        csrf_value = csrf_values[0] if csrf_values else None

        request_tree = {}
        values_tree = {}
        seen_paths = set()
        for name, text in pairs:
            if name == OWNER_CSRF_FIELD or name == OWNER_TARGET_PARAMETER:
                continue
            path = _read_form_path(name)
            row = matching_row(path)
            if row is None:
                continue
            canonical = tuple(
                ("name", element.name) if element.name is not None else ("position", element.position)
                for element in path
            )
            if canonical in seen_paths:
                raise ValueError
            seen_paths.add(canonical)
            value = read_value(row, text)
            destination = request_tree if row.carrier == OwnerFormCarrier.REQUEST else values_tree
            insert(destination, path, value)

        request_values = finish(request_tree)
        owner_values = finish(values_tree)
        if not isinstance(request_values, dict) or not isinstance(owner_values, dict):
            raise ValueError

        values = OwnerValues.model_validate(owner_values)
        return OwnerRequest(
            action=action,
            confirmation_value=request_values.get("confirmation_value"),
            csrf_value=csrf_value,
            declared_length=request_values.get("declared_length"),
            presented_credential=request_values.get("presented_credential"),
            stated_version=request_values.get("stated_version"),
            target=target,
            values=values,
        )
    except Exception:
        return empty()


def _render_owner_page(request: OwnerRequest, answer: OperationAnswer, csrf_value: str | None) -> HttpResponse:
    def scalar_text(value: object) -> str:
        if value is None:
            return ""
        if isinstance(value, Enum):
            return str(value.value)
        if isinstance(value, datetime):
            return value.isoformat()
        if isinstance(value, date):
            return value.isoformat()
        if isinstance(value, Decimal):
            return str(value)
        if isinstance(value, bool):
            return "true" if value else "false"
        return str(value)

    def model_lookup(value: object, name: str) -> object:
        items = model_items(value)
        if items is None:
            if isinstance(value, dict):
                return value.get(name)
            return None
        for field_name, field_value in items:
            if field_name == name:
                return field_value
        return None

    def path_value(value: object, path: tuple[PathElement, ...]) -> object:
        current = value
        for element in path:
            if element.name is not None:
                current = model_lookup(current, element.name)
            elif element.position is not None and isinstance(current, tuple):
                if element.position >= len(current):
                    return None
                current = current[element.position]
            else:
                return None
            if current is None:
                return None
        return current

    def render_value(value: object, suppressed: tuple[str, ...] = ()) -> str:
        items = model_items(value)
        if items is not None:
            parts = ["<dl>"]
            for name, item in items:
                if name in suppressed:
                    continue
                parts.append("<dt>" + escape(name) + "</dt><dd>" + render_value(item) + "</dd>")
            parts.append("</dl>")
            return "".join(parts)
        if isinstance(value, tuple):
            return "<ol>" + "".join("<li>" + render_value(item) + "</li>" for item in value) + "</ol>"
        return escape(scalar_text(value))

    def route_for(action: OwnerAction):
        for route in OWNER_ACTIONS:
            if route.action == action:
                return route
        return None

    def control_kind(action: OwnerAction):
        for item in OWNER_ACTION_CONTROLS:
            if item.action == action:
                return item.control
        return None

    def field_row(field_name: str):
        for row in OWNER_FORM_FIELDS:
            if row.name == field_name:
                return row
        return None

    def effective_action(action: OwnerAction, values: object) -> OwnerAction:
        if action != OwnerAction.SHOW_CONFIRMATION:
            return action
        confirm_action = model_lookup(values, "confirm_action")
        for item in CONFIRMED_OWNER_ACTIONS:
            if item.confirm_action == confirm_action:
                return item.owner_action
        return action

    def action_fields(action: OwnerAction, values: object):
        selected = []
        selected_action = effective_action(action, values)
        for item in OWNER_ACTION_FIELDS:
            if item.action == selected_action:
                selected.append(item)
        return tuple(selected)

    def enum_options(field_name: str, shown: object) -> tuple[object, ...]:
        last = _read_form_path(field_name)[-1]
        if last.name == "confirm_action":
            return tuple(ConfirmedAction)
        if last.name == "transition":
            return tuple(CustomerTransition)
        if last.name == "erasure":
            return tuple(ProjectErasure)
        if isinstance(shown, Enum):
            return tuple(type(shown))
        return ()

    def field_markup(name: str, value: object, source: OwnerFormSource, reads_as: FormValueKind) -> str:
        safe_name = escape(name, quote=True)
        text = scalar_text(value)
        if source == OwnerFormSource.PAGE:
            return '<input type="hidden" name="' + safe_name + '" value="' + escape(text, quote=True) + '">'
        if reads_as == FormValueKind.BOOLEAN:
            options = []
            chosen = text if text in ("true", "false") else "true"
            for option in ("true", "false"):
                selected = ' selected' if option == chosen else ""
                options.append('<option value="' + option + '"' + selected + ">" + option + "</option>")
            return '<label>' + escape(name) + '<select name="' + safe_name + '">' + "".join(options) + "</select></label>"
        if reads_as == FormValueKind.MEMBER:
            options = enum_options(name, value)
            if options:
                chosen = text if text else scalar_text(options[0])
                rendered = []
                for option in options:
                    option_text = scalar_text(option)
                    selected = ' selected' if option_text == chosen else ""
                    rendered.append(
                        '<option value="' + escape(option_text, quote=True) + '"' + selected + ">"
                        + escape(option_text) + "</option>"
                    )
                return '<label>' + escape(name) + '<select name="' + safe_name + '">' + "".join(rendered) + "</select></label>"
        input_type = "number" if reads_as == FormValueKind.INTEGER else "text"
        return (
            '<label>' + escape(name) + '<input type="' + input_type + '" name="' + safe_name
            + '" value="' + escape(text, quote=True) + '"></label>'
        )

    def flattened_fields(field_name: str, value: object):
        base = _read_form_path(field_name)
        output = []

        def walk(path: tuple[PathElement, ...], current: object) -> None:
            items = model_items(current)
            if items is not None:
                for child_name, child_value in items:
                    walk(path + (PathElement(name=child_name, position=None),), child_value)
            elif isinstance(current, tuple):
                for index, child_value in enumerate(current):
                    walk(path + (PathElement(name=None, position=index),), child_value)
            else:
                output.append((_write_form_path(path), current))

        if OWNER_FORM_POSITION_MARK in field_name:
            walk((), value)
        else:
            walk(base, value)
        return tuple(output)

    def render_control(
        action: OwnerAction,
        target: str | None = None,
        values: object = None,
        stated_version: int | None = None,
        confirmation_value: str | None = None,
        presented_credential: str | None = None,
    ) -> str:
        route = route_for(action)
        kind = control_kind(action)
        if route is None or kind is None:
            return ""

        parameters = []
        if target is not None:
            parameters.append((OWNER_TARGET_PARAMETER, target))

        fields = []
        for action_field in action_fields(action, values):
            row = field_row(action_field.field)
            if row is None:
                continue
            value = path_value(values, _read_form_path(row.name))
            expanded = flattened_fields(row.name, value)
            if not expanded:
                expanded = ((row.name, value),)
            for name, item_value in expanded:
                fields.append((row, action_field.source, name, item_value))

        if kind == OwnerControlKind.LINK:
            for row, source, name, value in fields:
                parameters.append((name, scalar_text(value)))
            href = route.path
            if parameters:
                href += "?" + urlencode(parameters)
            return '<a href="' + escape(href, quote=True) + '">' + escape(action.value) + "</a>"

        action_url = route.path
        if parameters:
            action_url += "?" + urlencode(parameters)

        pieces = [
            '<form method="' + escape(route.method.lower(), quote=True) + '" action="'
            + escape(action_url, quote=True) + '"'
        ]
        if action == OwnerAction.UPLOAD_IMPORT:
            pieces.append(' enctype="multipart/form-data"')
        pieces.append(">")

        if route.is_change and csrf_value is not None:
            pieces.append(
                '<input type="hidden" name="' + escape(OWNER_CSRF_FIELD, quote=True)
                + '" value="' + escape(csrf_value, quote=True) + '">'
            )

        for row, source, name, value in fields:
            pieces.append(field_markup(name, value, source, row.reads_as))

        request_extras = {
            "stated_version": stated_version,
            "confirmation_value": confirmation_value,
            "presented_credential": presented_credential,
        }
        if action in (OwnerAction.CREATE_PROJECT, OwnerAction.RECORD_CUSTOMER):
            request_extras["request_id"] = mint_identity()

        for row in OWNER_FORM_FIELDS:
            if row.carrier != OwnerFormCarrier.REQUEST:
                continue
            root = _read_form_path(row.name)[0]
            if root.name not in request_extras:
                continue
            extra_value = request_extras[root.name]
            if extra_value is None and root.name != "presented_credential":
                continue
            pieces.append(field_markup(row.name, extra_value, OwnerFormSource.PAGE, row.reads_as))

        if action == OwnerAction.UPLOAD_IMPORT:
            pieces.append('<input type="file" name="file">')
        pieces.append('<button type="submit">' + escape(action.value) + "</button></form>")
        return "".join(pieces)

    controls = []

    unauthenticated = isinstance(answer, RefusedAnswer) and answer.refusal.code == RefusalCode.UNAUTHENTICATED
    if isinstance(answer, SignedOutAnswer) or unauthenticated:
        controls.append(render_control(OwnerAction.SIGN_IN, presented_credential=""))
    else:
        for action_name in OWNER_NAVIGATION_ACTIONS:
            for action in OwnerAction:
                if action.value == action_name:
                    controls.append(render_control(action))
                    break

    if isinstance(answer, ProjectListAnswer):
        controls.append(render_control(OwnerAction.CREATE_PROJECT, values={}))
        for item in answer.items:
            controls.append(render_control(OwnerAction.READ_PROJECT, target=item.project_id))

    elif isinstance(answer, ProjectCardAnswer):
        if isinstance(answer.card, ProjectCard):
            card_values = {
                "project": {
                    "display_name": answer.card.display_name,
                    "alias": answer.card.alias,
                    "customer_ref": answer.card.customer_ref,
                    "address": answer.card.object_facts.address,
                    "object_kind": answer.card.object_facts.object_kind,
                    "floor_area": answer.card.object_facts.floor_area_m2,
                    "rooms_count": answer.card.object_facts.rooms_count,
                    "floor": answer.card.object_facts.floor,
                }
            }
            controls.append(render_control(
                OwnerAction.CORRECT_PROJECT,
                target=answer.card.project_id,
                values=card_values,
                stated_version=answer.card.revision,
            ))
            controls.append(render_control(
                OwnerAction.ADD_ROOM,
                target=answer.card.project_id,
                values={"project_id": answer.card.project_id},
                stated_version=answer.card.revision,
            ))
            controls.append(render_control(OwnerAction.LIST_POINTERS, target=answer.card.project_id))
            for item in PROJECT_STATUS_CONFIRMATIONS:
                if item.status == answer.card.status:
                    confirmation_values = {"confirm_action": item.confirm_action}
                    if item.confirm_action == ConfirmedAction.ERASE_PROJECT:
                        confirmation_values["erasure"] = None
                    controls.append(render_control(
                        OwnerAction.SHOW_CONFIRMATION,
                        target=answer.card.project_id,
                        values=confirmation_values,
                        stated_version=answer.card.revision,
                    ))
                    break
        elif isinstance(answer.card, AnonymisedProject):
            controls.append(render_control(OwnerAction.LIST_POINTERS, target=answer.card.project_id))

    elif isinstance(answer, PointersAnswer):
        controls.append(render_control(OwnerAction.PUBLISH_POINTER, target=request.target, values={}))
        for pointer in answer.pointers:
            if pointer.status == PointerStatus.PUBLISHED:
                controls.append(render_control(
                    OwnerAction.WITHDRAW_POINTER,
                    target=pointer.pointer_id,
                    values={"project_id": pointer.project_id},
                    stated_version=pointer.version,
                ))

    elif isinstance(answer, CustomerListAnswer):
        controls.append(render_control(OwnerAction.RECORD_CUSTOMER, values={}))
        for item in answer.items:
            controls.append(render_control(OwnerAction.READ_CUSTOMER, target=item.customer_ref))

    elif isinstance(answer, CustomerAnswer) and isinstance(answer.customer, CustomerDetail):
        customer_values = {"customer": {
            "name": answer.customer.name,
            "customer_kind": answer.customer.customer_kind,
            "phone": answer.customer.phone,
            "email": answer.customer.email,
            "language": answer.customer.language,
            "tax_id": answer.customer.tax_id,
            "legal_name": answer.customer.legal_name,
        }}
        controls.append(render_control(
            OwnerAction.CORRECT_CUSTOMER,
            target=answer.customer.customer_ref,
            values=customer_values,
            stated_version=answer.customer.revision,
        ))
        for transition in CustomerTransition:
            controls.append(render_control(
                OwnerAction.MARK_CUSTOMER,
                target=answer.customer.customer_ref,
                values={"transition": transition},
                stated_version=answer.customer.revision,
            ))
        controls.append(render_control(
            OwnerAction.ERASE_CUSTOMER,
            target=answer.customer.customer_ref,
            stated_version=answer.customer.revision,
        ))

    elif isinstance(answer, SessionListAnswer):
        for item in answer.items:
            controls.append(render_control(OwnerAction.READ_SESSION, target=item.access.session_id))

    elif isinstance(answer, SessionAccessAnswer):
        access = answer.access
        if access.request_pending:
            controls.append(render_control(
                OwnerAction.ANSWER_ACCESS_REQUEST,
                target=access.session_id,
                values={"access_answer": {"answer_kind": "decline"}},
                stated_version=access.access_version,
            ))
            controls.append(render_control(
                OwnerAction.ANSWER_ACCESS_REQUEST,
                target=access.session_id,
                values={"access_answer": {"answer_kind": "grant", "project_id": None, "make_active": False}},
                stated_version=access.access_version,
            ))
        controls.append(render_control(
            OwnerAction.GRANT_PROJECT,
            target=access.session_id,
            values={},
            stated_version=access.access_version,
        ))
        for project_id in access.granted_project_ids:
            controls.append(render_control(
                OwnerAction.SET_ACTIVE_PROJECT,
                target=access.session_id,
                values={"project_id": project_id},
                stated_version=access.access_version,
            ))
            controls.append(render_control(
                OwnerAction.REVOKE_PROJECT,
                target=access.session_id,
                values={"project_id": project_id},
                stated_version=access.access_version,
            ))
        controls.append(render_control(
            OwnerAction.SET_ACTIVE_PROJECT,
            target=access.session_id,
            values={"project_id": None},
            stated_version=access.access_version,
        ))
        controls.append(render_control(
            OwnerAction.END_SESSION,
            target=access.session_id,
            stated_version=access.access_version,
        ))

    elif isinstance(answer, AuditViewAnswer):
        controls.append(render_control(
            OwnerAction.SHOW_CONFIRMATION,
            values={"confirm_action": ConfirmedAction.ERASE_AUDIT_ENTRIES},
        ))

    elif isinstance(answer, ImportUploadAnswer):
        all_picks = tuple(
            {
                "project_id": project.project_id,
                "display_name": None,
                "alias": None,
            }
            for project in answer.projects
        )
        controls.append(render_control(
            OwnerAction.SHOW_IMPORT_MAPPING,
            values={
                "upload_number": answer.upload_number,
                "file_digest": answer.file_digest,
                "import_choices": {"picks": all_picks, "customers": ()},
            },
        ))
        for project in answer.projects:
            controls.append(render_control(
                OwnerAction.SHOW_IMPORT_MAPPING,
                values={
                    "upload_number": answer.upload_number,
                    "file_digest": answer.file_digest,
                    "import_choices": {
                        "picks": ({
                            "project_id": project.project_id,
                            "display_name": None,
                            "alias": None,
                        },),
                        "customers": (),
                    },
                },
            ))

    elif isinstance(answer, ImportMappingAnswer):
        picks = tuple(
            {
                "project_id": project.project_id,
                "display_name": project.display_name,
                "alias": project.alias,
            }
            for project in answer.mapping.projects
        )
        customers = tuple(
            {
                "v1_value": customer.v1_value,
                "name": customer.name,
                "customer_kind": customer.customer_kind,
                "is_tax_id": customer.is_tax_id,
            }
            for customer in answer.mapping.customers
        )
        mapping_values = {
            "file_digest": answer.file_digest,
            "import_choices": {"picks": picks, "customers": customers},
        }
        controls.append(render_control(OwnerAction.SHOW_IMPORT_MAPPING, values=mapping_values))
        for project in answer.mapping.projects:
            remaining = tuple(pick for pick in picks if pick["project_id"] != project.project_id)
            if remaining:
                controls.append(render_control(
                    OwnerAction.SHOW_IMPORT_MAPPING,
                    values={
                        "file_digest": answer.file_digest,
                        "import_choices": {"picks": remaining, "customers": customers},
                    },
                ))
        if answer.mapping.clean:
            controls.append(render_control(
                OwnerAction.SHOW_CONFIRMATION,
                values={
                    "confirm_action": ConfirmedAction.CONFIRM_IMPORT,
                    "file_digest": answer.file_digest,
                    "import_choices": request.values.import_choices,
                },
            ))

    elif isinstance(answer, ConfirmationStepAnswer):
        input_items = model_items(answer.inputs)
        input_values = {}
        if input_items is not None:
            for name, value in input_items:
                if name != "input_kind":
                    input_values[name] = value
        input_values["confirm_action"] = answer.action
        for item in CONFIRMED_OWNER_ACTIONS:
            if item.confirm_action == answer.action:
                controls.append(render_control(
                    item.owner_action,
                    target=answer.target,
                    values=input_values,
                    stated_version=answer.shown_version,
                    confirmation_value=answer.confirmation_value,
                ))
                break

    if isinstance(answer, RefusedAnswer):
        status = SERVICE_ANSWER_STATUS
        for item in REFUSAL_HTTP_STATUSES:
            if item.code == answer.refusal.code:
                status = item.status
                break
        rendered_answer = render_value(answer)
    elif isinstance(answer, SignedInAnswer):
        status = SERVICE_ANSWER_STATUS
        rendered_answer = render_value(answer, ("session_id", "csrf_value"))
    elif isinstance(answer, NewestBackupAnswer):
        status = SERVICE_ANSWER_STATUS
        if isinstance(answer.newest, NewestBackupFound):
            rendered_answer = render_value(answer.newest)
        elif isinstance(answer.newest, NoBackup):
            rendered_answer = render_value(answer.newest)
        elif isinstance(answer.newest, BackupsUnlisted):
            rendered_answer = render_value(answer.newest)
        else:
            rendered_answer = render_value(answer)
    else:
        status = SERVICE_ANSWER_STATUS
        rendered_answer = render_value(answer)

    page = (
        "<!doctype html><html><head><meta charset=\"" + escape(TEXT_ENCODING, quote=True)
        + "\"><title>Owner</title></head><body><nav>"
        + "".join(controls) + "</nav><main>" + rendered_answer + "</main></body></html>"
    )
    headers = [
        HeaderField(
            name=OWNER_CONTENT_SECURITY_POLICY_HEADER,
            value=OWNER_CONTENT_SECURITY_POLICY,
        )
    ]
    if isinstance(answer, SignedInAnswer):
        cookie = OWNER_SESSION_COOKIE_NAME + "=" + answer.session_id
        for attribute in OWNER_SESSION_COOKIE_ATTRIBUTES:
            cookie += OWNER_SET_COOKIE_ATTRIBUTE_SEPARATOR + attribute
        headers.append(HeaderField(name=OWNER_SET_COOKIE_HEADER, value=cookie))
    return HttpResponse(
        body=page.encode(TEXT_ENCODING),
        headers=tuple(headers),
        status=status,
    )


def _write_form_path(path: tuple[PathElement, ...]) -> str:
    parts = []
    for element in path:
        has_name = element.name is not None
        has_position = element.position is not None
        if has_name == has_position:
            raise ValueError("invalid path element")
        if element.name is not None:
            if OWNER_FORM_PATH_SEPARATOR in element.name:
                raise ValueError("invalid path element")
            parts.append(element.name)
        elif element.position is not None:
            if element.position < 0:
                raise ValueError("invalid path element")
            parts.append(str(element.position))
    return OWNER_FORM_PATH_SEPARATOR.join(parts)


def serve_owner_request(request: HttpRequest, body: ByteStream) -> HttpResponse:
    route = None
    for candidate in OWNER_ACTIONS:
        if candidate.method == request.method and candidate.path == request.path:
            route = candidate
            break

    def empty_values() -> OwnerValues:
        return OwnerValues(
            access_answer=None,
            confirm_action=None,
            customer=None,
            end_date=None,
            erase_before=None,
            erasure=None,
            file_digest=None,
            import_choices=None,
            list_choice=None,
            make_active=None,
            pointer=None,
            project=None,
            project_id=None,
            request_id=None,
            room_name=None,
            transition=None,
            upload_number=None,
        )

    upload_body = None
    if route is not None and route.action == OwnerAction.UPLOAD_IMPORT:
        content_type_values = [
            field.value
            for field in request.headers
            if field.name.lower() == CONTENT_TYPE_HEADER.lower()
        ]
        length_values = [
            field.value
            for field in request.headers
            if field.name.lower() == CONTENT_LENGTH_HEADER.lower()
        ]
        declared_length = None
        if len(length_values) == 1:
            declared_length = read_digits_text(length_values[0])
        content_type = content_type_values[0] if len(content_type_values) == 1 else None
        try:
            head = read_upload_head(body, content_type, declared_length)
        except Exception:
            head = UploadHead(
                csrf_value=None,
                delimiter=None,
                file_declared_length=None,
            )
        owner_request = OwnerRequest(
            action=route.action,
            confirmation_value=None,
            csrf_value=head.csrf_value,
            declared_length=head.file_declared_length,
            presented_credential=None,
            stated_version=None,
            target=None,
            values=empty_values(),
        )
        if head.delimiter is not None:
            upload_body = MultipartFileBody(body, head.delimiter)
    else:
        owner_request = _read_owner_request(request, body)

    cookie_headers = [
        field.value
        for field in request.headers
        if field.name.lower() == OWNER_COOKIE_HEADER.lower()
    ]
    session_values = []
    for cookie_header in cookie_headers:
        for item in cookie_header.split(";"):
            name, separator, value = item.strip().partition("=")
            if separator and name == OWNER_SESSION_COOKIE_NAME:
                session_values.append(value)
    session_id = session_values[0] if len(session_values) == 1 else None

    is_change = route.is_change if route is not None else False
    touches_upload = route.touches_upload if route is not None else False
    if (
        owner_request.action == OwnerAction.SHOW_CONFIRMATION
        and owner_request.values.confirm_action == ConfirmedAction.CONFIRM_IMPORT
    ):
        touches_upload = True

    admission = OwnerAdmission(
        csrf_value=owner_request.csrf_value,
        is_change=is_change,
        is_sign_out=owner_request.action == OwnerAction.SIGN_OUT,
        session_id=session_id,
        touches_upload=touches_upload,
    )
    answer = perform_owner_operation(admission, owner_request, upload_body)
    rendered_csrf = (
        answer.csrf_value
        if isinstance(answer, SignedInAnswer)
        else give_session_csrf(session_id)
    )
    return _render_owner_page(owner_request, answer, rendered_csrf)
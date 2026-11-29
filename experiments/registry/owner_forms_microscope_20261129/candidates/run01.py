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
    try:
        parts = text.split(OWNER_FORM_PATH_SEPARATOR)
        result = []
        for part in parts:
            position = read_digits_text(part)
            if position is None:
                result.append(PathElement(name=part, position=None))
            else:
                result.append(PathElement(name=None, position=position))
        return tuple(result)
    except Exception:
        return (PathElement(name=text, position=None),)


def _read_owner_request(request: HttpRequest, body: ByteStream) -> OwnerRequest:
    action = _matched_action(request)
    try:
        query_fields = _decode_form_bytes(request.query.encode(TEXT_ENCODING))
        target = _single_named_value(query_fields, OWNER_TARGET_PARAMETER, False)
        if request.method == "GET":
            fields = query_fields
        elif request.method == "POST":
            content_type = _header_value(request.headers, CONTENT_TYPE_HEADER)
            if content_type is None or content_type.split(";", 1)[0].strip() != OWNER_FORM_MEDIA_TYPE:
                fields = ()
            else:
                fields = _decode_form_bytes(_read_all(body))
        else:
            fields = ()

        csrf_value = _single_named_value(fields, OWNER_CSRF_FIELD, True)
        request_tree = {}
        values_tree = {}
        occupied = set()

        for field_name, field_text in fields:
            if field_name == OWNER_CSRF_FIELD:
                continue
            field_path = _read_form_path(field_name)
            row = _matching_form_row(field_path)
            if row is None:
                continue
            key = _path_key(field_path)
            if key in occupied:
                raise ValueError
            occupied.add(key)
            value = _read_form_value(field_text, row.reads_as)
            if row.carrier == OwnerFormCarrier.REQUEST:
                _place_path_value(request_tree, field_path, value)
            elif row.carrier == OwnerFormCarrier.VALUES:
                _place_path_value(values_tree, field_path, value)

        request_data = _empty_request_data(action)
        request_data["target"] = target
        request_data["csrf_value"] = csrf_value
        _merge_mapping(request_data, _finalize_tree(request_tree))
        values_data = _empty_values_data()
        _merge_mapping(values_data, _finalize_tree(values_tree))
        request_data["values"] = OwnerValues.model_validate(values_data)
        return OwnerRequest.model_validate(request_data)
    except Exception:
        return OwnerRequest.model_validate(_empty_request_data(action))


def _render_owner_page(
    request: OwnerRequest,
    answer: OperationAnswer,
    csrf_value: str | None,
) -> HttpResponse:
    status = SERVICE_ANSWER_STATUS
    headers = [
        HeaderField(
            name=OWNER_CONTENT_SECURITY_POLICY_HEADER,
            value=OWNER_CONTENT_SECURITY_POLICY,
        )
    ]

    if isinstance(answer, RefusedAnswer):
        for row in REFUSAL_HTTP_STATUSES:
            if row.code == answer.refusal.code:
                status = row.status
                break

    effective_csrf = csrf_value
    if isinstance(answer, SignedInAnswer):
        effective_csrf = answer.csrf_value
        cookie = OWNER_SESSION_COOKIE_NAME + "=" + answer.session_id
        for attribute in OWNER_SESSION_COOKIE_ATTRIBUTES:
            cookie += OWNER_SET_COOKIE_ATTRIBUTE_SEPARATOR + attribute
        headers.append(HeaderField(name=OWNER_SET_COOKIE_HEADER, value=cookie))

    parts = [
        "<!doctype html><html><head><meta charset=\"",
        escape(TEXT_ENCODING, quote=True),
        "\"><title>Owner</title></head><body>",
    ]

    if not isinstance(answer, SignedInAnswer):
        parts.append(_render_value(answer, (), _excluded_answer_fields(answer)))
    else:
        parts.append("<section><h1>signed_in</h1></section>")

    controls = []
    unauthenticated = (
        isinstance(answer, RefusedAnswer)
        and answer.refusal.code == RefusalCode.UNAUTHENTICATED
    )

    if isinstance(answer, SignedOutAnswer) or unauthenticated:
        controls.append((OwnerAction.SIGN_IN, None, {}, {}))
    else:
        for action_name in OWNER_NAVIGATION_ACTIONS:
            action = _owner_action_from_text(action_name)
            if action is not None:
                controls.append((action, None, {}, {}))
        controls.extend(_answer_controls(request, answer))

    for action, target, values, request_values in controls:
        parts.append(
            _render_control(
                action,
                target,
                values,
                request_values,
                effective_csrf,
                answer,
            )
        )

    parts.append("</body></html>")
    return HttpResponse(
        body="".join(parts).encode(TEXT_ENCODING),
        headers=tuple(headers),
        status=status,
    )


def _write_form_path(path: tuple[PathElement, ...]) -> str:
    parts = []
    for element in path:
        if (element.name is None) == (element.position is None):
            raise ValueError
        if element.name is not None:
            if OWNER_FORM_PATH_SEPARATOR in element.name:
                raise ValueError
            parts.append(element.name)
        else:
            if element.position is None or element.position < 0:
                raise ValueError
            parts.append(str(element.position))
    return OWNER_FORM_PATH_SEPARATOR.join(parts)


def serve_owner_request(request: HttpRequest, body: ByteStream) -> HttpResponse:
    route = _matched_route(request)
    action = None if route is None else route.action

    if action == OwnerAction.UPLOAD_IMPORT:
        try:
            content_type = _header_value(request.headers, CONTENT_TYPE_HEADER)
            length_text = _header_value(request.headers, CONTENT_LENGTH_HEADER)
            declared_length = (
                read_digits_text(length_text) if length_text is not None else None
            )
            head = read_upload_head(body, content_type, declared_length)
        except Exception:
            head = UploadHead(
                csrf_value=None,
                delimiter=None,
                file_declared_length=None,
            )
        owner_request = OwnerRequest.model_validate(
            {
                **_empty_request_data(action),
                "csrf_value": head.csrf_value,
                "declared_length": head.file_declared_length,
            }
        )
        upload_body = (
            MultipartFileBody(body, head.delimiter)
            if head.delimiter is not None
            else None
        )
    else:
        owner_request = _read_owner_request(request, body)
        upload_body = None

    session_id = _session_cookie(request.headers)
    touches_upload = False if route is None else route.touches_upload
    is_change = False if route is None else route.is_change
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


def _empty_values_data():
    return {
        "access_answer": None,
        "confirm_action": None,
        "customer": None,
        "end_date": None,
        "erase_before": None,
        "erasure": None,
        "file_digest": None,
        "import_choices": None,
        "list_choice": None,
        "make_active": None,
        "pointer": None,
        "project": None,
        "project_id": None,
        "request_id": None,
        "room_name": None,
        "transition": None,
        "upload_number": None,
    }


def _empty_request_data(action):
    return {
        "action": action,
        "confirmation_value": None,
        "csrf_value": None,
        "declared_length": None,
        "presented_credential": None,
        "stated_version": None,
        "target": None,
        "values": OwnerValues.model_validate(_empty_values_data()),
    }


def _matched_route(request):
    for row in OWNER_ACTIONS:
        if row.method == request.method and row.path == request.path:
            return row
    return None


def _matched_action(request):
    row = _matched_route(request)
    return None if row is None else row.action


def _header_values(headers, name):
    return tuple(field.value for field in headers if field.name.lower() == name.lower())


def _header_value(headers, name):
    values = _header_values(headers, name)
    return values[0] if len(values) == 1 else None


def _read_all(stream):
    chunks = []
    while True:
        chunk = stream.read(65536)
        if not isinstance(chunk, bytes):
            raise ValueError
        if not chunk:
            return b"".join(chunks)
        chunks.append(chunk)


def _decode_form_bytes(data):
    text = data.decode(TEXT_ENCODING, errors="strict")
    return tuple(
        parse_qsl(
            text,
            keep_blank_values=True,
            strict_parsing=False,
            encoding=TEXT_ENCODING,
            errors="strict",
        )
    )


def _single_named_value(fields, name, reject_duplicate):
    values = tuple(value for field_name, value in fields if field_name == name)
    if reject_duplicate and len(values) > 1:
        raise ValueError
    return values[0] if len(values) == 1 else None


def _path_key(path):
    return tuple(
        ("n", element.name)
        if element.name is not None
        else ("p", element.position)
        for element in path
    )


def _matching_form_row(path):
    matched = []
    for row in OWNER_FORM_FIELDS:
        schema = _read_form_path(row.name)
        if len(schema) != len(path):
            continue
        same = True
        for expected, actual in zip(schema, path):
            if expected.name == OWNER_FORM_POSITION_MARK:
                if actual.position is None:
                    same = False
                    break
            elif expected.name != actual.name or actual.position is not None:
                same = False
                break
        if same:
            matched.append(row)
    return matched[0] if len(matched) == 1 else None


def _read_form_value(text, kind):
    if kind == FormValueKind.TEXT:
        return text
    if kind == FormValueKind.INTEGER:
        value = read_digits_text(text)
        if value is None:
            raise ValueError
        return value
    if kind == FormValueKind.BOOLEAN:
        if text == "true":
            return True
        if text == "false":
            return False
        raise ValueError
    if kind == FormValueKind.MEMBER:
        return text
    raise ValueError


def _place_path_value(root, path, value):
    current = root
    for index, element in enumerate(path):
        final = index == len(path) - 1
        if element.name is not None:
            if not isinstance(current, dict):
                raise ValueError
            if final:
                if element.name in current:
                    raise ValueError
                current[element.name] = value
            else:
                following = path[index + 1]
                wanted = [] if following.position is not None else {}
                if element.name not in current:
                    current[element.name] = wanted
                current = current[element.name]
        else:
            if element.position is None or not isinstance(current, list):
                raise ValueError
            while len(current) <= element.position:
                current.append(None)
            if final:
                if current[element.position] is not None:
                    raise ValueError
                current[element.position] = value
            else:
                following = path[index + 1]
                wanted = [] if following.position is not None else {}
                if current[element.position] is None:
                    current[element.position] = wanted
                current = current[element.position]


def _finalize_tree(value):
    if isinstance(value, list):
        if any(item is None for item in value):
            raise ValueError
        return tuple(_finalize_tree(item) for item in value)
    if isinstance(value, dict):
        return {key: _finalize_tree(item) for key, item in value.items()}
    return value


def _merge_mapping(target, source):
    if not isinstance(source, dict):
        raise ValueError
    for key, value in source.items():
        target[key] = value


def _session_cookie(headers):
    cookie_headers = _header_values(headers, OWNER_COOKIE_HEADER)
    found = []
    for header in cookie_headers:
        for component in header.split(";"):
            component = component.strip()
            if "=" not in component:
                continue
            name, value = component.split("=", 1)
            if name.strip() == OWNER_SESSION_COOKIE_NAME:
                found.append(value)
    return found[0] if len(found) == 1 else None


def _excluded_answer_fields(answer):
    if isinstance(answer, SignedInAnswer):
        return ("session_id", "csrf_value")
    return ()


def _render_value(value, path, excluded):
    if value is None:
        return "<span></span>"
    if isinstance(value, Enum):
        return "<span>" + escape(str(value.value)) + "</span>"
    if isinstance(value, bool):
        return "<span>" + ("true" if value else "false") + "</span>"
    if isinstance(value, (str, int, Decimal, date, datetime)):
        return "<span>" + escape(_scalar_text(value)) + "</span>"
    if isinstance(value, tuple):
        return "<ol>" + "".join(
            "<li>" + _render_value(item, path + (PathElement(name=None, position=index),), ()) + "</li>"
            for index, item in enumerate(value)
        ) + "</ol>"
    items = model_items(value)
    if items is None:
        return "<span>" + escape(str(value)) + "</span>"
    rendered = ["<section>"]
    for name, item in items:
        if name in excluded:
            continue
        field_path = path + (PathElement(name=name, position=None),)
        rendered.extend(
            (
                "<div data-field=\"",
                escape(_write_form_path(field_path), quote=True),
                "\"><strong>",
                escape(name),
                "</strong>",
                _render_value(item, field_path, ()),
                "</div>",
            )
        )
    rendered.append("</section>")
    return "".join(rendered)


def _scalar_text(value):
    if isinstance(value, Enum):
        return str(value.value)
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, datetime):
        return value.isoformat()
    if isinstance(value, date):
        return value.isoformat()
    return str(value)


def _owner_action_from_text(text):
    for action in OwnerAction:
        if action.value == text:
            return action
    return None


def _plain(value):
    if value is None:
        return None
    if isinstance(value, Enum):
        return value.value
    if isinstance(value, (str, int, bool, Decimal, date, datetime)):
        return value
    if isinstance(value, tuple):
        return tuple(_plain(item) for item in value)
    items = model_items(value)
    if items is None:
        return value
    return {name: _plain(item) for name, item in items}


def _field_value(value, name):
    items = model_items(value)
    if items is None:
        return None
    for field_name, field_value in items:
        if field_name == name:
            return field_value
    return None


def _answer_controls(request, answer):
    controls = []
    if isinstance(answer, ProjectListAnswer):
        controls.append((OwnerAction.CREATE_PROJECT, None, {}, {}))
        for item in answer.items:
            controls.append(
                (
                    OwnerAction.READ_PROJECT,
                    item.project_id,
                    {"project_id": item.project_id},
                    {},
                )
            )
    elif isinstance(answer, ProjectCardAnswer):
        card = answer.card
        if isinstance(card, ProjectCard):
            project_values = {
                "display_name": card.display_name,
                "alias": card.alias,
                "customer_ref": card.customer_ref,
                "address": card.object_facts.address,
                "object_kind": card.object_facts.object_kind,
                "floor_area": card.object_facts.floor_area_m2,
                "rooms_count": card.object_facts.rooms_count,
                "floor": card.object_facts.floor,
            }
            controls.append(
                (
                    OwnerAction.CORRECT_PROJECT,
                    card.project_id,
                    {"project": project_values},
                    {"stated_version": card.revision},
                )
            )
            controls.append(
                (
                    OwnerAction.ADD_ROOM,
                    card.project_id,
                    {"project_id": card.project_id},
                    {"stated_version": card.revision},
                )
            )
            controls.append(
                (
                    OwnerAction.LIST_POINTERS,
                    card.project_id,
                    {"project_id": card.project_id},
                    {},
                )
            )
            for row in PROJECT_STATUS_CONFIRMATIONS:
                if row.status == card.status:
                    values = {
                        "confirm_action": row.confirm_action,
                        "project_id": card.project_id,
                    }
                    if row.confirm_action == ConfirmedAction.ERASE_PROJECT:
                        values["erasure"] = ProjectErasure.ANONYMISE
                    controls.append(
                        (
                            OwnerAction.SHOW_CONFIRMATION,
                            card.project_id,
                            values,
                            {"stated_version": card.revision},
                        )
                    )
                    break
        elif isinstance(card, AnonymisedProject):
            controls.append(
                (
                    OwnerAction.LIST_POINTERS,
                    card.project_id,
                    {"project_id": card.project_id},
                    {},
                )
            )
    elif isinstance(answer, PointersAnswer):
        controls.append(
            (
                OwnerAction.PUBLISH_POINTER,
                request.target,
                {"project_id": request.target},
                {},
            )
        )
        for pointer in answer.pointers:
            if pointer.status == PointerStatus.PUBLISHED:
                controls.append(
                    (
                        OwnerAction.WITHDRAW_POINTER,
                        pointer.pointer_id,
                        {"project_id": pointer.project_id},
                        {"stated_version": pointer.version},
                    )
                )
    elif isinstance(answer, CustomerListAnswer):
        controls.append((OwnerAction.RECORD_CUSTOMER, None, {}, {}))
        for item in answer.items:
            controls.append(
                (
                    OwnerAction.READ_CUSTOMER,
                    item.customer_ref,
                    {},
                    {},
                )
            )
    elif isinstance(answer, CustomerAnswer) and isinstance(answer.customer, CustomerDetail):
        customer = answer.customer
        controls.append(
            (
                OwnerAction.CORRECT_CUSTOMER,
                customer.customer_ref,
                {"customer": _plain(customer)},
                {"stated_version": customer.revision},
            )
        )
        for transition in CustomerTransition:
            controls.append(
                (
                    OwnerAction.MARK_CUSTOMER,
                    customer.customer_ref,
                    {"transition": transition},
                    {"stated_version": customer.revision},
                )
            )
        controls.append(
            (
                OwnerAction.ERASE_CUSTOMER,
                customer.customer_ref,
                {},
                {"stated_version": customer.revision},
            )
        )
    elif isinstance(answer, SessionListAnswer):
        for item in answer.items:
            controls.append(
                (
                    OwnerAction.READ_SESSION,
                    item.access.session_id,
                    {},
                    {},
                )
            )
    elif isinstance(answer, SessionAccessAnswer):
        access = answer.access
        if access.request_pending:
            controls.append(
                (
                    OwnerAction.ANSWER_ACCESS_REQUEST,
                    access.session_id,
                    {"access_answer": {"answer_kind": "decline"}},
                    {"stated_version": access.access_version},
                )
            )
            controls.append(
                (
                    OwnerAction.ANSWER_ACCESS_REQUEST,
                    access.session_id,
                    {"access_answer": {"answer_kind": "grant"}},
                    {"stated_version": access.access_version},
                )
            )
        controls.append(
            (
                OwnerAction.GRANT_PROJECT,
                access.session_id,
                {},
                {"stated_version": access.access_version},
            )
        )
        for project_id in access.granted_project_ids:
            controls.append(
                (
                    OwnerAction.SET_ACTIVE_PROJECT,
                    access.session_id,
                    {"project_id": project_id, "make_active": True},
                    {"stated_version": access.access_version},
                )
            )
            controls.append(
                (
                    OwnerAction.REVOKE_PROJECT,
                    access.session_id,
                    {"project_id": project_id},
                    {"stated_version": access.access_version},
                )
            )
        controls.append(
            (
                OwnerAction.SET_ACTIVE_PROJECT,
                access.session_id,
                {"make_active": False},
                {"stated_version": access.access_version},
            )
        )
        controls.append(
            (
                OwnerAction.END_SESSION,
                access.session_id,
                {},
                {"stated_version": access.access_version},
            )
        )
    elif isinstance(answer, AuditViewAnswer):
        controls.append(
            (
                OwnerAction.SHOW_CONFIRMATION,
                None,
                {"confirm_action": ConfirmedAction.ERASE_AUDIT_ENTRIES},
                {},
            )
        )
    elif isinstance(answer, ImportUploadAnswer):
        picks = tuple(
            {
                "project_id": project.project_id,
                "display_name": None,
                "alias": None,
            }
            for project in answer.projects
        )
        base = {
            "upload_number": answer.upload_number,
            "file_digest": answer.file_digest,
        }
        controls.append(
            (
                OwnerAction.SHOW_IMPORT_MAPPING,
                None,
                {**base, "import_choices": {"picks": picks, "customers": ()}},
                {},
            )
        )
        for pick in picks:
            controls.append(
                (
                    OwnerAction.SHOW_IMPORT_MAPPING,
                    None,
                    {
                        **base,
                        "import_choices": {"picks": (pick,), "customers": ()},
                    },
                    {},
                )
            )
    elif isinstance(answer, ImportMappingAnswer):
        mapping = answer.mapping
        picks = tuple(
            {
                "project_id": project.project_id,
                "display_name": project.display_name,
                "alias": project.alias,
            }
            for project in mapping.projects
        )
        customers = tuple(
            {
                "v1_value": customer.v1_value,
                "name": customer.name,
                "customer_kind": customer.customer_kind,
                "is_tax_id": customer.is_tax_id,
            }
            for customer in mapping.customers
        )
        base = {
            "file_digest": answer.file_digest,
            "import_choices": {"picks": picks, "customers": customers},
        }
        controls.append((OwnerAction.SHOW_IMPORT_MAPPING, None, base, {}))
        if len(picks) > 1:
            for index in range(len(picks)):
                controls.append(
                    (
                        OwnerAction.SHOW_IMPORT_MAPPING,
                        None,
                        {
                            "file_digest": answer.file_digest,
                            "import_choices": {
                                "picks": picks[:index] + picks[index + 1 :],
                                "customers": customers,
                            },
                        },
                        {},
                    )
                )
        if mapping.clean:
            controls.append(
                (
                    OwnerAction.SHOW_CONFIRMATION,
                    None,
                    {
                        "confirm_action": ConfirmedAction.CONFIRM_IMPORT,
                        "file_digest": request.values.file_digest,
                        "upload_number": request.values.upload_number,
                        "import_choices": request.values.import_choices,
                    },
                    {},
                )
            )
    elif isinstance(answer, ConfirmationStepAnswer):
        action = None
        for row in CONFIRMED_OWNER_ACTIONS:
            if row.confirm_action == answer.action:
                action = row.owner_action
                break
        if action is not None:
            inputs = _plain(answer.inputs)
            values = {}
            if isinstance(inputs, dict):
                for name, value in inputs.items():
                    if name != "input_kind" and name in _empty_values_data():
                        values[name] = value
            controls.append(
                (
                    action,
                    answer.target,
                    values,
                    {
                        "stated_version": answer.shown_version,
                        "confirmation_value": answer.confirmation_value,
                    },
                )
            )
    return controls


def _route_for_action(action):
    for row in OWNER_ACTIONS:
        if row.action == action:
            return row
    return None


def _control_kind(action):
    for row in OWNER_ACTION_CONTROLS:
        if row.action == action:
            return row.control
    return None


def _effective_field_action(action, values):
    if action != OwnerAction.SHOW_CONFIRMATION:
        return action
    confirm_action = values.get("confirm_action")
    for row in CONFIRMED_OWNER_ACTIONS:
        if row.confirm_action == confirm_action:
            return row.owner_action
    return action


def _allowed_action_fields(action, values):
    effective = _effective_field_action(action, values)
    return tuple(row for row in OWNER_ACTION_FIELDS if row.action == effective)


def _lookup_plain_path(value, path):
    current = value
    for element in path:
        if element.name is not None:
            if isinstance(current, dict):
                if element.name not in current:
                    return None
                current = current[element.name]
            else:
                items = model_items(current)
                if items is None:
                    return None
                found = False
                for name, item in items:
                    if name == element.name:
                        current = item
                        found = True
                        break
                if not found:
                    return None
        else:
            if element.position is None or not isinstance(current, tuple):
                return None
            if element.position >= len(current):
                return None
            current = current[element.position]
    return current


def _expand_schema_paths(schema, value):
    paths = []

    def walk(index, current, built):
        if index == len(schema):
            paths.append((tuple(built), current))
            return
        element = schema[index]
        if element.name == OWNER_FORM_POSITION_MARK:
            if isinstance(current, tuple):
                for position, item in enumerate(current):
                    walk(
                        index + 1,
                        item,
                        built + [PathElement(name=None, position=position)],
                    )
            return
        next_value = None
        if isinstance(current, dict):
            next_value = current.get(element.name)
        else:
            items = model_items(current)
            if items is not None:
                for name, item in items:
                    if name == element.name:
                        next_value = item
                        break
        walk(
            index + 1,
            next_value,
            built + [PathElement(name=element.name, position=None)],
        )

    walk(0, value, [])
    return tuple(paths)


def _form_row_for_schema_name(name):
    for row in OWNER_FORM_FIELDS:
        if row.name == name:
            return row
    return None


def _render_control(action, target, values, request_values, csrf_value, answer):
    route = _route_for_action(action)
    kind = _control_kind(action)
    if route is None or kind is None:
        return ""

    value_root = values
    fields = []
    for action_field in _allowed_action_fields(action, values):
        row = _form_row_for_schema_name(action_field.field)
        if row is None:
            continue
        schema = _read_form_path(row.name)
        expanded = _expand_schema_paths(schema, value_root)
        if not expanded and OWNER_FORM_POSITION_MARK not in row.name:
            expanded = ((schema, _lookup_plain_path(value_root, schema)),)
        for path, shown in expanded:
            fields.append((row, path, shown, action_field.source))

    if action == OwnerAction.CREATE_PROJECT:
        for index, (row, path, shown, source) in enumerate(fields):
            if path and path[-1].name == "request_id" and shown is None:
                fields[index] = (row, path, mint_identity(), source)

    for row in OWNER_FORM_FIELDS:
        if row.carrier != OwnerFormCarrier.REQUEST:
            continue
        schema = _read_form_path(row.name)
        shown = _lookup_plain_path(request_values, schema)
        if shown is not None:
            fields.append((row, schema, shown, OwnerFormSource.PAGE))

    parameters = []
    if target is not None:
        parameters.append((OWNER_TARGET_PARAMETER, _scalar_text(target)))

    if kind == OwnerControlKind.LINK:
        for row, path, shown, source in fields:
            if shown is not None:
                parameters.append((_write_form_path(path), _scalar_text(shown)))
        href = route.path
        if parameters:
            href += "?" + urlencode(parameters, encoding=TEXT_ENCODING)
        return (
            "<a href=\""
            + escape(href, quote=True)
            + "\">"
            + escape(action.value)
            + "</a>"
        )

    action_url = route.path
    if parameters:
        action_url += "?" + urlencode(parameters, encoding=TEXT_ENCODING)

    enctype = ""
    if route.touches_upload:
        enctype = " enctype=\"multipart/form-data\""

    rendered = [
        "<form method=\"",
        escape(route.method.lower(), quote=True),
        "\" action=\"",
        escape(action_url, quote=True),
        "\"",
        enctype,
        ">",
    ]

    if route.is_change and csrf_value is not None:
        rendered.extend(
            (
                "<input type=\"hidden\" name=\"",
                escape(OWNER_CSRF_FIELD, quote=True),
                "\" value=\"",
                escape(csrf_value, quote=True),
                "\">",
            )
        )

    for row, path, shown, source in fields:
        rendered.append(_render_form_field(row, path, shown, source))

    if route.touches_upload:
        rendered.append("<input type=\"file\" name=\"file\">")

    rendered.extend(
        (
            "<button type=\"submit\">",
            escape(action.value),
            "</button></form>",
        )
    )
    return "".join(rendered)


def _render_form_field(row, path, shown, source):
    name = escape(_write_form_path(path), quote=True)
    text = "" if shown is None else _scalar_text(shown)

    if source == OwnerFormSource.PAGE:
        return (
            "<input type=\"hidden\" name=\""
            + name
            + "\" value=\""
            + escape(text, quote=True)
            + "\">"
        )

    if row.reads_as == FormValueKind.BOOLEAN:
        selected_true = " selected" if shown is True else ""
        selected_false = " selected" if shown is not True else ""
        return (
            "<select name=\""
            + name
            + "\"><option value=\"false\""
            + selected_false
            + ">false</option><option value=\"true\""
            + selected_true
            + ">true</option></select>"
        )

    if row.reads_as == FormValueKind.MEMBER and isinstance(shown, Enum):
        enum_type = type(shown)
        options = []
        for member in enum_type:
            selected = " selected" if member == shown else ""
            options.append(
                "<option value=\""
                + escape(str(member.value), quote=True)
                + "\""
                + selected
                + ">"
                + escape(str(member.value))
                + "</option>"
            )
        return "<select name=\"" + name + "\">" + "".join(options) + "</select>"

    input_type = "number" if row.reads_as == FormValueKind.INTEGER else "text"
    return (
        "<input type=\""
        + input_type
        + "\" name=\""
        + name
        + "\" value=\""
        + escape(text, quote=True)
        + "\">"
    )
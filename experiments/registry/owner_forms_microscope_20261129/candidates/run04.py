from datetime import date, datetime
from decimal import Decimal
from enum import Enum
from html import escape
from urllib.parse import parse_qsl, quote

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
    path = []
    for part in parts:
        position = read_digits_text(part)
        if position is None:
            path.append(PathElement(name=part, position=None))
        else:
            path.append(PathElement(name=None, position=position))
    return tuple(path)


def _read_owner_request(request: HttpRequest, body: ByteStream) -> OwnerRequest:
    action = _matched_action(request)
    empty = _empty_owner_request(action)
    try:
        query_fields = _decode_form(request.query.encode(TEXT_ENCODING))
        target_values = tuple(value for name, value in query_fields if name == OWNER_TARGET_PARAMETER)
        target = target_values[0] if target_values else None
        if request.method == "GET":
            fields = query_fields
        elif request.method == "POST":
            content_type = _header_value(request.headers, CONTENT_TYPE_HEADER)
            if content_type is None or content_type.split(";", 1)[0].strip().lower() != OWNER_FORM_MEDIA_TYPE.lower():
                fields = ()
            else:
                fields = _decode_form(_read_all(body))
        else:
            fields = ()

        csrf_values = tuple(value for name, value in fields if name == OWNER_CSRF_FIELD)
        if len(csrf_values) > 1:
            return empty

        request_values = {
            "confirmation_value": None,
            "declared_length": None,
            "presented_credential": None,
            "stated_version": None,
        }
        values_tree = {}
        used_paths = set()

        for raw_name, text in fields:
            if raw_name == OWNER_CSRF_FIELD or raw_name == OWNER_TARGET_PARAMETER:
                continue
            path = _read_form_path(raw_name)
            row = _field_row(path)
            if row is None:
                continue
            key = _path_key(path)
            if key in used_paths:
                return empty
            used_paths.add(key)
            value = _read_field_value(row.reads_as, text)
            if row.carrier == OwnerFormCarrier.REQUEST:
                if len(path) != 1 or path[0].name not in request_values:
                    return empty
                request_values[path[0].name] = value
            elif row.carrier == OwnerFormCarrier.VALUES:
                _insert_path(values_tree, path, value)
            else:
                return empty

        values = OwnerValues(**_materialise(values_tree))
        return OwnerRequest(
            action=action,
            confirmation_value=request_values["confirmation_value"],
            csrf_value=csrf_values[0] if csrf_values else None,
            declared_length=request_values["declared_length"],
            presented_credential=request_values["presented_credential"],
            stated_version=request_values["stated_version"],
            target=target,
            values=values,
        )
    except Exception:
        return empty


def _render_owner_page(request: OwnerRequest, answer: OperationAnswer, csrf_value: str | None) -> HttpResponse:
    status = SERVICE_ANSWER_STATUS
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

    unauthenticated = False
    if isinstance(answer, RefusedAnswer):
        for row in REFUSAL_HTTP_STATUSES:
            if row.code == answer.refusal.code:
                status = row.status
                break
        unauthenticated = answer.refusal.code == RefusalCode.UNAUTHENTICATED

    controls = []
    if isinstance(answer, SignedOutAnswer) or unauthenticated:
        controls.append((OwnerAction.SIGN_IN, None, {}, None, None))
    else:
        for action_name in OWNER_NAVIGATION_ACTIONS:
            action = _owner_action_from_text(action_name)
            if action is not None:
                controls.append((action, None, {}, None, None))
        controls.extend(_answer_controls(request, answer))

    pieces = ["<!doctype html><html><head><meta charset=\""]
    pieces.append(escape(TEXT_ENCODING, quote=True))
    pieces.append("\"><title>Owner</title></head><body><nav>")
    for action, target, carried, stated_version, confirmation_value in controls:
        pieces.append(
            _render_control(
                action,
                target,
                carried,
                stated_version,
                confirmation_value,
                csrf_value,
                answer,
            )
        )
    pieces.append("</nav><main>")
    if not isinstance(answer, SignedInAnswer):
        pieces.append(_render_value(answer, ()))
    else:
        pieces.append("<section><h1>signed_in</h1></section>")
    pieces.append("</main></body></html>")
    return HttpResponse(
        body="".join(pieces).encode(TEXT_ENCODING),
        headers=tuple(headers),
        status=status,
    )


def _write_form_path(path: tuple[PathElement, ...]) -> str:
    parts = []
    for element in path:
        if (element.name is None) == (element.position is None):
            raise ValueError("invalid form path")
        if element.position is not None:
            if element.position < 0:
                raise ValueError("invalid form path")
            parts.append(str(element.position))
        else:
            if OWNER_FORM_PATH_SEPARATOR in element.name:
                raise ValueError("invalid form path")
            parts.append(element.name)
    return OWNER_FORM_PATH_SEPARATOR.join(parts)


def serve_owner_request(request: HttpRequest, body: ByteStream) -> HttpResponse:
    route = _matched_route(request)
    upload_body = None
    if route is not None and route.action == OwnerAction.UPLOAD_IMPORT:
        try:
            declared = _header_value(request.headers, CONTENT_LENGTH_HEADER)
            declared_length = read_digits_text(declared) if declared is not None else None
            head = read_upload_head(
                body,
                _header_value(request.headers, CONTENT_TYPE_HEADER),
                declared_length,
            )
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
            values=_empty_values(),
        )
        if head.delimiter is not None:
            upload_body = MultipartFileBody(body, head.delimiter)
    else:
        owner_request = _read_owner_request(request, body)

    session_ids = _cookie_values(request.headers, OWNER_SESSION_COOKIE_NAME)
    session_id = session_ids[0] if len(session_ids) == 1 else None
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


def _empty_values() -> OwnerValues:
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


def _empty_owner_request(action: OwnerAction | None) -> OwnerRequest:
    return OwnerRequest(
        action=action,
        confirmation_value=None,
        csrf_value=None,
        declared_length=None,
        presented_credential=None,
        stated_version=None,
        target=None,
        values=_empty_values(),
    )


def _matched_route(request: HttpRequest):
    for row in OWNER_ACTIONS:
        if row.method == request.method and row.path == request.path:
            return row
    return None


def _matched_action(request: HttpRequest) -> OwnerAction | None:
    row = _matched_route(request)
    return row.action if row is not None else None


def _header_value(headers: tuple[HeaderField, ...], name: str) -> str | None:
    values = tuple(field.value for field in headers if field.name.lower() == name.lower())
    return values[0] if len(values) == 1 else None


def _read_all(body: ByteStream) -> bytes:
    chunks = []
    while True:
        chunk = body.read(65536)
        if not chunk:
            return b"".join(chunks)
        chunks.append(chunk)


def _decode_form(data: bytes) -> tuple[tuple[str, str], ...]:
    text = data.decode(TEXT_ENCODING, "strict")
    _validate_percent_encoding(text)
    return tuple(
        parse_qsl(
            text,
            keep_blank_values=True,
            strict_parsing=False,
            encoding=TEXT_ENCODING,
            errors="strict",
        )
    )


def _validate_percent_encoding(text: str) -> None:
    digits = "0123456789abcdefABCDEF"
    position = 0
    while position < len(text):
        if text[position] == "%":
            if (
                position + 2 >= len(text)
                or text[position + 1] not in digits
                or text[position + 2] not in digits
            ):
                raise ValueError("invalid percent encoding")
            position += 3
        else:
            position += 1


def _field_row(path: tuple[PathElement, ...]):
    for row in OWNER_FORM_FIELDS:
        pattern = _read_form_path(row.name)
        if len(pattern) != len(path):
            continue
        matched = True
        for expected, actual in zip(pattern, path):
            if expected.name == OWNER_FORM_POSITION_MARK:
                if actual.position is None:
                    matched = False
                    break
            elif expected.name != actual.name or actual.position is not None:
                matched = False
                break
        if matched:
            return row
    return None


def _path_key(path: tuple[PathElement, ...]) -> tuple[tuple[str | None, int | None], ...]:
    return tuple((element.name, element.position) for element in path)


def _read_field_value(kind: FormValueKind, text: str):
    if kind == FormValueKind.TEXT:
        return text
    if kind == FormValueKind.INTEGER:
        value = read_digits_text(text)
        if value is None:
            raise ValueError("invalid integer")
        return value
    if kind == FormValueKind.BOOLEAN:
        if text == "true":
            return True
        if text == "false":
            return False
        raise ValueError("invalid boolean")
    if kind == FormValueKind.MEMBER:
        return text
    raise ValueError("invalid field kind")


def _insert_path(tree: dict, path: tuple[PathElement, ...], value) -> None:
    current = tree
    for index, element in enumerate(path):
        final = index == len(path) - 1
        key = element.name if element.name is not None else element.position
        if final:
            if key in current:
                raise ValueError("duplicate path")
            current[key] = value
        else:
            existing = current.get(key)
            if existing is None:
                existing = {}
                current[key] = existing
            if not isinstance(existing, dict):
                raise ValueError("path collision")
            current = existing


def _materialise(value):
    if not isinstance(value, dict):
        return value
    if not value:
        return {}
    integer_keys = tuple(key for key in value if isinstance(key, int))
    string_keys = tuple(key for key in value if isinstance(key, str))
    if integer_keys and string_keys:
        raise ValueError("mixed path")
    if integer_keys:
        positions = sorted(integer_keys)
        if positions != list(range(len(positions))):
            raise ValueError("tuple gap")
        return tuple(_materialise(value[position]) for position in positions)
    return {key: _materialise(item) for key, item in value.items()}


def _cookie_values(headers: tuple[HeaderField, ...], name: str) -> tuple[str, ...]:
    found = []
    for header in headers:
        if header.name.lower() != OWNER_COOKIE_HEADER.lower():
            continue
        for part in header.value.split(";"):
            pair = part.strip().split("=", 1)
            if len(pair) == 2 and pair[0].strip() == name:
                found.append(pair[1].strip())
    return tuple(found)


def _owner_action_from_text(text: str) -> OwnerAction | None:
    for action in OwnerAction:
        if action.value == text:
            return action
    return None


def _answer_controls(
    request: OwnerRequest,
    answer: OperationAnswer,
) -> list[tuple[OwnerAction, str | None, dict, int | None, str | None]]:
    controls = []
    if isinstance(answer, ProjectListAnswer):
        controls.append((OwnerAction.CREATE_PROJECT, None, {}, None, None))
        for item in answer.items:
            controls.append((OwnerAction.READ_PROJECT, item.project_id, {}, None, None))
    elif isinstance(answer, ProjectCardAnswer):
        if isinstance(answer.card, ProjectCard):
            controls.extend(
                [
                    (
                        OwnerAction.CORRECT_PROJECT,
                        answer.card.project_id,
                        {},
                        answer.card.revision,
                        None,
                    ),
                    (
                        OwnerAction.ADD_ROOM,
                        answer.card.project_id,
                        {},
                        answer.card.revision,
                        None,
                    ),
                    (
                        OwnerAction.LIST_POINTERS,
                        answer.card.project_id,
                        {},
                        None,
                        None,
                    ),
                ]
            )
            for row in PROJECT_STATUS_CONFIRMATIONS:
                if row.status == answer.card.status:
                    carried = {"confirm_action": row.confirm_action}
                    if row.confirm_action == ConfirmedAction.ERASE_PROJECT:
                        carried["erasure"] = ProjectErasure.ANONYMISE
                    controls.append(
                        (
                            OwnerAction.SHOW_CONFIRMATION,
                            answer.card.project_id,
                            carried,
                            answer.card.revision,
                            None,
                        )
                    )
                    break
        elif isinstance(answer.card, AnonymisedProject):
            controls.append(
                (
                    OwnerAction.LIST_POINTERS,
                    answer.card.project_id,
                    {},
                    None,
                    None,
                )
            )
    elif isinstance(answer, PointersAnswer):
        controls.append((OwnerAction.PUBLISH_POINTER, request.target, {}, None, None))
        for pointer in answer.pointers:
            if pointer.status == PointerStatus.PUBLISHED:
                controls.append(
                    (
                        OwnerAction.WITHDRAW_POINTER,
                        pointer.pointer_id,
                        {},
                        pointer.version,
                        None,
                    )
                )
    elif isinstance(answer, CustomerListAnswer):
        controls.append((OwnerAction.RECORD_CUSTOMER, None, {}, None, None))
        for item in answer.items:
            controls.append(
                (
                    OwnerAction.READ_CUSTOMER,
                    item.customer_ref,
                    {},
                    None,
                    None,
                )
            )
    elif isinstance(answer, CustomerAnswer) and isinstance(answer.customer, CustomerDetail):
        controls.append(
            (
                OwnerAction.CORRECT_CUSTOMER,
                answer.customer.customer_ref,
                {},
                answer.customer.revision,
                None,
            )
        )
        for transition in CustomerTransition:
            controls.append(
                (
                    OwnerAction.MARK_CUSTOMER,
                    answer.customer.customer_ref,
                    {"transition": transition},
                    answer.customer.revision,
                    None,
                )
            )
        controls.append(
            (
                OwnerAction.ERASE_CUSTOMER,
                answer.customer.customer_ref,
                {},
                answer.customer.revision,
                None,
            )
        )
    elif isinstance(answer, SessionListAnswer):
        for item in answer.items:
            controls.append(
                (
                    OwnerAction.READ_SESSION,
                    item.access.session_id,
                    {},
                    None,
                    None,
                )
            )
    elif isinstance(answer, SessionAccessAnswer):
        access = answer.access
        if access.request_pending:
            controls.append(
                (
                    OwnerAction.ANSWER_ACCESS_REQUEST,
                    access.session_id,
                    {"access_answer": "decline"},
                    access.access_version,
                    None,
                )
            )
            controls.append(
                (
                    OwnerAction.ANSWER_ACCESS_REQUEST,
                    access.session_id,
                    {"access_answer": "grant"},
                    access.access_version,
                    None,
                )
            )
        controls.append(
            (
                OwnerAction.GRANT_PROJECT,
                access.session_id,
                {},
                access.access_version,
                None,
            )
        )
        for project_id in access.granted_project_ids:
            controls.append(
                (
                    OwnerAction.SET_ACTIVE_PROJECT,
                    access.session_id,
                    {"project_id": project_id, "make_active": True},
                    access.access_version,
                    None,
                )
            )
            controls.append(
                (
                    OwnerAction.REVOKE_PROJECT,
                    access.session_id,
                    {"project_id": project_id},
                    access.access_version,
                    None,
                )
            )
        controls.append(
            (
                OwnerAction.SET_ACTIVE_PROJECT,
                access.session_id,
                {"make_active": False},
                access.access_version,
                None,
            )
        )
        controls.append(
            (
                OwnerAction.END_SESSION,
                access.session_id,
                {},
                access.access_version,
                None,
            )
        )
    elif isinstance(answer, AuditViewAnswer):
        controls.append(
            (
                OwnerAction.SHOW_CONFIRMATION,
                None,
                {"confirm_action": ConfirmedAction.ERASE_AUDIT_ENTRIES},
                None,
                None,
            )
        )
    elif isinstance(answer, ConfirmationStepAnswer):
        for row in CONFIRMED_OWNER_ACTIONS:
            if row.confirm_action == answer.action:
                controls.append(
                    (
                        row.owner_action,
                        answer.target,
                        _model_to_tree(answer.inputs, True),
                        answer.shown_version,
                        answer.confirmation_value,
                    )
                )
                break
    return controls


def _render_control(
    action: OwnerAction,
    target: str | None,
    carried: dict,
    stated_version: int | None,
    confirmation_value: str | None,
    csrf_value: str | None,
    answer: OperationAnswer,
) -> str:
    route = None
    control_kind = None
    for row in OWNER_ACTIONS:
        if row.action == action:
            route = row
            break
    for row in OWNER_ACTION_CONTROLS:
        if row.action == action:
            control_kind = row.control
            break
    if route is None or control_kind is None:
        return ""

    query = ""
    if target is not None:
        query = "?" + quote(OWNER_TARGET_PARAMETER, safe="") + "=" + quote(
            _text_value(target), safe=""
        )
    label = escape(action.value)

    if control_kind == OwnerControlKind.LINK:
        return (
            "<a href=\""
            + escape(route.path + query, quote=True)
            + "\">"
            + label
            + "</a>"
        )

    fields = []
    if route.is_change and csrf_value is not None:
        fields.append(_hidden(OWNER_CSRF_FIELD, csrf_value))
    if stated_version is not None:
        row = _request_field_row("stated_version")
        if row is not None:
            fields.append(_hidden(row.name, stated_version))
    if confirmation_value is not None:
        row = _request_field_row("confirmation_value")
        if row is not None:
            fields.append(_hidden(row.name, confirmation_value))

    effective_action = action
    if action == OwnerAction.SHOW_CONFIRMATION:
        confirm_action = carried.get("confirm_action")
        for row in CONFIRMED_OWNER_ACTIONS:
            if row.confirm_action == confirm_action:
                effective_action = row.owner_action
                break

    for action_field in OWNER_ACTION_FIELDS:
        if action_field.action != effective_action:
            continue
        form_row = _named_form_row(action_field.field)
        if form_row is None:
            continue
        values = _values_for_pattern(carried, _read_form_path(form_row.name))
        if not values:
            values = (((), _projected_value(answer, action, form_row.name)),)
        for positions, value in values:
            name = _instantiate_name(form_row.name, positions)
            if action_field.source == OwnerFormSource.PAGE:
                if value is not None:
                    fields.append(_hidden(name, value))
            elif action_field.source == OwnerFormSource.OWNER:
                fields.append(_owner_input(name, form_row.reads_as, value))

    if action == OwnerAction.CREATE_PROJECT:
        row = _value_field_row("request_id")
        if row is not None:
            fields.append(_hidden(row.name, mint_identity()))

    return (
        "<form method=\""
        + escape(route.method.lower(), quote=True)
        + "\" action=\""
        + escape(route.path + query, quote=True)
        + "\">"
        + "".join(fields)
        + "<button type=\"submit\">"
        + label
        + "</button></form>"
    )


def _request_field_row(name: str):
    for row in OWNER_FORM_FIELDS:
        path = _read_form_path(row.name)
        if (
            row.carrier == OwnerFormCarrier.REQUEST
            and len(path) == 1
            and path[0].name == name
        ):
            return row
    return None


def _value_field_row(name: str):
    for row in OWNER_FORM_FIELDS:
        path = _read_form_path(row.name)
        if (
            row.carrier == OwnerFormCarrier.VALUES
            and len(path) == 1
            and path[0].name == name
        ):
            return row
    return None


def _named_form_row(name: str):
    for row in OWNER_FORM_FIELDS:
        if row.name == name:
            return row
    return None


def _hidden(name: str, value) -> str:
    return (
        "<input type=\"hidden\" name=\""
        + escape(name, quote=True)
        + "\" value=\""
        + escape(_text_value(value), quote=True)
        + "\">"
    )


def _owner_input(name: str, kind: FormValueKind, value) -> str:
    shown = "" if value is None else _text_value(value)
    if kind == FormValueKind.BOOLEAN:
        selected = shown if shown in ("true", "false") else "true"
        return (
            "<select name=\""
            + escape(name, quote=True)
            + "\"><option value=\"true\""
            + (" selected" if selected == "true" else "")
            + ">true</option><option value=\"false\""
            + (" selected" if selected == "false" else "")
            + ">false</option></select>"
        )
    return (
        "<input name=\""
        + escape(name, quote=True)
        + "\" value=\""
        + escape(shown, quote=True)
        + "\">"
    )


def _instantiate_name(pattern: str, positions: tuple[int, ...]) -> str:
    path = _read_form_path(pattern)
    result = []
    position_index = 0
    for element in path:
        if element.name == OWNER_FORM_POSITION_MARK:
            if position_index >= len(positions):
                raise ValueError("missing tuple position")
            result.append(PathElement(name=None, position=positions[position_index]))
            position_index += 1
        else:
            result.append(element)
    return _write_form_path(tuple(result))


def _values_for_pattern(tree: dict, pattern: tuple[PathElement, ...]):
    results = []

    def walk(current, index: int, positions: tuple[int, ...]) -> None:
        if index == len(pattern):
            results.append((positions, current))
            return
        element = pattern[index]
        if element.name == OWNER_FORM_POSITION_MARK:
            if isinstance(current, tuple):
                for position, item in enumerate(current):
                    walk(item, index + 1, positions + (position,))
            elif isinstance(current, list):
                for position, item in enumerate(current):
                    walk(item, index + 1, positions + (position,))
            return
        if isinstance(current, dict) and element.name in current:
            walk(current[element.name], index + 1, positions)

    walk(tree, 0, ())
    return tuple(results)


def _projected_value(
    answer: OperationAnswer,
    action: OwnerAction,
    field_name: str,
):
    path = _read_form_path(field_name)
    last = path[-1].name if path else None
    if action == OwnerAction.CORRECT_PROJECT and isinstance(answer, ProjectCardAnswer):
        if not isinstance(answer.card, ProjectCard):
            return None
        card_values = dict(model_items(answer.card) or ())
        if last in card_values:
            return card_values[last]
        object_values = dict(model_items(answer.card.object_facts) or ())
        if last == "floor_area":
            return object_values.get("floor_area_m2")
        return object_values.get(last)
    if action == OwnerAction.CORRECT_CUSTOMER and isinstance(answer, CustomerAnswer):
        if isinstance(answer.customer, CustomerDetail):
            return dict(model_items(answer.customer) or ()).get(last)
    return None


def _model_to_tree(value, omit_discriminator: bool = False):
    items = model_items(value)
    if items is not None:
        result = {}
        for name, item in items:
            if omit_discriminator and name == "input_kind":
                continue
            result[name] = _model_to_tree(item, False)
        return result
    if isinstance(value, tuple):
        return tuple(_model_to_tree(item, False) for item in value)
    return value


def _text_value(value) -> str:
    if isinstance(value, Enum):
        return str(value.value)
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, datetime):
        return value.isoformat()
    if isinstance(value, date):
        return value.isoformat()
    if isinstance(value, Decimal):
        return str(value)
    return str(value)


def _render_value(value, path: tuple[PathElement, ...]) -> str:
    items = model_items(value)
    if items is not None:
        parts = ["<section>"]
        for name, item in items:
            child_path = path + (PathElement(name=name, position=None),)
            parts.append("<div data-field=\"")
            parts.append(escape(_write_form_path(child_path), quote=True))
            parts.append("\">")
            parts.append(_render_value(item, child_path))
            parts.append("</div>")
        parts.append("</section>")
        return "".join(parts)
    if isinstance(value, tuple):
        parts = ["<ol>"]
        for position, item in enumerate(value):
            child_path = path + (PathElement(name=None, position=position),)
            parts.append("<li>")
            parts.append(_render_value(item, child_path))
            parts.append("</li>")
        parts.append("</ol>")
        return "".join(parts)
    if value is None:
        return ""
    return escape(_text_value(value))
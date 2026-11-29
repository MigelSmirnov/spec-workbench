from datetime import date, datetime
from decimal import Decimal
from enum import Enum
from html import escape
from urllib.parse import parse_qsl, quote, urlencode

from app.data_provider import (
    CONFIRMED_OWNER_ACTIONS,
    CONTENT_LENGTH_HEADER,
    CONTENT_TYPE_HEADER,
    OWNER_ACTIONS,
    OWNER_ACTION_CONTROLS,
    OWNER_ACTION_FIELDS,
    OWNER_CONTENT_SECURITY_POLICY,
    OWNER_CONTENT_SECURITY_POLICY_HEADER,
    OWNER_COOKIE_HEADER,
    OWNER_CSRF_FIELD,
    OWNER_FORM_FIELDS,
    OWNER_FORM_MEDIA_TYPE,
    OWNER_FORM_PATH_SEPARATOR,
    OWNER_FORM_POSITION_MARK,
    OWNER_NAVIGATION_ACTIONS,
    OWNER_SESSION_COOKIE_ATTRIBUTES,
    OWNER_SESSION_COOKIE_NAME,
    OWNER_SET_COOKIE_ATTRIBUTE_SEPARATOR,
    OWNER_SET_COOKIE_HEADER,
    OWNER_TARGET_PARAMETER,
    PROJECT_STATUS_CONFIRMATIONS,
    REFUSAL_HTTP_STATUSES,
    SERVICE_ANSWER_STATUS,
    TEXT_ENCODING,
)
from app.given_values import read_digits_text
from app.model_fields import model_items
from app.models import (
    AnonymisedProject,
    AuditViewAnswer,
    BackupsUnlisted,
    ByteStream,
    ConfirmationStepAnswer,
    ConfirmedAction,
    CustomerAnswer,
    CustomerDetail,
    CustomerListAnswer,
    CustomerTransition,
    FormValueKind,
    HeaderField,
    HttpRequest,
    HttpResponse,
    ImportMappingAnswer,
    ImportUploadAnswer,
    NewestBackupAnswer,
    NewestBackupFound,
    NoBackup,
    OperationAnswer,
    OwnerAction,
    OwnerAdmission,
    OwnerControlKind,
    OwnerFormCarrier,
    OwnerFormSource,
    OwnerRequest,
    OwnerValues,
    PathElement,
    PointerStatus,
    PointersAnswer,
    ProjectCard,
    ProjectCardAnswer,
    ProjectErasure,
    ProjectListAnswer,
    ProjectStatus,
    RefusalCode,
    RefusedAnswer,
    SessionAccessAnswer,
    SessionListAnswer,
    SignedInAnswer,
    SignedOutAnswer,
    UploadBody,
    UploadHead,
)
from app.operations import perform_owner_operation
from app.owner_sessions import give_session_csrf
from app.random_values import mint_identity
from app.upload_framing import MultipartFileBody, read_upload_head


def _read_form_path(text: str) -> tuple[PathElement, ...]:
    try:
        parts = text.split(OWNER_FORM_PATH_SEPARATOR)
    except Exception:
        parts = [text]
    result: list[PathElement] = []
    for part in parts:
        try:
            position = read_digits_text(part)
        except Exception:
            position = None
        if position is None:
            result.append(PathElement(name=part, position=None))
        else:
            result.append(PathElement(name=None, position=position))
    return tuple(result)


def _read_owner_request(request: HttpRequest, body: ByteStream) -> OwnerRequest:
    route = _route_for_request(request)
    action = route.action if route is not None else None
    try:
        query_fields = parse_qsl(
            request.query,
            keep_blank_values=True,
            strict_parsing=False,
            encoding=TEXT_ENCODING,
            errors="strict",
        )
        target_values = [
            value for name, value in query_fields if name == OWNER_TARGET_PARAMETER
        ]
        target = target_values[-1] if target_values else None

        if request.method == "GET":
            form_fields = query_fields
        elif request.method == "POST":
            content_type = _single_header(request.headers, CONTENT_TYPE_HEADER)
            media_type = (
                content_type.split(";", 1)[0].strip().lower()
                if content_type is not None
                else None
            )
            if media_type != OWNER_FORM_MEDIA_TYPE.lower():
                form_fields = []
            else:
                declared = _declared_length(request.headers)
                raw = _read_all(body, declared)
                text = raw.decode(TEXT_ENCODING, errors="strict")
                form_fields = parse_qsl(
                    text,
                    keep_blank_values=True,
                    strict_parsing=False,
                    encoding=TEXT_ENCODING,
                    errors="strict",
                )
        else:
            form_fields = []

        csrf_values = [
            value for name, value in form_fields if name == OWNER_CSRF_FIELD
        ]
        if len(csrf_values) > 1:
            raise ValueError
        csrf_value = csrf_values[0] if csrf_values else None

        request_values: dict[str, object] = {}
        owner_values: dict[str, object] = {}
        occupied: set[tuple[tuple[str | None, int | None], ...]] = set()

        for name, text in form_fields:
            if name == OWNER_CSRF_FIELD:
                continue
            field_path = _read_form_path(name)
            row = _match_form_row(field_path)
            if row is None:
                continue
            key = tuple((element.name, element.position) for element in field_path)
            if key in occupied:
                raise ValueError
            occupied.add(key)
            converted = _read_form_value(row.name, row.reads_as, text)
            destination = request_values if row.carrier == OwnerFormCarrier.REQUEST else owner_values
            _insert_path(destination, field_path, converted)

        _reject_tuple_gaps(request_values)
        _reject_tuple_gaps(owner_values)
        values = _make_owner_values(owner_values)
        return OwnerRequest(
            action=action,
            confirmation_value=_optional_value(
                request_values, "confirmation_value"
            ),
            csrf_value=csrf_value,
            declared_length=_optional_value(request_values, "declared_length"),
            presented_credential=_optional_value(
                request_values, "presented_credential"
            ),
            stated_version=_optional_value(request_values, "stated_version"),
            target=target,
            values=values,
        )
    except Exception:
        return _empty_owner_request(action)


def _render_owner_page(
    request: OwnerRequest,
    answer: OperationAnswer,
    csrf_value: str | None,
) -> HttpResponse:
    effective_csrf = (
        answer.csrf_value if isinstance(answer, SignedInAnswer) else csrf_value
    )
    status = SERVICE_ANSWER_STATUS
    headers: list[HeaderField] = [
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

    if isinstance(answer, SignedInAnswer):
        cookie = OWNER_SESSION_COOKIE_NAME + "=" + answer.session_id
        for attribute in OWNER_SESSION_COOKIE_ATTRIBUTES:
            cookie += OWNER_SET_COOKIE_ATTRIBUTE_SEPARATOR + attribute
        headers.append(HeaderField(name=OWNER_SET_COOKIE_HEADER, value=cookie))

    pieces: list[str] = [
        "<!doctype html><html><head><meta charset=\"",
        escape(TEXT_ENCODING, quote=True),
        "\"><title>Owner</title></head><body>",
    ]

    unauthenticated = (
        isinstance(answer, RefusedAnswer)
        and answer.refusal.code == RefusalCode.UNAUTHENTICATED
    )
    if isinstance(answer, SignedOutAnswer) or unauthenticated:
        pieces.append(
            _render_control(
                OwnerAction.SIGN_IN,
                None,
                {},
                answer,
                effective_csrf,
                None,
                None,
                None,
            )
        )
    else:
        for action_text in OWNER_NAVIGATION_ACTIONS:
            action = _owner_action_from_text(action_text)
            if action is not None:
                pieces.append(
                    _render_control(
                        action,
                        request.target,
                        {},
                        answer,
                        effective_csrf,
                        None,
                        None,
                        None,
                    )
                )

    pieces.append("<main>")
    pieces.append(_render_answer(answer))
    pieces.extend(_answer_controls(request, answer, effective_csrf))
    pieces.append("</main></body></html>")

    return HttpResponse(
        body="".join(pieces).encode(TEXT_ENCODING),
        headers=tuple(headers),
        status=status,
    )


def _write_form_path(path: tuple[PathElement, ...]) -> str:
    parts: list[str] = []
    for element in path:
        if (element.name is None) == (element.position is None):
            raise ValueError("invalid form path")
        if element.name is not None:
            if OWNER_FORM_PATH_SEPARATOR in element.name:
                raise ValueError("invalid form path")
            parts.append(element.name)
        else:
            if element.position is None or element.position < 0:
                raise ValueError("invalid form path")
            parts.append(str(element.position))
    return OWNER_FORM_PATH_SEPARATOR.join(parts)


def serve_owner_request(request: HttpRequest, body: ByteStream) -> HttpResponse:
    route = _route_for_request(request)
    action = route.action if route is not None else None
    upload_body: UploadBody | None = None

    if action == OwnerAction.UPLOAD_IMPORT:
        try:
            head = read_upload_head(
                body,
                _single_header(request.headers, CONTENT_TYPE_HEADER),
                _declared_length(request.headers),
            )
            owner_request = OwnerRequest(
                action=action,
                confirmation_value=None,
                csrf_value=head.csrf_value,
                declared_length=head.file_declared_length,
                presented_credential=None,
                stated_version=None,
                target=_query_target(request.query),
                values=_make_owner_values({}),
            )
            if head.delimiter is not None:
                upload_body = MultipartFileBody(body, head.delimiter)
        except Exception:
            owner_request = _empty_owner_request(action)
    else:
        owner_request = _read_owner_request(request, body)

    session_id = _session_cookie(request.headers)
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


def _make_owner_values(values: dict[str, object]) -> OwnerValues:
    return OwnerValues(
        access_answer=values.get("access_answer"),
        confirm_action=values.get("confirm_action"),
        customer=values.get("customer"),
        end_date=values.get("end_date"),
        erase_before=values.get("erase_before"),
        erasure=values.get("erasure"),
        file_digest=values.get("file_digest"),
        import_choices=values.get("import_choices"),
        list_choice=values.get("list_choice"),
        make_active=values.get("make_active"),
        pointer=values.get("pointer"),
        project=values.get("project"),
        project_id=values.get("project_id"),
        request_id=values.get("request_id"),
        room_name=values.get("room_name"),
        transition=values.get("transition"),
        upload_number=values.get("upload_number"),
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
        values=_make_owner_values({}),
    )


def _route_for_request(request: HttpRequest):
    for row in OWNER_ACTIONS:
        if row.method == request.method and row.path == request.path:
            return row
    return None


def _single_header(
    headers: tuple[HeaderField, ...], name: str
) -> str | None:
    values = [field.value for field in headers if field.name.lower() == name.lower()]
    if len(values) != 1:
        return None
    return values[0]


def _declared_length(headers: tuple[HeaderField, ...]) -> int | None:
    value = _single_header(headers, CONTENT_LENGTH_HEADER)
    if value is None:
        return None
    return read_digits_text(value)


def _read_all(stream: ByteStream, declared: int | None) -> bytes:
    chunks: list[bytes] = []
    remaining = declared
    while remaining is None or remaining > 0:
        size = 65536 if remaining is None else min(65536, remaining)
        chunk = stream.read(size)
        if not chunk:
            break
        chunks.append(chunk)
        if remaining is not None:
            remaining -= len(chunk)
    if remaining is not None and remaining != 0:
        raise ValueError
    return b"".join(chunks)


def _match_form_row(path: tuple[PathElement, ...]):
    found = None
    for row in OWNER_FORM_FIELDS:
        pattern = _read_form_path(row.name)
        if len(pattern) != len(path):
            continue
        matches = True
        for expected, actual in zip(pattern, path):
            if expected.name == OWNER_FORM_POSITION_MARK:
                if actual.position is None:
                    matches = False
                    break
            elif expected.name != actual.name or actual.position is not None:
                matches = False
                break
        if matches:
            if found is not None:
                raise ValueError
            found = row
    return found


def _read_form_value(
    field_name: str, kind: FormValueKind, text: str
) -> object:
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
        last = _read_form_path(field_name)[-1].name
        enum_type = {
            "confirm_action": ConfirmedAction,
            "transition": CustomerTransition,
            "erasure": ProjectErasure,
            "status": ProjectStatus,
        }.get(last)
        if enum_type is None:
            return text
        for member in enum_type:
            if member.value == text:
                return member
        raise ValueError
    raise ValueError


def _insert_path(
    root: dict[str, object],
    path: tuple[PathElement, ...],
    value: object,
) -> None:
    current: object = root
    for index, element in enumerate(path):
        final = index == len(path) - 1
        next_is_position = (
            not final and path[index + 1].position is not None
        )
        if element.name is not None:
            if not isinstance(current, dict):
                raise ValueError
            if final:
                if element.name in current:
                    raise ValueError
                current[element.name] = value
            else:
                child = current.get(element.name)
                if child is None:
                    child = [] if next_is_position else {}
                    current[element.name] = child
                current = child
        else:
            if not isinstance(current, list) or element.position is None:
                raise ValueError
            while len(current) <= element.position:
                current.append(None)
            if final:
                if current[element.position] is not None:
                    raise ValueError
                current[element.position] = value
            else:
                child = current[element.position]
                if child is None:
                    child = [] if next_is_position else {}
                    current[element.position] = child
                current = child


def _reject_tuple_gaps(value: object) -> None:
    if isinstance(value, list):
        if any(item is None for item in value):
            raise ValueError
        for item in value:
            _reject_tuple_gaps(item)
    elif isinstance(value, dict):
        for item in value.values():
            _reject_tuple_gaps(item)


def _optional_value(values: dict[str, object], name: str):
    return values.get(name)


def _query_target(query: str) -> str | None:
    try:
        values = [
            value
            for name, value in parse_qsl(
                query,
                keep_blank_values=True,
                encoding=TEXT_ENCODING,
                errors="strict",
            )
            if name == OWNER_TARGET_PARAMETER
        ]
        return values[-1] if values else None
    except Exception:
        return None


def _session_cookie(headers: tuple[HeaderField, ...]) -> str | None:
    found: list[str] = []
    for header in headers:
        if header.name.lower() != OWNER_COOKIE_HEADER.lower():
            continue
        for part in header.value.split(";"):
            name, separator, value = part.strip().partition("=")
            if separator and name == OWNER_SESSION_COOKIE_NAME:
                found.append(value)
    if len(found) != 1:
        return None
    return found[0]


def _owner_action_from_text(text: str) -> OwnerAction | None:
    for action in OwnerAction:
        if action.value == text:
            return action
    return None


def _route_for_action(action: OwnerAction):
    for row in OWNER_ACTIONS:
        if row.action == action:
            return row
    return None


def _control_kind(action: OwnerAction) -> OwnerControlKind | None:
    for row in OWNER_ACTION_CONTROLS:
        if row.action == action:
            return row.control
    return None


def _confirmed_owner_action(action: ConfirmedAction) -> OwnerAction | None:
    for row in CONFIRMED_OWNER_ACTIONS:
        if row.confirm_action == action:
            return row.owner_action
    return None


def _scalar_text(value: object) -> str:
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


def _render_answer(answer: OperationAnswer) -> str:
    if isinstance(answer, SignedInAnswer):
        return "<section><h1>signed_in</h1></section>"
    parts = ["<section>"]
    _render_value(parts, (), answer, {"session_id", "csrf_value"})
    parts.append("</section>")
    return "".join(parts)


def _render_value(
    parts: list[str],
    path: tuple[PathElement, ...],
    value: object,
    excluded: set[str],
) -> None:
    items = model_items(value)
    if items is not None:
        parts.append("<dl>")
        for name, item in items:
            if name in excluded:
                continue
            parts.append("<dt>")
            parts.append(escape(name))
            parts.append("</dt><dd>")
            _render_value(
                parts,
                path + (PathElement(name=name, position=None),),
                item,
                excluded,
            )
            parts.append("</dd>")
        parts.append("</dl>")
        return
    if isinstance(value, tuple):
        parts.append("<ol>")
        for position, item in enumerate(value):
            parts.append("<li>")
            _render_value(
                parts,
                path + (PathElement(name=None, position=position),),
                item,
                excluded,
            )
            parts.append("</li>")
        parts.append("</ol>")
        return
    parts.append(escape(_scalar_text(value)))


def _render_control(
    action: OwnerAction,
    target: str | None,
    supplied: dict[str, object],
    answer: OperationAnswer,
    csrf_value: str | None,
    stated_version: int | None,
    confirmation_value: str | None,
    confirm_action: ConfirmedAction | None,
) -> str:
    route = _route_for_action(action)
    kind = _control_kind(action)
    if route is None or kind is None:
        return ""

    if kind == OwnerControlKind.LINK:
        parameters: list[tuple[str, str]] = []
        if target is not None:
            parameters.append((OWNER_TARGET_PARAMETER, target))
        query = urlencode(parameters, encoding=TEXT_ENCODING, quote_via=quote)
        href = route.path + (("?" + query) if query else "")
        return (
            "<a href=\""
            + escape(href, quote=True)
            + "\">"
            + escape(action.value)
            + "</a>"
        )

    effective_action = action
    if action == OwnerAction.SHOW_CONFIRMATION and confirm_action is not None:
        confirmed = _confirmed_owner_action(confirm_action)
        if confirmed is not None:
            effective_action = confirmed

    allowed = {
        row.field: row
        for row in OWNER_ACTION_FIELDS
        if row.action == effective_action
    }
    form_values = dict(supplied)
    if confirm_action is not None:
        form_values["confirm_action"] = confirm_action

    query = ""
    if target is not None:
        query = "?" + urlencode(
            [(OWNER_TARGET_PARAMETER, target)],
            encoding=TEXT_ENCODING,
            quote_via=quote,
        )
    enctype = (
        " enctype=\"multipart/form-data\""
        if action == OwnerAction.UPLOAD_IMPORT
        else ""
    )
    parts = [
        "<form method=\"",
        escape(route.method, quote=True),
        "\" action=\"",
        escape(route.path + query, quote=True),
        "\"",
        enctype,
        ">",
    ]

    if route.is_change and csrf_value is not None:
        parts.append(
            _hidden_input(OWNER_CSRF_FIELD, csrf_value)
        )

    if stated_version is not None:
        row = _request_row("stated_version")
        if row is not None:
            parts.append(_hidden_input(row.name, str(stated_version)))

    if confirmation_value is not None:
        row = _request_row("confirmation_value")
        if row is not None:
            parts.append(_hidden_input(row.name, confirmation_value))

    if action == OwnerAction.SIGN_IN:
        row = _request_row("presented_credential")
        if row is not None:
            parts.append(_text_input(row.name, ""))

    if action == OwnerAction.CREATE_PROJECT:
        form_values["request_id"] = mint_identity()

    for field_name, field_row in allowed.items():
        form_row = _form_row_by_name(field_name)
        if form_row is None:
            continue
        value = form_values.get(field_name)
        if value is None:
            value = _projected_owner_value(action, answer, field_name)
        parts.extend(
            _render_form_field(
                form_row.name,
                form_row.reads_as,
                field_row.source,
                value,
            )
        )

    if action == OwnerAction.UPLOAD_IMPORT:
        parts.append("<input type=\"file\" name=\"file\" required>")

    parts.append(
        "<button type=\"submit\">"
        + escape(action.value)
        + "</button></form>"
    )
    return "".join(parts)


def _request_row(last_name: str):
    for row in OWNER_FORM_FIELDS:
        path = _read_form_path(row.name)
        if (
            row.carrier == OwnerFormCarrier.REQUEST
            and path
            and path[-1].name == last_name
        ):
            return row
    return None


def _form_row_by_name(name: str):
    for row in OWNER_FORM_FIELDS:
        if row.name == name:
            return row
    return None


def _hidden_input(name: str, value: str) -> str:
    return (
        "<input type=\"hidden\" name=\""
        + escape(name, quote=True)
        + "\" value=\""
        + escape(value, quote=True)
        + "\">"
    )


def _text_input(name: str, value: str) -> str:
    return (
        "<label>"
        + escape(name)
        + "<input name=\""
        + escape(name, quote=True)
        + "\" value=\""
        + escape(value, quote=True)
        + "\"></label>"
    )


def _render_form_field(
    pattern_name: str,
    kind: FormValueKind,
    source: OwnerFormSource,
    value: object,
) -> list[str]:
    pattern = _read_form_path(pattern_name)
    flattened: list[tuple[tuple[PathElement, ...], object]] = []
    _flatten_for_pattern(pattern, 0, (), value, flattened)
    if not flattened:
        flattened.append((pattern, value))

    result: list[str] = []
    for path, item in flattened:
        name = _write_form_path(path)
        text = _scalar_text(item)
        if source == OwnerFormSource.PAGE:
            result.append(_hidden_input(name, text))
        elif kind in (FormValueKind.TEXT, FormValueKind.INTEGER):
            result.append(_text_input(name, text))
        elif kind == FormValueKind.BOOLEAN:
            shown = text if text in ("true", "false") else "false"
            result.append(
                "<label>"
                + escape(name)
                + "<select name=\""
                + escape(name, quote=True)
                + "\">"
                + _option("true", shown == "true")
                + _option("false", shown == "false")
                + "</select></label>"
            )
        elif kind == FormValueKind.MEMBER:
            members = _members_for_field(pattern_name)
            if members:
                selected = text if text else _scalar_text(members[0])
                result.append(
                    "<label>"
                    + escape(name)
                    + "<select name=\""
                    + escape(name, quote=True)
                    + "\">"
                    + "".join(
                        _option(_scalar_text(member), _scalar_text(member) == selected)
                        for member in members
                    )
                    + "</select></label>"
                )
            else:
                result.append(_text_input(name, text))
    return result


def _option(value: str, selected: bool) -> str:
    marker = " selected" if selected else ""
    return (
        "<option value=\""
        + escape(value, quote=True)
        + "\""
        + marker
        + ">"
        + escape(value)
        + "</option>"
    )


def _members_for_field(name: str) -> tuple[Enum, ...]:
    last = _read_form_path(name)[-1].name
    if last == "confirm_action":
        return tuple(ConfirmedAction)
    if last == "transition":
        return tuple(CustomerTransition)
    if last == "erasure":
        return tuple(ProjectErasure)
    if last == "status":
        return tuple(ProjectStatus)
    return ()


def _flatten_for_pattern(
    pattern: tuple[PathElement, ...],
    index: int,
    built: tuple[PathElement, ...],
    value: object,
    result: list[tuple[tuple[PathElement, ...], object]],
) -> None:
    if index == len(pattern):
        items = model_items(value)
        if items is None and not isinstance(value, tuple):
            result.append((built, value))
        else:
            _flatten_value(built, value, result)
        return
    element = pattern[index]
    if element.name == OWNER_FORM_POSITION_MARK:
        if isinstance(value, tuple):
            for position, item in enumerate(value):
                _flatten_for_pattern(
                    pattern,
                    index + 1,
                    built + (PathElement(name=None, position=position),),
                    item,
                    result,
                )
        return
    child = _model_field(value, element.name)
    _flatten_for_pattern(
        pattern,
        index + 1,
        built + (element,),
        child,
        result,
    )


def _flatten_value(
    path: tuple[PathElement, ...],
    value: object,
    result: list[tuple[tuple[PathElement, ...], object]],
) -> None:
    items = model_items(value)
    if items is not None:
        for name, item in items:
            _flatten_value(
                path + (PathElement(name=name, position=None),),
                item,
                result,
            )
    elif isinstance(value, tuple):
        for position, item in enumerate(value):
            _flatten_value(
                path + (PathElement(name=None, position=position),),
                item,
                result,
            )
    else:
        result.append((path, value))


def _model_field(value: object, name: str | None) -> object:
    if name is None:
        return value
    items = model_items(value)
    if items is None:
        return None
    for field_name, field_value in items:
        if field_name == name:
            return field_value
    return None


def _projected_owner_value(
    action: OwnerAction,
    answer: OperationAnswer,
    field_name: str,
) -> object:
    path = _read_form_path(field_name)
    last = path[-1].name if path else None
    if action == OwnerAction.CORRECT_PROJECT and isinstance(
        answer, ProjectCardAnswer
    ):
        if not isinstance(answer.card, ProjectCard):
            return None
        if last == "address":
            return answer.card.object_facts.address
        if last == "object_kind":
            return answer.card.object_facts.object_kind
        if last == "rooms_count":
            return answer.card.object_facts.rooms_count
        if last == "floor":
            return answer.card.object_facts.floor
        if last in ("floor_area", "floor_area_m2"):
            return answer.card.object_facts.floor_area_m2
        return _model_field(answer.card, last)
    if action == OwnerAction.CORRECT_CUSTOMER and isinstance(
        answer, CustomerAnswer
    ):
        if isinstance(answer.customer, CustomerDetail):
            return _model_field(answer.customer, last)
    return None


def _answer_controls(
    request: OwnerRequest,
    answer: OperationAnswer,
    csrf_value: str | None,
) -> list[str]:
    result: list[str] = []

    def add(
        action: OwnerAction,
        target: str | None = None,
        values: dict[str, object] | None = None,
        version: int | None = None,
        confirmation: str | None = None,
        confirmed: ConfirmedAction | None = None,
    ) -> None:
        result.append(
            _render_control(
                action,
                target,
                {} if values is None else values,
                answer,
                csrf_value,
                version,
                confirmation,
                confirmed,
            )
        )

    if isinstance(answer, ProjectListAnswer):
        add(OwnerAction.CREATE_PROJECT)
        for item in answer.items:
            add(OwnerAction.READ_PROJECT, item.project_id)

    elif isinstance(answer, ProjectCardAnswer):
        card = answer.card
        if isinstance(card, ProjectCard):
            add(
                OwnerAction.CORRECT_PROJECT,
                card.project_id,
                {},
                card.revision,
            )
            add(OwnerAction.ADD_ROOM, card.project_id, {}, card.revision)
            add(OwnerAction.LIST_POINTERS, card.project_id)
            for row in PROJECT_STATUS_CONFIRMATIONS:
                if row.status == card.status:
                    values: dict[str, object] = {
                        "confirm_action": row.confirm_action
                    }
                    if row.confirm_action == ConfirmedAction.ERASE_PROJECT:
                        values["erasure"] = ProjectErasure.ANONYMISE
                    add(
                        OwnerAction.SHOW_CONFIRMATION,
                        card.project_id,
                        values,
                        card.revision,
                        None,
                        row.confirm_action,
                    )
                    break
        elif isinstance(card, AnonymisedProject):
            add(OwnerAction.LIST_POINTERS, card.project_id)

    elif isinstance(answer, PointersAnswer):
        add(OwnerAction.PUBLISH_POINTER, request.target)
        for pointer in answer.pointers:
            if pointer.status == PointerStatus.PUBLISHED:
                add(OwnerAction.WITHDRAW_POINTER, pointer.pointer_id)

    elif isinstance(answer, CustomerListAnswer):
        add(OwnerAction.RECORD_CUSTOMER)
        for item in answer.items:
            add(OwnerAction.READ_CUSTOMER, item.customer_ref)

    elif isinstance(answer, CustomerAnswer):
        if isinstance(answer.customer, CustomerDetail):
            customer = answer.customer
            add(
                OwnerAction.CORRECT_CUSTOMER,
                customer.customer_ref,
                {},
                customer.revision,
            )
            for transition in CustomerTransition:
                add(
                    OwnerAction.MARK_CUSTOMER,
                    customer.customer_ref,
                    {"transition": transition},
                    customer.revision,
                )
            add(
                OwnerAction.ERASE_CUSTOMER,
                customer.customer_ref,
                {},
                customer.revision,
            )

    elif isinstance(answer, SessionListAnswer):
        for item in answer.items:
            add(OwnerAction.READ_SESSION, item.access.session_id)

    elif isinstance(answer, SessionAccessAnswer):
        access = answer.access
        if access.request_pending:
            add(
                OwnerAction.ANSWER_ACCESS_REQUEST,
                access.session_id,
                {"access_answer": {"answer_kind": "decline"}},
                access.access_version,
            )
            add(
                OwnerAction.ANSWER_ACCESS_REQUEST,
                access.session_id,
                {"access_answer": {"answer_kind": "grant"}},
                access.access_version,
            )
        add(
            OwnerAction.GRANT_PROJECT,
            access.session_id,
            {},
            access.access_version,
        )
        for project_id in access.granted_project_ids:
            add(
                OwnerAction.SET_ACTIVE_PROJECT,
                access.session_id,
                {"project_id": project_id, "make_active": True},
                access.access_version,
            )
            add(
                OwnerAction.REVOKE_PROJECT,
                access.session_id,
                {"project_id": project_id},
                access.access_version,
            )
        add(
            OwnerAction.SET_ACTIVE_PROJECT,
            access.session_id,
            {"make_active": False},
            access.access_version,
        )
        add(
            OwnerAction.END_SESSION,
            access.session_id,
            {},
            access.access_version,
        )

    elif isinstance(answer, AuditViewAnswer):
        add(
            OwnerAction.SHOW_CONFIRMATION,
            request.target,
            {"confirm_action": ConfirmedAction.ERASE_AUDIT_ENTRIES},
            None,
            None,
            ConfirmedAction.ERASE_AUDIT_ENTRIES,
        )

    elif isinstance(answer, ImportUploadAnswer):
        all_picks = tuple(
            {
                "project_id": project.project_id,
                "display_name": None,
                "alias": None,
            }
            for project in answer.projects
        )
        add(
            OwnerAction.SHOW_IMPORT_MAPPING,
            request.target,
            {
                "upload_number": answer.upload_number,
                "file_digest": answer.file_digest,
                "import_choices": {"picks": all_picks, "customers": ()},
            },
        )
        for project in answer.projects:
            add(
                OwnerAction.SHOW_IMPORT_MAPPING,
                request.target,
                {
                    "upload_number": answer.upload_number,
                    "file_digest": answer.file_digest,
                    "import_choices": {
                        "picks": (
                            {
                                "project_id": project.project_id,
                                "display_name": None,
                                "alias": None,
                            },
                        ),
                        "customers": (),
                    },
                },
            )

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
        choices = {"picks": picks, "customers": customers}
        add(
            OwnerAction.SHOW_IMPORT_MAPPING,
            request.target,
            {
                "file_digest": answer.file_digest,
                "import_choices": choices,
            },
        )
        if len(picks) > 1:
            for position in range(len(picks)):
                add(
                    OwnerAction.SHOW_IMPORT_MAPPING,
                    request.target,
                    {
                        "file_digest": answer.file_digest,
                        "import_choices": {
                            "picks": picks[:position] + picks[position + 1 :],
                            "customers": customers,
                        },
                    },
                )
        if answer.mapping.clean:
            add(
                OwnerAction.SHOW_CONFIRMATION,
                request.target,
                {
                    "confirm_action": ConfirmedAction.CONFIRM_IMPORT,
                    "file_digest": answer.file_digest,
                    "import_choices": request.values.import_choices,
                },
                None,
                None,
                ConfirmedAction.CONFIRM_IMPORT,
            )

    elif isinstance(answer, ConfirmationStepAnswer):
        owner_action = _confirmed_owner_action(answer.action)
        if owner_action is not None:
            values = {
                name: value
                for name, value in (model_items(answer.inputs) or ())
                if name != "input_kind"
            }
            add(
                owner_action,
                answer.target,
                values,
                answer.shown_version,
                answer.confirmation_value,
                answer.action,
            )

    return result
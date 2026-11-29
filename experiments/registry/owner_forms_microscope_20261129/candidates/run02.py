from datetime import date, datetime
from decimal import Decimal
from enum import Enum
from html import escape
from urllib.parse import parse_qsl, quote, urlencode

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
        path = []
        for part in parts:
            position = read_digits_text(part)
            if position is None:
                path.append(PathElement(name=part, position=None))
            else:
                path.append(PathElement(name=None, position=position))
        return tuple(path)
    except Exception:
        return (PathElement(name=text, position=None),)


def _read_owner_request(request: HttpRequest, body: ByteStream) -> OwnerRequest:
    action = None
    for route in OWNER_ACTIONS:
        if route.method == request.method and route.path == request.path:
            action = route.action
            break

    def empty_request() -> OwnerRequest:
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

    def header_value(name: str) -> str | None:
        found = [field.value for field in request.headers if field.name.lower() == name.lower()]
        return found[0] if len(found) == 1 else None

    def read_body() -> bytes:
        declared = read_digits_text(header_value(CONTENT_LENGTH_HEADER) or "")
        chunks = []
        remaining = declared
        while remaining is None or remaining > 0:
            size = 65536 if remaining is None else min(65536, remaining)
            chunk = body.read(size)
            if not chunk:
                break
            chunks.append(chunk)
            if remaining is not None:
                remaining -= len(chunk)
        if remaining not in (None, 0):
            raise ValueError
        return b"".join(chunks)

    def matching_row(path: tuple[PathElement, ...]):
        matched = None
        for row in OWNER_FORM_FIELDS:
            pattern = _read_form_path(row.name)
            if len(pattern) != len(path):
                continue
            equal = True
            for expected, actual in zip(pattern, path):
                if expected.name == OWNER_FORM_POSITION_MARK:
                    if actual.position is None:
                        equal = False
                        break
                elif expected.name != actual.name or actual.position is not None:
                    equal = False
                    break
            if equal:
                if matched is not None:
                    raise ValueError
                matched = row
        return matched

    def converted(row, text: str):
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
            return text
        raise ValueError

    def insert(root: dict, path: tuple[PathElement, ...], value: object) -> None:
        current = root
        for index, element in enumerate(path):
            last = index == len(path) - 1
            key = element.name if element.name is not None else element.position
            if key is None:
                raise ValueError
            if last:
                if key in current:
                    raise ValueError
                current[key] = value
            else:
                existing = current.get(key)
                if existing is None:
                    existing = {}
                    current[key] = existing
                if not isinstance(existing, dict):
                    raise ValueError
                current = existing

    def finish(value: object) -> object:
        if not isinstance(value, dict):
            return value
        numeric = [key for key in value if isinstance(key, int)]
        named = [key for key in value if isinstance(key, str)]
        if numeric and named:
            raise ValueError
        if numeric:
            if min(numeric) < 0 or sorted(numeric) != list(range(len(numeric))):
                raise ValueError
            return tuple(finish(value[index]) for index in range(len(numeric)))
        return {key: finish(item) for key, item in value.items()}

    try:
        target_values = [
            value
            for key, value in parse_qsl(
                request.query,
                keep_blank_values=True,
                strict_parsing=False,
                encoding=TEXT_ENCODING,
                errors="strict",
            )
            if key == OWNER_TARGET_PARAMETER
        ]
        target = target_values[0] if len(target_values) == 1 else None

        if request.method == "GET":
            pairs = parse_qsl(
                request.query,
                keep_blank_values=True,
                strict_parsing=False,
                encoding=TEXT_ENCODING,
                errors="strict",
            )
        elif request.method == "POST":
            content_type = header_value(CONTENT_TYPE_HEADER)
            media_type = content_type.split(";", 1)[0].strip() if content_type is not None else None
            if media_type != OWNER_FORM_MEDIA_TYPE:
                pairs = []
            else:
                pairs = parse_qsl(
                    read_body().decode(TEXT_ENCODING, "strict"),
                    keep_blank_values=True,
                    strict_parsing=False,
                    encoding=TEXT_ENCODING,
                    errors="strict",
                )
        else:
            pairs = []

        csrf_values = [value for key, value in pairs if key == OWNER_CSRF_FIELD]
        if len(csrf_values) > 1:
            raise ValueError
        csrf_value = csrf_values[0] if csrf_values else None

        request_tree = {}
        values_tree = {}
        seen_paths = set()

        for name, text in pairs:
            if name == OWNER_CSRF_FIELD:
                continue
            path = _read_form_path(name)
            row = matching_row(path)
            if row is None:
                continue
            identity = tuple(
                ("n", element.name) if element.name is not None else ("p", element.position)
                for element in path
            )
            if identity in seen_paths:
                raise ValueError
            seen_paths.add(identity)
            destination = request_tree if row.carrier == OwnerFormCarrier.REQUEST else values_tree
            insert(destination, path, converted(row, text))

        request_data = finish(request_tree)
        values_data = finish(values_tree)
        if not isinstance(request_data, dict) or not isinstance(values_data, dict):
            raise ValueError

        values = OwnerValues(**values_data)
        return OwnerRequest(
            action=action,
            confirmation_value=request_data.get("confirmation_value"),
            csrf_value=csrf_value,
            declared_length=request_data.get("declared_length"),
            presented_credential=request_data.get("presented_credential"),
            stated_version=request_data.get("stated_version"),
            target=target,
            values=values,
        )
    except Exception:
        return empty_request()


def _render_owner_page(request: OwnerRequest, answer: OperationAnswer, csrf_value: str | None) -> HttpResponse:
    def text(value: object) -> str:
        if value is None:
            return ""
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

    def html_text(value: object) -> str:
        return escape(text(value), quote=False)

    def attribute(value: object) -> str:
        return escape(text(value), quote=True)

    def value_at(value: object, path: tuple[PathElement, ...]) -> object:
        current = value
        for element in path:
            if element.position is not None:
                if not isinstance(current, tuple) or element.position >= len(current):
                    return None
                current = current[element.position]
                continue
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
        return current

    def flatten(value: object, path: tuple[PathElement, ...]):
        if isinstance(value, tuple):
            result = []
            for position, item in enumerate(value):
                result.extend(flatten(item, path + (PathElement(name=None, position=position),)))
            return result
        items = model_items(value)
        if items is not None:
            result = []
            for name, item in items:
                result.extend(flatten(item, path + (PathElement(name=name, position=None),)))
            return result
        return [(path, value)]

    def render_value(value: object) -> str:
        if isinstance(value, tuple):
            return "<ol>" + "".join("<li>" + render_value(item) + "</li>" for item in value) + "</ol>"
        items = model_items(value)
        if items is not None:
            return "<dl>" + "".join(
                "<dt>" + html_text(name) + "</dt><dd>" + render_value(item) + "</dd>"
                for name, item in items
            ) + "</dl>"
        return html_text(value)

    def route_for(action: OwnerAction):
        for route in OWNER_ACTIONS:
            if route.action == action:
                return route
        return None

    def control_kind(action: OwnerAction):
        for row in OWNER_ACTION_CONTROLS:
            if row.action == action:
                return row.control
        return None

    def confirmed_owner_action(action: ConfirmedAction) -> OwnerAction | None:
        for row in CONFIRMED_OWNER_ACTIONS:
            if row.confirm_action == action:
                return row.owner_action
        return None

    def field_row(name: str):
        for row in OWNER_FORM_FIELDS:
            if row.name == name:
                return row
        return None

    def action_fields(action: OwnerAction):
        effective = action
        if action == OwnerAction.SHOW_CONFIRMATION:
            confirm_action = request.values.confirm_action
            if confirm_action is not None:
                mapped = confirmed_owner_action(confirm_action)
                if mapped is not None:
                    effective = mapped
        return tuple(row for row in OWNER_ACTION_FIELDS if row.action == effective)

    def projection(action: OwnerAction, row, supplied: OwnerValues) -> object:
        path = _read_form_path(row.field)
        carried = value_at(supplied, path)
        if row.source == OwnerFormSource.PAGE and carried is not None:
            return carried
        if row.source == OwnerFormSource.PAGE:
            return carried
        if action == OwnerAction.CORRECT_PROJECT and isinstance(answer, ProjectCardAnswer) and isinstance(answer.card, ProjectCard):
            last = path[-1].name if path else None
            if last == "floor_area":
                return answer.card.object_facts.floor_area_m2
            card_items = model_items(answer.card)
            if card_items is not None:
                for name, value in card_items:
                    if name == last:
                        return value
            object_items = model_items(answer.card.object_facts)
            if object_items is not None:
                for name, value in object_items:
                    if name == last:
                        return value
        if action == OwnerAction.CORRECT_CUSTOMER and isinstance(answer, CustomerAnswer) and isinstance(answer.customer, CustomerDetail):
            last = path[-1].name if path else None
            for name, value in model_items(answer.customer) or ():
                if name == last:
                    return value
        if action == OwnerAction.SHOW_IMPORT_MAPPING and isinstance(answer, ImportMappingAnswer):
            return carried
        return None

    def input_field(name: str, value: object, owner_editable: bool, reads_as: FormValueKind) -> str:
        field_name = attribute(name)
        if not owner_editable:
            return '<input type="hidden" name="' + field_name + '" value="' + attribute(value) + '">'
        if reads_as == FormValueKind.BOOLEAN:
            selected_true = ' selected' if value is True else ""
            selected_false = ' selected' if value is not True else ""
            return (
                '<label>' + html_text(name) + '<select name="' + field_name + '">'
                '<option value="false"' + selected_false + '>false</option>'
                '<option value="true"' + selected_true + '>true</option>'
                '</select></label>'
            )
        return (
            '<label>' + html_text(name) + '<input name="' + field_name +
            '" value="' + attribute(value) + '"></label>'
        )

    def render_control(
        action: OwnerAction,
        target: str | None = None,
        supplied: OwnerValues | None = None,
        stated_version: int | None = None,
        confirmation_value: str | None = None,
    ) -> str:
        route = route_for(action)
        kind = control_kind(action)
        if route is None or kind is None:
            return ""
        values = supplied if supplied is not None else request.values
        query = []
        if target is not None:
            query.append((OWNER_TARGET_PARAMETER, target))
        destination = route.path
        if query:
            destination += "?" + urlencode(query, quote_via=quote)
        label = action.value

        if kind == OwnerControlKind.LINK:
            return '<a href="' + attribute(destination) + '">' + html_text(label) + '</a>'

        fields = []
        if route.is_change and csrf_value is not None:
            fields.append(
                '<input type="hidden" name="' + attribute(OWNER_CSRF_FIELD) +
                '" value="' + attribute(csrf_value) + '">'
            )

        request_extras = {
            "stated_version": stated_version,
            "confirmation_value": confirmation_value,
        }
        for row in OWNER_FORM_FIELDS:
            path = _read_form_path(row.name)
            if row.carrier != OwnerFormCarrier.REQUEST or not path or path[0].name is None:
                continue
            key = path[0].name
            if key in request_extras and request_extras[key] is not None:
                fields.append(input_field(row.name, request_extras[key], False, row.reads_as))

        if action == OwnerAction.SIGN_IN:
            for row in OWNER_FORM_FIELDS:
                if row.carrier == OwnerFormCarrier.REQUEST and row.name.endswith("presented_credential"):
                    fields.append(input_field(row.name, "", True, row.reads_as))

        for action_field in action_fields(action):
            row = field_row(action_field.field)
            if row is None:
                continue
            shown = projection(action, action_field, values)
            flattened = flatten(shown, _read_form_path(row.name)) if shown is not None else [(_read_form_path(row.name), None)]
            for path, item in flattened:
                name = _write_form_path(path)
                fields.append(
                    input_field(
                        name,
                        item,
                        action_field.source == OwnerFormSource.OWNER,
                        row.reads_as,
                    )
                )

        if route.touches_upload:
            fields.append('<input type="file" name="file">')

        enctype = ' enctype="multipart/form-data"' if route.touches_upload else ""
        return (
            '<form method="' + attribute(route.method) + '" action="' + attribute(destination) + '"' +
            enctype + ">" + "".join(fields) +
            '<button type="submit">' + html_text(label) + "</button></form>"
        )

    controls = []
    unauthenticated = (
        isinstance(answer, RefusedAnswer)
        and answer.refusal.code == RefusalCode.UNAUTHENTICATED
    )
    if isinstance(answer, SignedOutAnswer) or unauthenticated:
        controls.append(render_control(OwnerAction.SIGN_IN))
    else:
        for action_name in OWNER_NAVIGATION_ACTIONS:
            for candidate in OwnerAction:
                if candidate.value == action_name:
                    controls.append(render_control(candidate))
                    break

    if isinstance(answer, ProjectListAnswer):
        controls.append(render_control(OwnerAction.CREATE_PROJECT))
        for item in answer.items:
            controls.append(render_control(OwnerAction.READ_PROJECT, item.project_id))
    elif isinstance(answer, ProjectCardAnswer):
        if isinstance(answer.card, ProjectCard):
            controls.append(render_control(OwnerAction.CORRECT_PROJECT, answer.card.project_id, stated_version=answer.card.revision))
            controls.append(render_control(OwnerAction.ADD_ROOM, answer.card.project_id, stated_version=answer.card.revision))
            controls.append(render_control(OwnerAction.LIST_POINTERS, answer.card.project_id))
            for row in PROJECT_STATUS_CONFIRMATIONS:
                if row.status == answer.card.status:
                    controls.append(render_control(OwnerAction.SHOW_CONFIRMATION, answer.card.project_id))
                    break
        elif isinstance(answer.card, AnonymisedProject):
            controls.append(render_control(OwnerAction.LIST_POINTERS, answer.card.project_id))
    elif isinstance(answer, PointersAnswer):
        controls.append(render_control(OwnerAction.PUBLISH_POINTER, request.target))
        for pointer in answer.pointers:
            if pointer.status == PointerStatus.PUBLISHED:
                controls.append(render_control(OwnerAction.WITHDRAW_POINTER, pointer.pointer_id))
    elif isinstance(answer, CustomerListAnswer):
        controls.append(render_control(OwnerAction.RECORD_CUSTOMER))
        for item in answer.items:
            controls.append(render_control(OwnerAction.READ_CUSTOMER, item.customer_ref))
    elif isinstance(answer, CustomerAnswer) and isinstance(answer.customer, CustomerDetail):
        controls.append(render_control(OwnerAction.CORRECT_CUSTOMER, answer.customer.customer_ref, stated_version=answer.customer.revision))
        for transition in CustomerTransition:
            controls.append(render_control(OwnerAction.MARK_CUSTOMER, answer.customer.customer_ref))
        controls.append(render_control(OwnerAction.ERASE_CUSTOMER, answer.customer.customer_ref))
    elif isinstance(answer, SessionListAnswer):
        for item in answer.items:
            controls.append(render_control(OwnerAction.READ_SESSION, item.access.session_id))
    elif isinstance(answer, SessionAccessAnswer):
        if answer.access.request_pending:
            controls.append(render_control(OwnerAction.ANSWER_ACCESS_REQUEST, answer.access.session_id, stated_version=answer.access.access_version))
        controls.append(render_control(OwnerAction.GRANT_PROJECT, answer.access.session_id, stated_version=answer.access.access_version))
        for project_id in answer.access.granted_project_ids:
            controls.append(render_control(OwnerAction.SET_ACTIVE_PROJECT, answer.access.session_id, stated_version=answer.access.access_version))
            controls.append(render_control(OwnerAction.REVOKE_PROJECT, answer.access.session_id, stated_version=answer.access.access_version))
        controls.append(render_control(OwnerAction.SET_ACTIVE_PROJECT, answer.access.session_id, stated_version=answer.access.access_version))
        controls.append(render_control(OwnerAction.END_SESSION, answer.access.session_id, stated_version=answer.access.access_version))
    elif isinstance(answer, AuditViewAnswer):
        controls.append(render_control(OwnerAction.SHOW_CONFIRMATION))
    elif isinstance(answer, ImportUploadAnswer):
        controls.append(render_control(OwnerAction.SHOW_IMPORT_MAPPING))
        for project in answer.projects:
            controls.append(render_control(OwnerAction.SHOW_IMPORT_MAPPING, project.project_id))
    elif isinstance(answer, ImportMappingAnswer):
        controls.append(render_control(OwnerAction.SHOW_IMPORT_MAPPING))
        for project in answer.mapping.projects:
            controls.append(render_control(OwnerAction.SHOW_IMPORT_MAPPING, project.project_id))
        if answer.mapping.clean:
            controls.append(render_control(OwnerAction.SHOW_CONFIRMATION))
    elif isinstance(answer, ConfirmationStepAnswer):
        owner_action = confirmed_owner_action(answer.action)
        if owner_action is not None:
            controls.append(
                render_control(
                    owner_action,
                    answer.target,
                    request.values,
                    answer.shown_version,
                    answer.confirmation_value,
                )
            )

    if isinstance(answer, SignedInAnswer):
        content = "<p>signed_in</p>"
    else:
        content = render_value(answer)

    page = (
        "<!doctype html><html><head><meta charset=\"" + attribute(TEXT_ENCODING) +
        "\"><title>Owner</title></head><body><nav>" +
        "".join(controls) + "</nav><main>" + content + "</main></body></html>"
    )
    encoded = page.encode(TEXT_ENCODING)
    headers = [
        HeaderField(name=CONTENT_TYPE_HEADER, value="text/html; charset=" + TEXT_ENCODING),
        HeaderField(name=CONTENT_LENGTH_HEADER, value=str(len(encoded))),
        HeaderField(
            name=OWNER_CONTENT_SECURITY_POLICY_HEADER,
            value=OWNER_CONTENT_SECURITY_POLICY,
        ),
    ]
    if isinstance(answer, SignedInAnswer):
        cookie = OWNER_SESSION_COOKIE_NAME + "=" + answer.session_id
        for cookie_attribute in OWNER_SESSION_COOKIE_ATTRIBUTES:
            cookie += OWNER_SET_COOKIE_ATTRIBUTE_SEPARATOR + cookie_attribute
        headers.append(HeaderField(name=OWNER_SET_COOKIE_HEADER, value=cookie))

    status = SERVICE_ANSWER_STATUS
    if isinstance(answer, RefusedAnswer):
        for row in REFUSAL_HTTP_STATUSES:
            if row.code == answer.refusal.code:
                status = row.status
                break

    return HttpResponse(status=status, headers=tuple(headers), body=encoded)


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

    def empty_request(action: OwnerAction | None) -> OwnerRequest:
        return OwnerRequest(
            action=action,
            confirmation_value=None,
            csrf_value=None,
            declared_length=None,
            presented_credential=None,
            stated_version=None,
            target=None,
            values=empty_values(),
        )

    def one_header(name: str) -> str | None:
        values = [field.value for field in request.headers if field.name.lower() == name.lower()]
        return values[0] if len(values) == 1 else None

    route = None
    for candidate in OWNER_ACTIONS:
        if candidate.method == request.method and candidate.path == request.path:
            route = candidate
            break

    upload_body = None
    if route is not None and route.action == OwnerAction.UPLOAD_IMPORT:
        try:
            length_text = one_header(CONTENT_LENGTH_HEADER)
            declared_length = read_digits_text(length_text) if length_text is not None else None
            head = read_upload_head(
                body,
                one_header(CONTENT_TYPE_HEADER),
                declared_length,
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
        except Exception:
            owner_request = empty_request(route.action)
            upload_body = None
    else:
        try:
            owner_request = _read_owner_request(request, body)
        except Exception:
            owner_request = empty_request(route.action if route is not None else None)

    cookie_headers = [
        field.value
        for field in request.headers
        if field.name.lower() == OWNER_COOKIE_HEADER.lower()
    ]
    session_values = []
    for cookie_header in cookie_headers:
        for part in cookie_header.split(";"):
            name, separator, value = part.strip().partition("=")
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
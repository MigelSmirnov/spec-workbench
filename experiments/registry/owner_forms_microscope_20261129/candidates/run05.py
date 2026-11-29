from datetime import date, datetime
from decimal import Decimal
from enum import Enum
from html import escape
from urllib.parse import quote, quote_plus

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
        elements = []
        for part in parts:
            position = read_digits_text(part)
            if position is None:
                elements.append(PathElement(name=part, position=None))
            else:
                elements.append(PathElement(name=None, position=position))
        return tuple(elements)
    except Exception:
        return (PathElement(name=text, position=None),)


def _read_owner_request(request: HttpRequest, body: ByteStream) -> OwnerRequest:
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

    matched_action = None
    for route in OWNER_ACTIONS:
        if route.method == request.method and route.path == request.path:
            matched_action = route.action
            break

    def empty_request() -> OwnerRequest:
        return OwnerRequest(
            action=matched_action,
            confirmation_value=None,
            csrf_value=None,
            declared_length=None,
            presented_credential=None,
            stated_version=None,
            target=None,
            values=empty_values(),
        )

    def decode_component(value: str) -> str:
        result = bytearray()
        index = 0
        encoded = value.encode("ascii")
        while index < len(encoded):
            current = encoded[index]
            if current == 43:
                result.append(32)
                index += 1
            elif current == 37:
                if index + 2 >= len(encoded):
                    raise ValueError
                pair = encoded[index + 1:index + 3]
                try:
                    result.append(int(pair.decode("ascii"), 16))
                except Exception as error:
                    raise ValueError from error
                index += 3
            else:
                result.append(current)
                index += 1
        return bytes(result).decode(TEXT_ENCODING)

    def decode_pairs(encoded: str) -> tuple[tuple[str, str], ...]:
        if not encoded:
            return ()
        pairs = []
        for item in encoded.split("&"):
            name, separator, value = item.partition("=")
            if not separator:
                value = ""
            pairs.append((decode_component(name), decode_component(value)))
        return tuple(pairs)

    try:
        query_pairs = decode_pairs(request.query)
        target_values = tuple(value for name, value in query_pairs if name == OWNER_TARGET_PARAMETER)
        target = target_values[0] if len(target_values) == 1 else None

        if request.method == "GET":
            form_pairs = query_pairs
        elif request.method == "POST":
            content_types = tuple(
                field.value for field in request.headers
                if field.name.lower() == CONTENT_TYPE_HEADER.lower()
            )
            if len(content_types) != 1:
                form_pairs = ()
            else:
                media_type = content_types[0].split(";", 1)[0].strip().lower()
                if media_type != OWNER_FORM_MEDIA_TYPE.lower():
                    form_pairs = ()
                else:
                    chunks = []
                    while True:
                        chunk = body.read(65536)
                        if not chunk:
                            break
                        chunks.append(chunk)
                    form_pairs = decode_pairs(b"".join(chunks).decode(TEXT_ENCODING))
        else:
            form_pairs = ()

        csrf_values = tuple(value for name, value in form_pairs if name == OWNER_CSRF_FIELD)
        if len(csrf_values) > 1:
            raise ValueError
        csrf_value = csrf_values[0] if csrf_values else None

        field_rows = []
        for row in OWNER_FORM_FIELDS:
            field_rows.append((row, _read_form_path(row.name)))

        assignments = []
        seen_paths = set()
        for name, text in form_pairs:
            if name == OWNER_CSRF_FIELD or name == OWNER_TARGET_PARAMETER:
                continue
            actual_path = _read_form_path(name)
            selected = None
            for row, pattern in field_rows:
                if len(pattern) != len(actual_path):
                    continue
                matches = True
                for expected, actual in zip(pattern, actual_path):
                    if expected.name == OWNER_FORM_POSITION_MARK:
                        if actual.position is None:
                            matches = False
                            break
                    elif expected.name != actual.name or actual.position is not None:
                        matches = False
                        break
                if matches:
                    selected = (row, pattern)
                    break
            if selected is None:
                continue
            canonical = tuple(
                ("p", element.position) if element.position is not None
                else ("n", element.name)
                for element in actual_path
            )
            if canonical in seen_paths:
                raise ValueError
            seen_paths.add(canonical)
            row, pattern = selected
            if row.reads_as is FormValueKind.TEXT:
                value = text
            elif row.reads_as is FormValueKind.INTEGER:
                value = read_digits_text(text)
                if value is None:
                    raise ValueError
            elif row.reads_as is FormValueKind.BOOLEAN:
                if text == "true":
                    value = True
                elif text == "false":
                    value = False
                else:
                    raise ValueError
            elif row.reads_as is FormValueKind.MEMBER:
                value = text
            else:
                raise ValueError
            assignments.append((row, actual_path, value))

        def build_tree(entries: list[tuple[tuple[PathElement, ...], object]]) -> object:
            if not entries:
                return {}
            first_elements = tuple(path[0] for path, value in entries)
            positions = tuple(element.position for element in first_elements)
            if all(position is not None for position in positions):
                grouped = {}
                for path, value in entries:
                    position = path[0].position
                    if position is None:
                        raise ValueError
                    grouped.setdefault(position, []).append((path[1:], value))
                if set(grouped) != set(range(len(grouped))):
                    raise ValueError
                values = []
                for position in range(len(grouped)):
                    group = grouped[position]
                    if any(not path for path, value in group):
                        if len(group) != 1 or group[0][0]:
                            raise ValueError
                        values.append(group[0][1])
                    else:
                        values.append(build_tree(group))
                return tuple(values)
            if any(position is not None for position in positions):
                raise ValueError
            grouped = {}
            for path, value in entries:
                name = path[0].name
                if name is None:
                    raise ValueError
                grouped.setdefault(name, []).append((path[1:], value))
            result = {}
            for name, group in grouped.items():
                if any(not path for path, value in group):
                    if len(group) != 1 or group[0][0]:
                        raise ValueError
                    result[name] = group[0][1]
                else:
                    result[name] = build_tree(group)
            return result

        request_entries = []
        value_entries = []
        for row, path, value in assignments:
            entry = (path, value)
            if row.carrier is OwnerFormCarrier.REQUEST:
                request_entries.append(entry)
            elif row.carrier is OwnerFormCarrier.VALUES:
                value_entries.append(entry)

        request_data = build_tree(request_entries)
        values_data = build_tree(value_entries)
        if not isinstance(request_data, dict) or not isinstance(values_data, dict):
            raise ValueError

        values = OwnerValues.model_validate(values_data)
        return OwnerRequest(
            action=matched_action,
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
    def text_value(value: object) -> str:
        if value is None:
            return ""
        if isinstance(value, Enum):
            return str(value.value)
        if isinstance(value, datetime):
            return value.isoformat()
        if isinstance(value, date):
            return value.isoformat()
        if isinstance(value, bool):
            return "true" if value else "false"
        if isinstance(value, Decimal):
            return str(value)
        return str(value)

    def path_key(path: tuple[PathElement, ...]) -> tuple[tuple[str, object], ...]:
        return tuple(
            ("position", element.position) if element.position is not None
            else ("name", element.name)
            for element in path
        )

    def flatten(value: object, path: tuple[PathElement, ...] = ()) -> tuple[tuple[tuple[PathElement, ...], object], ...]:
        if isinstance(value, tuple):
            flattened = []
            for position, item in enumerate(value):
                flattened.extend(flatten(item, path + (PathElement(name=None, position=position),)))
            return tuple(flattened)
        items = model_items(value)
        if items is not None:
            flattened = []
            for name, item in items:
                flattened.extend(flatten(item, path + (PathElement(name=name, position=None),)))
            return tuple(flattened)
        return ((path, value),)

    answer_flat = flatten(answer)
    answer_by_suffix = {}
    for path, value in answer_flat:
        answer_by_suffix.setdefault(path_key(path), value)

    def find_suffix(path: tuple[PathElement, ...]) -> object:
        wanted = path_key(path)
        for candidate, value in answer_flat:
            key = path_key(candidate)
            if len(key) >= len(wanted) and key[-len(wanted):] == wanted:
                return value
        return None

    def route_for(action: OwnerAction):
        for route in OWNER_ACTIONS:
            if route.action is action:
                return route
        return None

    def control_kind(action: OwnerAction):
        for control_row in OWNER_ACTION_CONTROLS:
            if control_row.action is action:
                return control_row.control
        return OwnerControlKind.FORM

    def form_row(field_name: str):
        for row in OWNER_FORM_FIELDS:
            if row.name == field_name:
                return row
        return None

    def action_fields(action: OwnerAction, confirm_action: ConfirmedAction | None):
        effective = action
        if action is OwnerAction.SHOW_CONFIRMATION and confirm_action is not None:
            for confirmed in CONFIRMED_OWNER_ACTIONS:
                if confirmed.confirm_action is confirm_action:
                    effective = confirmed.owner_action
                    break
        return tuple(row for row in OWNER_ACTION_FIELDS if row.action is effective)

    def nested_value(root: object, wanted: tuple[PathElement, ...]) -> object:
        current = (((), root),)
        for wanted_element in wanted:
            next_values = []
            for prefix, value in current:
                if wanted_element.position is not None:
                    if isinstance(value, tuple) and wanted_element.position < len(value):
                        next_values.append((prefix, value[wanted_element.position]))
                else:
                    items = model_items(value)
                    if items is not None:
                        for name, item in items:
                            if name == wanted_element.name:
                                next_values.append((prefix, item))
            if not next_values:
                return None
            current = tuple(next_values)
        return current[0][1]

    def option_values(field_row) -> tuple[str, ...]:
        if field_row.reads_as is FormValueKind.BOOLEAN:
            return ("true", "false")
        if field_row.reads_as is not FormValueKind.MEMBER:
            return ()
        values = []
        for enum_class in (
            ConfirmedAction,
            CustomerTransition,
            OwnerAction,
            ProjectErasure,
            PointerStatus,
            ProjectStatus,
        ):
            for member in enum_class:
                values.append(str(member.value))
        return tuple(dict.fromkeys(values))

    def field_html(name: str, value: object, source: OwnerFormSource, row) -> str:
        escaped_name = escape(name, quote=True)
        rendered = text_value(value)
        if source is OwnerFormSource.PAGE:
            return '<input type="hidden" name="' + escaped_name + '" value="' + escape(rendered, quote=True) + '">'
        options = option_values(row)
        if options:
            pieces = ['<select name="' + escaped_name + '">']
            for option in options:
                selected = ' selected' if option == rendered else ''
                pieces.append(
                    '<option value="' + escape(option, quote=True) + '"' + selected + '>'
                    + escape(option) + '</option>'
                )
            pieces.append("</select>")
            return "".join(pieces)
        input_type = "number" if row.reads_as is FormValueKind.INTEGER else "text"
        return (
            '<input type="' + input_type + '" name="' + escaped_name
            + '" value="' + escape(rendered, quote=True) + '">'
        )

    def add_control(
        action: OwnerAction,
        target: str | None = None,
        carried: object = None,
        confirm_action: ConfirmedAction | None = None,
        stated_version: int | None = None,
        confirmation_value: str | None = None,
        owner_values: object = None,
    ) -> str:
        route = route_for(action)
        if route is None:
            return ""
        pairs = []
        if target is not None:
            pairs.append((OWNER_TARGET_PARAMETER, target))

        fields = action_fields(action, confirm_action)
        controls = []
        for action_field in fields:
            row = form_row(action_field.field)
            if row is None:
                continue
            pattern = _read_form_path(row.name)
            matching = []
            if carried is not None:
                for carried_path, carried_value in flatten(carried):
                    if len(carried_path) < len(pattern):
                        continue
                    actual = carried_path[-len(pattern):]
                    valid = True
                    for expected, found in zip(pattern, actual):
                        if expected.name == OWNER_FORM_POSITION_MARK:
                            if found.position is None:
                                valid = False
                                break
                        elif expected.name != found.name:
                            valid = False
                            break
                    if valid:
                        matching.append((actual, carried_value))
            if not matching:
                shown = None
                if action_field.source is OwnerFormSource.OWNER and owner_values is not None:
                    shown = nested_value(owner_values, pattern)
                elif action_field.source is OwnerFormSource.OWNER:
                    shown = find_suffix(pattern)
                matching.append((pattern, shown))
            for actual, value in matching:
                concrete = tuple(
                    PathElement(name=None, position=found.position)
                    if expected.name == OWNER_FORM_POSITION_MARK
                    else PathElement(name=expected.name, position=None)
                    for expected, found in zip(pattern, actual)
                )
                controls.append(field_html(_write_form_path(concrete), value, action_field.source, row))

        extras = []
        if route.is_change and csrf_value is not None:
            extras.append(
                '<input type="hidden" name="' + escape(OWNER_CSRF_FIELD, quote=True)
                + '" value="' + escape(csrf_value, quote=True) + '">'
            )
        if stated_version is not None:
            for row in OWNER_FORM_FIELDS:
                if row.carrier is OwnerFormCarrier.REQUEST and row.name.endswith("stated_version"):
                    extras.append(field_html(row.name, stated_version, OwnerFormSource.PAGE, row))
                    break
        if confirmation_value is not None:
            for row in OWNER_FORM_FIELDS:
                if row.carrier is OwnerFormCarrier.REQUEST and row.name.endswith("confirmation_value"):
                    extras.append(field_html(row.name, confirmation_value, OwnerFormSource.PAGE, row))
                    break

        if action is OwnerAction.CREATE_PROJECT:
            for action_field in fields:
                if action_field.field.endswith("request_id"):
                    row = form_row(action_field.field)
                    if row is not None:
                        controls.append(field_html(row.name, mint_identity(), OwnerFormSource.PAGE, row))

        query = "&".join(
            quote_plus(name, encoding=TEXT_ENCODING) + "=" + quote_plus(value, encoding=TEXT_ENCODING)
            for name, value in pairs
        )
        address = route.path + (("?" + query) if query else "")
        label = escape(text_value(action))

        if control_kind(action) is OwnerControlKind.LINK:
            return '<a href="' + escape(address, quote=True) + '">' + label + "</a>"

        enctype = ""
        file_field = ""
        if action is OwnerAction.UPLOAD_IMPORT:
            enctype = ' enctype="multipart/form-data"'
            file_field = '<input type="file" name="file">'

        return (
            '<form method="' + escape(route.method, quote=True) + '" action="'
            + escape(address, quote=True) + '"' + enctype + ">"
            + "".join(extras) + "".join(controls) + file_field
            + '<button type="submit">' + label + "</button></form>"
        )

    def render_value(value: object) -> str:
        if isinstance(value, tuple):
            return "<ol>" + "".join("<li>" + render_value(item) + "</li>" for item in value) + "</ol>"
        items = model_items(value)
        if items is not None:
            return "<dl>" + "".join(
                "<dt>" + escape(name) + "</dt><dd>" + render_value(item) + "</dd>"
                for name, item in items
            ) + "</dl>"
        return escape(text_value(value))

    controls = []
    unauthenticated = (
        isinstance(answer, RefusedAnswer)
        and answer.refusal.code is RefusalCode.UNAUTHENTICATED
    )
    if isinstance(answer, SignedOutAnswer) or unauthenticated:
        controls.append(add_control(OwnerAction.SIGN_IN))
    else:
        for action_name in OWNER_NAVIGATION_ACTIONS:
            for action in OwnerAction:
                if action.value == action_name or action.name == action_name:
                    controls.append(add_control(action))
                    break

    if isinstance(answer, ProjectListAnswer):
        controls.append(add_control(OwnerAction.CREATE_PROJECT))
        for item in answer.items:
            controls.append(add_control(OwnerAction.READ_PROJECT, item.project_id))
    elif isinstance(answer, ProjectCardAnswer):
        if isinstance(answer.card, ProjectCard):
            controls.append(add_control(
                OwnerAction.CORRECT_PROJECT,
                answer.card.project_id,
                owner_values=answer.card,
                stated_version=answer.card.revision,
            ))
            controls.append(add_control(OwnerAction.ADD_ROOM, answer.card.project_id))
            controls.append(add_control(OwnerAction.LIST_POINTERS, answer.card.project_id))
            for confirmation in PROJECT_STATUS_CONFIRMATIONS:
                if confirmation.status is answer.card.status:
                    controls.append(add_control(
                        OwnerAction.SHOW_CONFIRMATION,
                        answer.card.project_id,
                        confirm_action=confirmation.confirm_action,
                        stated_version=answer.card.revision,
                    ))
                    break
        elif isinstance(answer.card, AnonymisedProject):
            controls.append(add_control(OwnerAction.LIST_POINTERS, answer.card.project_id))
    elif isinstance(answer, PointersAnswer):
        controls.append(add_control(OwnerAction.PUBLISH_POINTER, request.target))
        for pointer in answer.pointers:
            if pointer.status is PointerStatus.PUBLISHED:
                controls.append(add_control(OwnerAction.WITHDRAW_POINTER, pointer.pointer_id))
    elif isinstance(answer, CustomerListAnswer):
        controls.append(add_control(OwnerAction.RECORD_CUSTOMER))
        for item in answer.items:
            controls.append(add_control(OwnerAction.READ_CUSTOMER, item.customer_ref))
    elif isinstance(answer, CustomerAnswer) and isinstance(answer.customer, CustomerDetail):
        controls.append(add_control(
            OwnerAction.CORRECT_CUSTOMER,
            answer.customer.customer_ref,
            owner_values=answer.customer,
            stated_version=answer.customer.revision,
        ))
        for transition in CustomerTransition:
            controls.append(add_control(
                OwnerAction.MARK_CUSTOMER,
                answer.customer.customer_ref,
                carried=OwnerValues(transition=transition),
                stated_version=answer.customer.revision,
            ))
        controls.append(add_control(
            OwnerAction.ERASE_CUSTOMER,
            answer.customer.customer_ref,
            stated_version=answer.customer.revision,
        ))
    elif isinstance(answer, SessionListAnswer):
        for item in answer.items:
            controls.append(add_control(OwnerAction.READ_SESSION, item.access.session_id))
    elif isinstance(answer, SessionAccessAnswer):
        if answer.access.request_pending:
            controls.append(add_control(OwnerAction.ANSWER_ACCESS_REQUEST, answer.access.session_id))
        controls.append(add_control(OwnerAction.GRANT_PROJECT, answer.access.session_id))
        for project_id in answer.access.granted_project_ids:
            controls.append(add_control(OwnerAction.SET_ACTIVE_PROJECT, answer.access.session_id))
            controls.append(add_control(OwnerAction.REVOKE_PROJECT, answer.access.session_id))
        controls.append(add_control(OwnerAction.SET_ACTIVE_PROJECT, answer.access.session_id))
        controls.append(add_control(OwnerAction.END_SESSION, answer.access.session_id))
    elif isinstance(answer, AuditViewAnswer):
        controls.append(add_control(
            OwnerAction.SHOW_CONFIRMATION,
            confirm_action=ConfirmedAction.ERASE_AUDIT_ENTRIES,
        ))
    elif isinstance(answer, ImportUploadAnswer):
        controls.append(add_control(OwnerAction.SHOW_IMPORT_MAPPING, carried=answer))
        for project in answer.projects:
            controls.append(add_control(OwnerAction.SHOW_IMPORT_MAPPING, carried=project))
    elif isinstance(answer, ImportMappingAnswer):
        controls.append(add_control(
            OwnerAction.SHOW_IMPORT_MAPPING,
            carried=answer.mapping,
            owner_values=answer.mapping,
        ))
        for project in answer.mapping.projects:
            controls.append(add_control(
                OwnerAction.SHOW_IMPORT_MAPPING,
                carried=project,
                owner_values=project,
            ))
        if answer.mapping.clean:
            controls.append(add_control(
                OwnerAction.SHOW_CONFIRMATION,
                confirm_action=ConfirmedAction.CONFIRM_IMPORT,
                carried=request.values.import_choices,
            ))
    elif isinstance(answer, ConfirmationStepAnswer):
        for confirmed in CONFIRMED_OWNER_ACTIONS:
            if confirmed.confirm_action is answer.action:
                controls.append(add_control(
                    confirmed.owner_action,
                    answer.target,
                    carried=answer.inputs,
                    stated_version=answer.shown_version,
                    confirmation_value=answer.confirmation_value,
                ))
                break

    if isinstance(answer, SignedInAnswer):
        rendered_answer = "<dl><dt>answer_kind</dt><dd>" + escape(answer.answer_kind) + "</dd></dl>"
    else:
        rendered_answer = render_value(answer)

    page = (
        "<!doctype html><html><head><meta charset=\""
        + escape(TEXT_ENCODING, quote=True)
        + "\"><title>Owner</title></head><body><nav>"
        + "".join(controls)
        + "</nav><main>"
        + rendered_answer
        + "</main></body></html>"
    )

    status = SERVICE_ANSWER_STATUS
    if isinstance(answer, RefusedAnswer):
        for row in REFUSAL_HTTP_STATUSES:
            if row.code is answer.refusal.code:
                status = row.status
                break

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
                raise ValueError("invalid path name")
            parts.append(element.name)
        else:
            if element.position is None or element.position < 0:
                raise ValueError("invalid path position")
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

    route = None
    for candidate in OWNER_ACTIONS:
        if candidate.method == request.method and candidate.path == request.path:
            route = candidate
            break

    upload_body = None
    if route is not None and route.action is OwnerAction.UPLOAD_IMPORT:
        try:
            content_type_values = tuple(
                field.value for field in request.headers
                if field.name.lower() == CONTENT_TYPE_HEADER.lower()
            )
            length_values = tuple(
                field.value for field in request.headers
                if field.name.lower() == CONTENT_LENGTH_HEADER.lower()
            )
            content_type = content_type_values[0] if len(content_type_values) == 1 else None
            declared_length = None
            if len(length_values) == 1:
                declared_length = read_digits_text(length_values[0])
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

    cookie_headers = tuple(
        field.value for field in request.headers
        if field.name.lower() == OWNER_COOKIE_HEADER.lower()
    )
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
        owner_request.action is OwnerAction.SHOW_CONFIRMATION
        and owner_request.values.confirm_action is ConfirmedAction.CONFIRM_IMPORT
    ):
        touches_upload = True

    admission = OwnerAdmission(
        csrf_value=owner_request.csrf_value,
        is_change=is_change,
        is_sign_out=owner_request.action is OwnerAction.SIGN_OUT,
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
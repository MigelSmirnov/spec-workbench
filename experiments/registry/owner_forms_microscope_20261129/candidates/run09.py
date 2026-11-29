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
    except Exception:
        parts = [text]
    result = []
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
                    return None
                found = row
        return found

    def read_value(row, text):
        if row.reads_as == FormValueKind.TEXT:
            return text
        if row.reads_as == FormValueKind.INTEGER:
            number = read_digits_text(text)
            if number is None:
                raise ValueError
            return number
        if row.reads_as == FormValueKind.BOOLEAN:
            if text == "true":
                return True
            if text == "false":
                return False
            raise ValueError
        if row.reads_as == FormValueKind.MEMBER:
            enum_types = (
                ConfirmedAction,
                CustomerTransition,
                OwnerAction,
                OwnerControlKind,
                OwnerFormCarrier,
                OwnerFormSource,
                PointerStatus,
                ProjectErasure,
                ProjectStatus,
                RefusalCode,
            )
            matches = []
            for enum_type in enum_types:
                for member in enum_type:
                    if member.value == text:
                        matches.append(member)
            if not matches:
                raise ValueError
            return matches[0]
        raise ValueError

    def insert(container, path, value):
        current = container
        for index, element in enumerate(path):
            last = index == len(path) - 1
            key = element.position if element.position is not None else element.name
            if key is None:
                raise ValueError
            if last:
                if key in current:
                    raise ValueError
                current[key] = value
            else:
                if key not in current:
                    current[key] = {}
                child = current[key]
                if not isinstance(child, dict):
                    raise ValueError
                current = child

    def materialise(value):
        if not isinstance(value, dict):
            return value
        integer_keys = [key for key in value if isinstance(key, int)]
        text_keys = [key for key in value if isinstance(key, str)]
        if integer_keys and text_keys:
            raise ValueError
        if integer_keys:
            ordered = sorted(integer_keys)
            if ordered != list(range(len(ordered))):
                raise ValueError
            return tuple(materialise(value[index]) for index in ordered)
        return {key: materialise(item) for key, item in value.items()}

    try:
        query_pairs = parse_qsl(
            request.query,
            keep_blank_values=True,
            strict_parsing=False,
            encoding=TEXT_ENCODING,
            errors="strict",
        )
        target_values = [value for name, value in query_pairs if name == OWNER_TARGET_PARAMETER]
        target = target_values[-1] if target_values else None

        if request.method == "GET":
            form_pairs = query_pairs
        elif request.method == "POST":
            content_type = None
            for header in request.headers:
                if header.name.lower() == CONTENT_TYPE_HEADER.lower():
                    content_type = header.value
            if content_type is None or content_type.split(";", 1)[0].strip() != OWNER_FORM_MEDIA_TYPE:
                form_pairs = ()
            else:
                chunks = []
                while True:
                    chunk = body.read(65536)
                    if not chunk:
                        break
                    chunks.append(chunk)
                form_text = b"".join(chunks).decode(TEXT_ENCODING, errors="strict")
                form_pairs = parse_qsl(
                    form_text,
                    keep_blank_values=True,
                    strict_parsing=False,
                    encoding=TEXT_ENCODING,
                    errors="strict",
                )
        else:
            form_pairs = ()

        csrf_values = [value for name, value in form_pairs if name == OWNER_CSRF_FIELD]
        if len(csrf_values) > 1:
            raise ValueError
        csrf_value = csrf_values[0] if csrf_values else None

        request_tree = {}
        values_tree = {}
        seen_paths = set()
        for name, text in form_pairs:
            if name == OWNER_CSRF_FIELD:
                continue
            path = _read_form_path(name)
            row = matching_row(path)
            if row is None:
                continue
            identity = tuple(
                ("p", element.position) if element.position is not None else ("n", element.name)
                for element in path
            )
            if identity in seen_paths:
                raise ValueError
            seen_paths.add(identity)
            converted = read_value(row, text)
            destination = request_tree if row.carrier == OwnerFormCarrier.REQUEST else values_tree
            insert(destination, path, converted)

        request_data = materialise(request_tree)
        values_data = materialise(values_tree)
        if not isinstance(request_data, dict) or not isinstance(values_data, dict):
            raise ValueError

        values = OwnerValues(
            access_answer=values_data.get("access_answer"),
            confirm_action=values_data.get("confirm_action"),
            customer=values_data.get("customer"),
            end_date=values_data.get("end_date"),
            erase_before=values_data.get("erase_before"),
            erasure=values_data.get("erasure"),
            file_digest=values_data.get("file_digest"),
            import_choices=values_data.get("import_choices"),
            list_choice=values_data.get("list_choice"),
            make_active=values_data.get("make_active"),
            pointer=values_data.get("pointer"),
            project=values_data.get("project"),
            project_id=values_data.get("project_id"),
            request_id=values_data.get("request_id"),
            room_name=values_data.get("room_name"),
            transition=values_data.get("transition"),
            upload_number=values_data.get("upload_number"),
        )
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
        return empty()


def _render_owner_page(request: OwnerRequest, answer: OperationAnswer, csrf_value: str | None) -> HttpResponse:
    def text_value(value) -> str:
        if value is None:
            return ""
        if isinstance(value, Enum):
            return str(value.value)
        if isinstance(value, bool):
            return "true" if value else "false"
        if isinstance(value, (date, datetime)):
            return value.isoformat()
        if isinstance(value, Decimal):
            return str(value)
        return str(value)

    def value_at(value, path: tuple[PathElement, ...]):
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

    def render_model(value, path=()):
        items = model_items(value)
        if items is not None:
            parts = ["<dl>"]
            for name, item in items:
                if isinstance(answer, SignedInAnswer) and not path and name in ("session_id", "csrf_value"):
                    continue
                parts.append("<dt>" + escape(name) + "</dt><dd>")
                parts.append(render_model(item, path + (PathElement(name=name, position=None),)))
                parts.append("</dd>")
            parts.append("</dl>")
            return "".join(parts)
        if isinstance(value, tuple):
            return "<ol>" + "".join(
                "<li>" + render_model(item, path + (PathElement(name=None, position=index),)) + "</li>"
                for index, item in enumerate(value)
            ) + "</ol>"
        return escape(text_value(value), quote=True)

    def route_for(action):
        for route in OWNER_ACTIONS:
            if route.action == action:
                return route
        return None

    def control_kind(action):
        for row in OWNER_ACTION_CONTROLS:
            if row.action == action:
                return row.control
        return None

    def form_row(field_name):
        for row in OWNER_FORM_FIELDS:
            if row.name == field_name:
                return row
        return None

    def request_field_name(field_name):
        for row in OWNER_FORM_FIELDS:
            if row.carrier != OwnerFormCarrier.REQUEST:
                continue
            path = _read_form_path(row.name)
            if path and path[-1].name == field_name:
                return row.name
        return None

    def action_fields(action, confirm_action):
        effective = action
        if action == OwnerAction.SHOW_CONFIRMATION and confirm_action is not None:
            for row in CONFIRMED_OWNER_ACTIONS:
                if row.confirm_action == confirm_action:
                    effective = row.owner_action
                    break
        result = []
        for row in OWNER_ACTION_FIELDS:
            if row.action == effective:
                result.append(row)
        return result

    def projected_value(action, row, position):
        path = _read_form_path(row.field)
        last_name = path[-1].name if path else None
        if action == OwnerAction.CORRECT_PROJECT and isinstance(answer, ProjectCardAnswer) and isinstance(answer.card, ProjectCard):
            if last_name == "floor_area":
                return answer.card.object_facts.floor_area_m2
            card_items = model_items(answer.card)
            if card_items is not None:
                for name, value in card_items:
                    if name == last_name:
                        return value
            object_items = model_items(answer.card.object_facts)
            if object_items is not None:
                for name, value in object_items:
                    if name == last_name:
                        return value
        if action == OwnerAction.CORRECT_CUSTOMER and isinstance(answer, CustomerAnswer) and isinstance(answer.customer, CustomerDetail):
            items = model_items(answer.customer)
            if items is not None:
                for name, value in items:
                    if name == last_name:
                        return value
        if action == OwnerAction.SHOW_IMPORT_MAPPING and isinstance(answer, ImportMappingAnswer) and position is not None:
            candidates = answer.mapping.projects if "picks" in row.field or "project" in row.field else answer.mapping.customers
            if position < len(candidates):
                items = model_items(candidates[position])
                if items is not None:
                    for name, value in items:
                        if name == last_name:
                            return value
        return None

    def concrete_paths(pattern, supplied):
        marker_indexes = [
            index for index, element in enumerate(pattern)
            if element.name == OWNER_FORM_POSITION_MARK
        ]
        if not marker_indexes:
            return [(pattern, supplied)]
        result = []

        def walk(prefix, index, current):
            if index == len(pattern):
                result.append((tuple(prefix), current))
                return
            element = pattern[index]
            if element.name == OWNER_FORM_POSITION_MARK:
                if isinstance(current, tuple):
                    for position, item in enumerate(current):
                        walk(prefix + [PathElement(name=None, position=position)], index + 1, item)
                return
            next_value = current
            items = model_items(current)
            if items is not None:
                for name, item in items:
                    if name == element.name:
                        next_value = item
                        break
            walk(prefix + [element], index + 1, next_value)

        walk([], 0, supplied)
        return result

    def render_input(name, row, value, immutable):
        shown = text_value(value)
        escaped_name = escape(name, quote=True)
        escaped_value = escape(shown, quote=True)
        if immutable:
            return '<input type="hidden" name="' + escaped_name + '" value="' + escaped_value + '">'
        if row.reads_as == FormValueKind.BOOLEAN:
            selected_true = ' selected' if value is True else ""
            selected_false = ' selected' if value is not True else ""
            return (
                '<label>' + escaped_name + '<select name="' + escaped_name + '">'
                '<option value="true"' + selected_true + '>true</option>'
                '<option value="false"' + selected_false + '>false</option>'
                '</select></label>'
            )
        if row.reads_as == FormValueKind.MEMBER:
            enum_types = (
                ConfirmedAction,
                CustomerTransition,
                PointerStatus,
                ProjectErasure,
                ProjectStatus,
            )
            members = ()
            for enum_type in enum_types:
                if isinstance(value, enum_type):
                    members = tuple(enum_type)
                    break
            if not members:
                lowered = row.field.lower()
                if "confirm" in lowered:
                    members = tuple(ConfirmedAction)
                elif "transition" in lowered:
                    members = tuple(CustomerTransition)
                elif "erasure" in lowered:
                    members = tuple(ProjectErasure)
            if members:
                options = []
                for member in members:
                    selected = ' selected' if value == member else ""
                    options.append(
                        '<option value="' + escape(str(member.value), quote=True) + '"' + selected + '>'
                        + escape(str(member.value)) + '</option>'
                    )
                return '<label>' + escaped_name + '<select name="' + escaped_name + '">' + "".join(options) + '</select></label>'
        input_type = "number" if row.reads_as == FormValueKind.INTEGER else "text"
        return (
            '<label>' + escaped_name + '<input type="' + input_type + '" name="'
            + escaped_name + '" value="' + escaped_value + '"></label>'
        )

    def render_control(action, target=None, supplied_values=None, stated_version=None,
                       confirm_action=None, confirmation_value=None):
        route = route_for(action)
        kind = control_kind(action)
        if route is None or kind is None:
            return ""
        query = ""
        if target is not None:
            query = "?" + urlencode({OWNER_TARGET_PARAMETER: target})
        address = route.path + query
        label = escape(str(action.value))
        if kind == OwnerControlKind.LINK:
            return '<a href="' + escape(address, quote=True) + '">' + label + '</a>'

        fields = []
        if route.is_change and csrf_value is not None:
            fields.append(
                '<input type="hidden" name="' + escape(OWNER_CSRF_FIELD, quote=True)
                + '" value="' + escape(csrf_value, quote=True) + '">'
            )
        if stated_version is not None:
            name = request_field_name("stated_version")
            if name is not None:
                fields.append(
                    '<input type="hidden" name="' + escape(name, quote=True)
                    + '" value="' + escape(str(stated_version), quote=True) + '">'
                )
        if confirmation_value is not None:
            name = request_field_name("confirmation_value")
            if name is not None:
                fields.append(
                    '<input type="hidden" name="' + escape(name, quote=True)
                    + '" value="' + escape(confirmation_value, quote=True) + '">'
                )

        values_source = supplied_values
        for field in action_fields(action, confirm_action):
            row = form_row(field.field)
            if row is None:
                continue
            pattern = _read_form_path(row.name)
            supplied = value_at(values_source, pattern) if values_source is not None else None
            position = None
            for element in pattern:
                if element.position is not None:
                    position = element.position
            if field.source == OwnerFormSource.OWNER:
                supplied = projected_value(action, field, position)
            expanded = concrete_paths(pattern, supplied)
            if not expanded and any(element.name == OWNER_FORM_POSITION_MARK for element in pattern):
                continue
            for path, item in expanded:
                fields.append(
                    render_input(
                        _write_form_path(path),
                        row,
                        item,
                        field.source == OwnerFormSource.PAGE,
                    )
                )

        if action == OwnerAction.CREATE_PROJECT:
            for row in OWNER_FORM_FIELDS:
                path = _read_form_path(row.name)
                if path and path[-1].name == "request_id":
                    fields.append(
                        '<input type="hidden" name="' + escape(row.name, quote=True)
                        + '" value="' + escape(mint_identity(), quote=True) + '">'
                    )
                    break

        enctype = ""
        if action == OwnerAction.UPLOAD_IMPORT:
            enctype = ' enctype="multipart/form-data"'
            fields.append('<input type="file" name="file">')
        return (
            '<form method="' + escape(route.method, quote=True) + '" action="'
            + escape(address, quote=True) + '"' + enctype + '>'
            + "".join(fields) + '<button type="submit">' + label + '</button></form>'
        )

    controls = []
    unauthenticated = isinstance(answer, RefusedAnswer) and answer.refusal.code == RefusalCode.UNAUTHENTICATED
    if isinstance(answer, SignedOutAnswer) or unauthenticated:
        controls.append(render_control(OwnerAction.SIGN_IN))
    else:
        for action_name in OWNER_NAVIGATION_ACTIONS:
            for action in OwnerAction:
                if action.value == action_name or action.name == action_name:
                    controls.append(render_control(action))
                    break

    if isinstance(answer, ProjectListAnswer):
        controls.append(render_control(OwnerAction.CREATE_PROJECT))
        for item in answer.items:
            controls.append(render_control(OwnerAction.READ_PROJECT, item.project_id))
    elif isinstance(answer, ProjectCardAnswer):
        if isinstance(answer.card, ProjectCard):
            controls.append(render_control(
                OwnerAction.CORRECT_PROJECT,
                answer.card.project_id,
                stated_version=answer.card.revision,
            ))
            controls.append(render_control(OwnerAction.ADD_ROOM, answer.card.project_id))
            controls.append(render_control(OwnerAction.LIST_POINTERS, answer.card.project_id))
            for row in PROJECT_STATUS_CONFIRMATIONS:
                if row.status == answer.card.status:
                    controls.append(render_control(
                        OwnerAction.SHOW_CONFIRMATION,
                        answer.card.project_id,
                        confirm_action=row.confirm_action,
                    ))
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
        controls.append(render_control(
            OwnerAction.CORRECT_CUSTOMER,
            answer.customer.customer_ref,
            stated_version=answer.customer.revision,
        ))
        for transition in CustomerTransition:
            transition_values = request.values.model_copy(update={"transition": transition})
            controls.append(render_control(
                OwnerAction.MARK_CUSTOMER,
                answer.customer.customer_ref,
                supplied_values=transition_values,
                stated_version=answer.customer.revision,
            ))
        controls.append(render_control(
            OwnerAction.ERASE_CUSTOMER,
            answer.customer.customer_ref,
            stated_version=answer.customer.revision,
        ))
    elif isinstance(answer, SessionListAnswer):
        for item in answer.items:
            controls.append(render_control(OwnerAction.READ_SESSION, item.access.session_id))
    elif isinstance(answer, SessionAccessAnswer):
        access = answer.access
        if access.request_pending:
            controls.append(render_control(
                OwnerAction.ANSWER_ACCESS_REQUEST,
                access.session_id,
                stated_version=access.access_version,
            ))
        controls.append(render_control(
            OwnerAction.GRANT_PROJECT,
            access.session_id,
            stated_version=access.access_version,
        ))
        for project_id in access.granted_project_ids:
            project_values = request.values.model_copy(update={"project_id": project_id})
            controls.append(render_control(
                OwnerAction.SET_ACTIVE_PROJECT,
                access.session_id,
                supplied_values=project_values,
                stated_version=access.access_version,
            ))
            controls.append(render_control(
                OwnerAction.REVOKE_PROJECT,
                access.session_id,
                supplied_values=project_values,
                stated_version=access.access_version,
            ))
        controls.append(render_control(
            OwnerAction.SET_ACTIVE_PROJECT,
            access.session_id,
            stated_version=access.access_version,
        ))
        controls.append(render_control(
            OwnerAction.END_SESSION,
            access.session_id,
            stated_version=access.access_version,
        ))
    elif isinstance(answer, AuditViewAnswer):
        controls.append(render_control(
            OwnerAction.SHOW_CONFIRMATION,
            confirm_action=ConfirmedAction.ERASE_AUDIT_ENTRIES,
        ))
    elif isinstance(answer, ImportUploadAnswer):
        controls.append(render_control(OwnerAction.SHOW_IMPORT_MAPPING))
    elif isinstance(answer, ImportMappingAnswer):
        controls.append(render_control(OwnerAction.SHOW_IMPORT_MAPPING))
        if answer.mapping.clean:
            controls.append(render_control(
                OwnerAction.SHOW_CONFIRMATION,
                confirm_action=ConfirmedAction.CONFIRM_IMPORT,
                supplied_values=request.values,
            ))
    elif isinstance(answer, ConfirmationStepAnswer):
        for row in CONFIRMED_OWNER_ACTIONS:
            if row.confirm_action == answer.action:
                controls.append(render_control(
                    row.owner_action,
                    answer.target,
                    supplied_values=answer.inputs,
                    stated_version=answer.shown_version,
                    confirm_action=answer.action,
                    confirmation_value=answer.confirmation_value,
                ))
                break

    status = SERVICE_ANSWER_STATUS
    if isinstance(answer, RefusedAnswer):
        for row in REFUSAL_HTTP_STATUSES:
            if row.code == answer.refusal.code:
                status = row.status
                break

    page = (
        "<!doctype html><html><head><meta charset=\""
        + escape(TEXT_ENCODING, quote=True)
        + "\"><title>Owner</title></head><body><nav>"
        + "".join(controls)
        + "</nav><main>"
        + render_model(answer)
        + "</main></body></html>"
    )
    headers = [
        HeaderField(
            name=OWNER_CONTENT_SECURITY_POLICY_HEADER,
            value=OWNER_CONTENT_SECURITY_POLICY,
        ),
        HeaderField(
            name=CONTENT_TYPE_HEADER,
            value="text/html; charset=" + TEXT_ENCODING,
        ),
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
        if (element.name is None) == (element.position is None):
            raise ValueError
        if element.position is not None:
            if element.position < 0:
                raise ValueError
            part = str(element.position)
            if read_digits_text(part) != element.position:
                raise ValueError
        else:
            if element.name is None or OWNER_FORM_PATH_SEPARATOR in element.name:
                raise ValueError
            part = element.name
        parts.append(part)
    return OWNER_FORM_PATH_SEPARATOR.join(parts)


def serve_owner_request(request: HttpRequest, body: ByteStream) -> HttpResponse:
    route = None
    for candidate in OWNER_ACTIONS:
        if candidate.method == request.method and candidate.path == request.path:
            route = candidate
            break

    def empty_owner_request(action) -> OwnerRequest:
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

    upload_body = None
    if route is not None and route.action == OwnerAction.UPLOAD_IMPORT:
        content_type = None
        declared_length = None
        for header in request.headers:
            if header.name.lower() == CONTENT_TYPE_HEADER.lower():
                content_type = header.value
            elif header.name.lower() == CONTENT_LENGTH_HEADER.lower():
                declared_length = read_digits_text(header.value)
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
        if head.delimiter is not None:
            upload_body = MultipartFileBody(body, head.delimiter)
    else:
        try:
            owner_request = _read_owner_request(request, body)
        except Exception:
            owner_request = empty_owner_request(route.action if route is not None else None)

    cookie_values = []
    for header in request.headers:
        if header.name.lower() != OWNER_COOKIE_HEADER.lower():
            continue
        for part in header.value.split(";"):
            name, separator, value = part.strip().partition("=")
            if separator and name == OWNER_SESSION_COOKIE_NAME:
                cookie_values.append(value)
    session_id = cookie_values[0] if len(cookie_values) == 1 else None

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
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

    def decode_fields(data: bytes) -> list[tuple[str, str]]:
        text = data.decode(TEXT_ENCODING)
        index = 0
        while index < len(text):
            if text[index] == "%":
                if index + 2 >= len(text) or any(
                    character not in "0123456789abcdefABCDEF"
                    for character in text[index + 1:index + 3]
                ):
                    raise ValueError
                index += 3
            else:
                index += 1
        return parse_qsl(
            text,
            keep_blank_values=True,
            strict_parsing=False,
            encoding=TEXT_ENCODING,
            errors="strict",
        )

    def read_all(stream: ByteStream) -> bytes:
        chunks = []
        while True:
            chunk = stream.read(65536)
            if not isinstance(chunk, bytes):
                raise ValueError
            if not chunk:
                return b"".join(chunks)
            chunks.append(chunk)

    def path_key(path: tuple[PathElement, ...]) -> tuple[tuple[str | None, int | None], ...]:
        return tuple((element.name, element.position) for element in path)

    def matching_row(path: tuple[PathElement, ...]):
        for row in OWNER_FORM_FIELDS:
            row_path = _read_form_path(row.name)
            if len(row_path) != len(path):
                continue
            matched = True
            for expected, actual in zip(row_path, path):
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

    def convert(row, text: str):
        if row.reads_as is FormValueKind.TEXT:
            return text
        if row.reads_as is FormValueKind.INTEGER:
            value = read_digits_text(text)
            if value is None:
                raise ValueError
            return value
        if row.reads_as is FormValueKind.BOOLEAN:
            if text == "true":
                return True
            if text == "false":
                return False
            raise ValueError
        if row.reads_as is FormValueKind.MEMBER:
            return text
        raise ValueError

    def insert(root: dict[str, object], path: tuple[PathElement, ...], value: object) -> None:
        current: object = root
        for offset, element in enumerate(path):
            final = offset == len(path) - 1
            following = None if final else path[offset + 1]
            if element.name is not None:
                if not isinstance(current, dict):
                    raise ValueError
                if final:
                    if element.name in current:
                        raise ValueError
                    current[element.name] = value
                else:
                    wanted: object = [] if following is not None and following.position is not None else {}
                    if element.name not in current:
                        current[element.name] = wanted
                    current = current[element.name]
            else:
                if element.position is None or not isinstance(current, list):
                    raise ValueError
                if element.position > len(current):
                    raise ValueError
                if final:
                    if element.position < len(current):
                        raise ValueError
                    current.append(value)
                else:
                    wanted = [] if following is not None and following.position is not None else {}
                    if element.position == len(current):
                        current.append(wanted)
                    current = current[element.position]

    try:
        query_fields = decode_fields(request.query.encode(TEXT_ENCODING))
        target_values = [value for name, value in query_fields if name == OWNER_TARGET_PARAMETER]
        target = target_values[-1] if target_values else None

        if request.method == "GET":
            fields = query_fields
        elif request.method == "POST":
            content_types = [
                field.value for field in request.headers
                if field.name.lower() == CONTENT_TYPE_HEADER.lower()
            ]
            media_type = content_types[-1].split(";", 1)[0].strip() if content_types else None
            if media_type != OWNER_FORM_MEDIA_TYPE:
                fields = []
            else:
                fields = decode_fields(read_all(body))
        else:
            fields = []

        csrf_values = [value for name, value in fields if name == OWNER_CSRF_FIELD]
        if len(csrf_values) > 1:
            raise ValueError
        csrf_value = csrf_values[0] if csrf_values else None

        request_data: dict[str, object] = {}
        values_data: dict[str, object] = {}
        used_paths: set[tuple[tuple[str | None, int | None], ...]] = set()

        for name, text in fields:
            if name == OWNER_CSRF_FIELD:
                continue
            path = _read_form_path(name)
            row = matching_row(path)
            if row is None:
                continue
            key = path_key(path)
            if key in used_paths:
                raise ValueError
            used_paths.add(key)
            converted = convert(row, text)
            destination = request_data if row.carrier is OwnerFormCarrier.REQUEST else values_data
            insert(destination, path, converted)

        values = OwnerValues.model_validate(values_data)
        return OwnerRequest.model_validate(
            {
                "action": action,
                "confirmation_value": request_data.get("confirmation_value"),
                "csrf_value": csrf_value,
                "declared_length": request_data.get("declared_length"),
                "presented_credential": request_data.get("presented_credential"),
                "stated_version": request_data.get("stated_version"),
                "target": target,
                "values": values,
            }
        )
    except Exception:
        return empty_request()


def _render_owner_page(
    request: OwnerRequest,
    answer: OperationAnswer,
    csrf_value: str | None,
) -> HttpResponse:
    def scalar_text(value: object) -> str:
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

    def field_value(value: object, path: tuple[PathElement, ...]) -> object:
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

    def form_row(name: str):
        wanted = _read_form_path(name)
        for row in OWNER_FORM_FIELDS:
            candidate = _read_form_path(row.name)
            if len(candidate) != len(wanted):
                continue
            matched = True
            for left, right in zip(candidate, wanted):
                if left.name == OWNER_FORM_POSITION_MARK:
                    if right.position is None:
                        matched = False
                        break
                elif left.name != right.name:
                    matched = False
                    break
            if matched:
                return row
        return None

    def route_for(action: OwnerAction):
        for route in OWNER_ACTIONS:
            if route.action is action:
                return route
        return None

    def control_kind(action: OwnerAction):
        for row in OWNER_ACTION_CONTROLS:
            if row.action is action:
                return row.control
        return None

    def value_from_request(name: str) -> object:
        row = form_row(name)
        if row is None:
            return None
        path = _read_form_path(name)
        if row.carrier is OwnerFormCarrier.VALUES:
            return field_value(request.values, path)
        return field_value(request, path)

    def expand(
        value: object,
        path: tuple[PathElement, ...],
    ) -> list[tuple[tuple[PathElement, ...], object]]:
        if isinstance(value, tuple):
            result = []
            for position, item in enumerate(value):
                result.extend(
                    expand(item, path + (PathElement(name=None, position=position),))
                )
            return result
        items = model_items(value)
        if items is not None:
            result = []
            for name, item in items:
                result.extend(
                    expand(item, path + (PathElement(name=name, position=None),))
                )
            return result
        return [(path, value)]

    def render_input(name: str, value: object, owner_editable: bool, row) -> str:
        escaped_name = escape(name, quote=True)
        selected_text = scalar_text(value)
        if owner_editable and row.reads_as is FormValueKind.BOOLEAN:
            options = []
            for option in ("true", "false"):
                selected = " selected" if option == selected_text else ""
                options.append(
                    '<option value="' + option + '"' + selected + ">" + option + "</option>"
                )
            return '<select name="' + escaped_name + '">' + "".join(options) + "</select>"
        if owner_editable and row.reads_as is FormValueKind.MEMBER:
            choices: tuple[object, ...] = ()
            last = _read_form_path(row.name)[-1]
            member_name = last.name
            if member_name == "confirm_action":
                choices = tuple(ConfirmedAction)
            elif member_name == "transition":
                choices = tuple(CustomerTransition)
            elif member_name == "erasure":
                choices = tuple(ProjectErasure)
            elif member_name == "status":
                choices = tuple(ProjectStatus)
            elif member_name == "pointer_status":
                choices = tuple(PointerStatus)
            if choices:
                options = []
                for choice in choices:
                    option = scalar_text(choice)
                    selected = " selected" if option == selected_text else ""
                    options.append(
                        '<option value="' + escape(option, quote=True) + '"' + selected + ">"
                        + escape(option) + "</option>"
                    )
                return '<select name="' + escaped_name + '">' + "".join(options) + "</select>"
        input_type = "text" if owner_editable else "hidden"
        return (
            '<input type="' + input_type + '" name="' + escaped_name
            + '" value="' + escape(selected_text, quote=True) + '">'
        )

    def effective_action(action: OwnerAction, supplied: dict[str, object]) -> OwnerAction:
        if action is not OwnerAction.SHOW_CONFIRMATION:
            return action
        confirm = supplied.get("confirm_action", value_from_request("confirm_action"))
        for row in CONFIRMED_OWNER_ACTIONS:
            if confirm is row.confirm_action or confirm == row.confirm_action.value:
                return row.owner_action
        return action

    def render_control(
        action: OwnerAction,
        target: str | None = None,
        supplied: dict[str, object] | None = None,
    ) -> str:
        supplied_values = {} if supplied is None else supplied
        route = route_for(action)
        kind = control_kind(action)
        if route is None or kind is None:
            return ""
        parameters = []
        if target is not None:
            parameters.append((OWNER_TARGET_PARAMETER, target))
        address = route.path
        if parameters:
            address += "?" + urlencode(parameters)
        label = escape(scalar_text(action))
        if kind is OwnerControlKind.LINK:
            return '<a href="' + escape(address, quote=True) + '">' + label + "</a>"

        pieces = [
            '<form method="' + escape(route.method.lower(), quote=True) + '" action="'
            + escape(address, quote=True) + '"'
        ]
        if action is OwnerAction.UPLOAD_IMPORT:
            pieces.append(' enctype="multipart/form-data"')
        pieces.append(">")

        if route.is_change and csrf_value is not None:
            pieces.append(
                '<input type="hidden" name="' + escape(OWNER_CSRF_FIELD, quote=True)
                + '" value="' + escape(csrf_value, quote=True) + '">'
            )

        selected_action = effective_action(action, supplied_values)
        action_fields = [
            row for row in OWNER_ACTION_FIELDS if row.action is selected_action
        ]

        if selected_action is OwnerAction.CREATE_PROJECT:
            supplied_values = dict(supplied_values)
            supplied_values.setdefault("request_id", mint_identity())

        written: set[str] = set()
        for action_field in action_fields:
            row = form_row(action_field.field)
            if row is None:
                continue
            base_path = _read_form_path(action_field.field)
            value = supplied_values.get(action_field.field)
            if value is None:
                value = supplied_values.get(
                    base_path[-1].name if base_path[-1].name is not None else ""
                )
            if value is None:
                value = value_from_request(action_field.field)
            expanded = expand(value, ())
            if not expanded:
                expanded = [((), None)]
            for suffix, item in expanded:
                concrete = []
                suffix_index = 0
                for element in base_path:
                    if element.name == OWNER_FORM_POSITION_MARK:
                        if suffix_index >= len(suffix):
                            concrete = []
                            break
                        concrete.append(suffix[suffix_index])
                        suffix_index += 1
                    else:
                        concrete.append(element)
                concrete.extend(suffix[suffix_index:])
                if not concrete:
                    continue
                name = _write_form_path(tuple(concrete))
                if name in written:
                    continue
                written.add(name)
                pieces.append(
                    render_input(
                        name,
                        item,
                        action_field.source is OwnerFormSource.OWNER,
                        row,
                    )
                )

        for name, value in supplied_values.items():
            row = form_row(name)
            if row is None or name in written:
                continue
            for concrete_path, item in expand(value, _read_form_path(name)):
                concrete_name = _write_form_path(concrete_path)
                if concrete_name in written:
                    continue
                written.add(concrete_name)
                pieces.append(render_input(concrete_name, item, False, row))

        if action is OwnerAction.UPLOAD_IMPORT:
            pieces.append('<input type="file" name="file">')
        pieces.append('<button type="submit">' + label + "</button></form>")
        return "".join(pieces)

    def model_field(value: object, name: str) -> object:
        items = model_items(value)
        if items is None:
            return None
        for field_name, field_value_item in items:
            if field_name == name:
                return field_value_item
        return None

    def render_value(value: object) -> str:
        if isinstance(value, tuple):
            return "<ol>" + "".join("<li>" + render_value(item) + "</li>" for item in value) + "</ol>"
        items = model_items(value)
        if items is not None:
            return "<dl>" + "".join(
                "<dt>" + escape(name) + "</dt><dd>" + render_value(item) + "</dd>"
                for name, item in items
            ) + "</dl>"
        return escape(scalar_text(value))

    unauthenticated = (
        isinstance(answer, RefusedAnswer)
        and answer.refusal.code is RefusalCode.UNAUTHENTICATED
    )

    controls = []
    if isinstance(answer, SignedOutAnswer) or unauthenticated:
        controls.append(render_control(OwnerAction.SIGN_IN))
    else:
        for action_name in OWNER_NAVIGATION_ACTIONS:
            for navigation_action in OwnerAction:
                if navigation_action.value == action_name:
                    controls.append(render_control(navigation_action))
                    break

    if isinstance(answer, ProjectListAnswer):
        controls.append(render_control(OwnerAction.CREATE_PROJECT))
        for item in answer.items:
            controls.append(
                render_control(
                    OwnerAction.READ_PROJECT,
                    scalar_text(model_field(item, "project_id")),
                )
            )
    elif isinstance(answer, ProjectCardAnswer):
        project_id = scalar_text(model_field(answer.card, "project_id"))
        if isinstance(answer.card, ProjectCard):
            controls.append(
                render_control(
                    OwnerAction.CORRECT_PROJECT,
                    project_id,
                    {
                        "project_id": answer.card.project_id,
                        "stated_version": answer.card.revision,
                    },
                )
            )
            controls.append(render_control(OwnerAction.ADD_ROOM, project_id))
            controls.append(render_control(OwnerAction.LIST_POINTERS, project_id))
            for confirmation in PROJECT_STATUS_CONFIRMATIONS:
                if confirmation.status is answer.card.status:
                    controls.append(
                        render_control(
                            OwnerAction.SHOW_CONFIRMATION,
                            project_id,
                            {"confirm_action": confirmation.confirm_action},
                        )
                    )
                    break
        elif isinstance(answer.card, AnonymisedProject):
            controls.append(render_control(OwnerAction.LIST_POINTERS, project_id))
    elif isinstance(answer, PointersAnswer):
        controls.append(render_control(OwnerAction.PUBLISH_POINTER, request.target))
        for pointer in answer.pointers:
            if model_field(pointer, "status") is PointerStatus.PUBLISHED:
                controls.append(
                    render_control(
                        OwnerAction.WITHDRAW_POINTER,
                        scalar_text(model_field(pointer, "pointer_id")),
                    )
                )
    elif isinstance(answer, CustomerListAnswer):
        controls.append(render_control(OwnerAction.RECORD_CUSTOMER))
        for item in answer.items:
            controls.append(
                render_control(
                    OwnerAction.READ_CUSTOMER,
                    scalar_text(model_field(item, "customer_ref")),
                )
            )
    elif isinstance(answer, CustomerAnswer) and isinstance(answer.customer, CustomerDetail):
        controls.append(
            render_control(
                OwnerAction.CORRECT_CUSTOMER,
                answer.customer.customer_ref,
                {
                    "stated_version": answer.customer.revision,
                },
            )
        )
        for transition in CustomerTransition:
            controls.append(
                render_control(
                    OwnerAction.MARK_CUSTOMER,
                    answer.customer.customer_ref,
                    {"transition": transition, "stated_version": answer.customer.revision},
                )
            )
        controls.append(
            render_control(OwnerAction.ERASE_CUSTOMER, answer.customer.customer_ref)
        )
    elif isinstance(answer, SessionListAnswer):
        for item in answer.items:
            access = model_field(item, "access")
            controls.append(
                render_control(
                    OwnerAction.READ_SESSION,
                    scalar_text(model_field(access, "session_id")),
                )
            )
    elif isinstance(answer, SessionAccessAnswer):
        access = answer.access
        if access.request_pending:
            controls.append(
                render_control(
                    OwnerAction.ANSWER_ACCESS_REQUEST,
                    access.session_id,
                    {"stated_version": access.access_version},
                )
            )
        controls.append(render_control(OwnerAction.GRANT_PROJECT, access.session_id))
        for project_id in access.granted_project_ids:
            controls.append(
                render_control(
                    OwnerAction.SET_ACTIVE_PROJECT,
                    access.session_id,
                    {
                        "project_id": project_id,
                        "make_active": True,
                        "stated_version": access.access_version,
                    },
                )
            )
            controls.append(
                render_control(
                    OwnerAction.REVOKE_PROJECT,
                    access.session_id,
                    {
                        "project_id": project_id,
                        "stated_version": access.access_version,
                    },
                )
            )
        controls.append(
            render_control(
                OwnerAction.SET_ACTIVE_PROJECT,
                access.session_id,
                {
                    "make_active": False,
                    "stated_version": access.access_version,
                },
            )
        )
        controls.append(render_control(OwnerAction.END_SESSION, access.session_id))
    elif isinstance(answer, AuditViewAnswer):
        controls.append(
            render_control(
                OwnerAction.SHOW_CONFIRMATION,
                supplied={"confirm_action": ConfirmedAction.ERASE_AUDIT_ENTRIES},
            )
        )
    elif isinstance(answer, ImportUploadAnswer):
        controls.append(
            render_control(
                OwnerAction.SHOW_IMPORT_MAPPING,
                supplied={
                    "file_digest": answer.file_digest,
                    "upload_number": answer.upload_number,
                },
            )
        )
        for project in answer.projects:
            controls.append(
                render_control(
                    OwnerAction.SHOW_IMPORT_MAPPING,
                    supplied={
                        "file_digest": answer.file_digest,
                        "upload_number": answer.upload_number,
                        "project_id": model_field(project, "project_id"),
                    },
                )
            )
    elif isinstance(answer, ImportMappingAnswer):
        controls.append(
            render_control(
                OwnerAction.SHOW_IMPORT_MAPPING,
                supplied={"file_digest": answer.file_digest},
            )
        )
        if answer.mapping.clean:
            controls.append(
                render_control(
                    OwnerAction.SHOW_CONFIRMATION,
                    supplied={
                        "confirm_action": ConfirmedAction.CONFIRM_IMPORT,
                        "file_digest": answer.file_digest,
                        "import_choices": request.values.import_choices,
                    },
                )
            )
    elif isinstance(answer, ConfirmationStepAnswer):
        for confirmed in CONFIRMED_OWNER_ACTIONS:
            if confirmed.confirm_action is answer.action:
                supplied = {
                    "confirmation_value": answer.confirmation_value,
                    "stated_version": answer.shown_version,
                }
                input_items = model_items(answer.inputs)
                if input_items is not None:
                    for name, value in input_items:
                        if name != "input_kind":
                            supplied[name] = value
                controls.append(
                    render_control(confirmed.owner_action, answer.target, supplied)
                )
                break

    if isinstance(answer, SignedInAnswer):
        visible_answer = {
            "answer_kind": answer.answer_kind,
        }
        content = render_value(visible_answer)
    else:
        content = render_value(answer)

    document = (
        "<!doctype html><html><head><meta charset=\""
        + escape(TEXT_ENCODING, quote=True)
        + "\"><title>Owner</title></head><body><nav>"
        + "".join(controls)
        + "</nav><main>"
        + content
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
        body=document.encode(TEXT_ENCODING),
        headers=tuple(headers),
        status=status,
    )


def _write_form_path(path: tuple[PathElement, ...]) -> str:
    parts = []
    for element in path:
        has_name = element.name is not None
        has_position = element.position is not None
        if has_name == has_position:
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

    parsed_request: OwnerRequest
    upload_body: UploadBody | None = None

    if route is not None and route.action is OwnerAction.UPLOAD_IMPORT:
        try:
            content_type_values = [
                field.value for field in request.headers
                if field.name.lower() == CONTENT_TYPE_HEADER.lower()
            ]
            length_values = [
                field.value for field in request.headers
                if field.name.lower() == CONTENT_LENGTH_HEADER.lower()
            ]
            content_type = content_type_values[-1] if content_type_values else None
            declared_length = (
                read_digits_text(length_values[-1]) if length_values else None
            )
            head = read_upload_head(body, content_type, declared_length)
        except Exception:
            head = UploadHead(
                csrf_value=None,
                delimiter=None,
                file_declared_length=None,
            )
        parsed_request = OwnerRequest(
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
        try:
            parsed_request = _read_owner_request(request, body)
        except Exception:
            parsed_request = empty_request(route.action if route is not None else None)

    cookie_values = []
    for header in request.headers:
        if header.name.lower() != OWNER_COOKIE_HEADER.lower():
            continue
        for component in header.value.split(";"):
            pair = component.strip().split("=", 1)
            if len(pair) == 2 and pair[0].strip() == OWNER_SESSION_COOKIE_NAME:
                cookie_values.append(pair[1].strip())
    session_id = cookie_values[0] if len(cookie_values) == 1 else None

    touches_upload = route.touches_upload if route is not None else False
    if (
        parsed_request.action is OwnerAction.SHOW_CONFIRMATION
        and parsed_request.values.confirm_action is ConfirmedAction.CONFIRM_IMPORT
    ):
        touches_upload = True

    admission = OwnerAdmission(
        csrf_value=parsed_request.csrf_value,
        is_change=route.is_change if route is not None else False,
        is_sign_out=parsed_request.action is OwnerAction.SIGN_OUT,
        session_id=session_id,
        touches_upload=touches_upload,
    )
    answer = perform_owner_operation(admission, parsed_request, upload_body)
    rendered_csrf = (
        answer.csrf_value
        if isinstance(answer, SignedInAnswer)
        else give_session_csrf(session_id)
    )
    return _render_owner_page(parsed_request, answer, rendered_csrf)
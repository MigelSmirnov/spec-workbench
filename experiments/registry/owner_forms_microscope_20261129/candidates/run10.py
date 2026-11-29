from datetime import date, datetime
from decimal import Decimal
from enum import Enum
from html import escape
from urllib.parse import parse_qsl, urlencode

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

    def invalid() -> OwnerRequest:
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

    def header_value(name: str) -> str | None:
        values = tuple(field.value for field in request.headers if field.name.lower() == name.lower())
        return values[0] if len(values) == 1 else None

    def read_stream() -> bytes:
        chunks: list[bytes] = []
        while True:
            chunk = body.read(65536)
            if not isinstance(chunk, bytes):
                raise ValueError
            if not chunk:
                return b"".join(chunks)
            chunks.append(chunk)

    def valid_percent_encoding(text: str) -> bool:
        index = 0
        hexadecimal = "0123456789abcdefABCDEF"
        while index < len(text):
            if text[index] == "%":
                if index + 2 >= len(text):
                    return False
                if text[index + 1] not in hexadecimal or text[index + 2] not in hexadecimal:
                    return False
                index += 3
            else:
                index += 1
        return True

    def decode_fields(text: str) -> tuple[tuple[str, str], ...]:
        if not valid_percent_encoding(text):
            raise ValueError
        return tuple(
            parse_qsl(
                text,
                keep_blank_values=True,
                strict_parsing=False,
                encoding=TEXT_ENCODING,
                errors="strict",
            )
        )

    def path_matches(pattern: tuple[PathElement, ...], actual: tuple[PathElement, ...]) -> bool:
        if len(pattern) != len(actual):
            return False
        for expected, received in zip(pattern, actual):
            if expected.name == OWNER_FORM_POSITION_MARK:
                if received.name is not None or received.position is None:
                    return False
            elif expected.name != received.name or expected.position != received.position:
                return False
        return True

    def converted_value(kind: FormValueKind, text: str) -> object:
        if kind == FormValueKind.TEXT:
            return text
        if kind == FormValueKind.INTEGER:
            number = read_digits_text(text)
            if number is None:
                raise ValueError
            return number
        if kind == FormValueKind.BOOLEAN:
            if text == "true":
                return True
            if text == "false":
                return False
            raise ValueError
        if kind == FormValueKind.MEMBER:
            if text == "":
                raise ValueError
            return text
        raise ValueError

    def insert_value(root: dict[str, object], path: tuple[PathElement, ...], value: object) -> None:
        current: object = root
        for index, element in enumerate(path):
            last = index == len(path) - 1
            next_is_position = not last and path[index + 1].position is not None
            if element.name is not None:
                if not isinstance(current, dict):
                    raise ValueError
                if last:
                    if element.name in current:
                        raise ValueError
                    current[element.name] = value
                else:
                    if element.name not in current:
                        current[element.name] = [] if next_is_position else {}
                    current = current[element.name]
            elif element.position is not None:
                if not isinstance(current, list) or element.position < 0:
                    raise ValueError
                if element.position > len(current):
                    raise ValueError
                if last:
                    if element.position < len(current):
                        raise ValueError
                    current.append(value)
                else:
                    if element.position == len(current):
                        current.append([] if next_is_position else {})
                    current = current[element.position]
            else:
                raise ValueError

    try:
        query_fields = decode_fields(request.query)
        target_values = tuple(value for name, value in query_fields if name == OWNER_TARGET_PARAMETER)
        target = target_values[0] if len(target_values) == 1 else None

        if request.method == "GET":
            source_fields = query_fields
        elif request.method == "POST":
            content_type = header_value(CONTENT_TYPE_HEADER)
            if content_type is None or content_type.split(";", 1)[0].strip().lower() != OWNER_FORM_MEDIA_TYPE.lower():
                source_fields = ()
            else:
                source_fields = decode_fields(read_stream().decode(TEXT_ENCODING, errors="strict"))
        else:
            source_fields = ()

        csrf_values = tuple(value for name, value in source_fields if name == OWNER_CSRF_FIELD)
        if len(csrf_values) > 1:
            raise ValueError
        csrf_value = csrf_values[0] if csrf_values else None

        request_data: dict[str, object] = {}
        values_data: dict[str, object] = {}
        occupied: set[tuple[tuple[str | None, int | None], ...]] = set()

        field_patterns = tuple((row, _read_form_path(row.name)) for row in OWNER_FORM_FIELDS)
        for field_name, field_text in source_fields:
            if field_name == OWNER_CSRF_FIELD:
                continue
            actual_path = _read_form_path(field_name)
            matches = tuple(
                (row, pattern)
                for row, pattern in field_patterns
                if path_matches(pattern, actual_path)
            )
            if not matches:
                continue
            if len(matches) != 1:
                raise ValueError
            row, pattern = matches[0]
            canonical = tuple(
                (
                    expected.name if expected.name != OWNER_FORM_POSITION_MARK else None,
                    received.position if expected.name == OWNER_FORM_POSITION_MARK else expected.position,
                )
                for expected, received in zip(pattern, actual_path)
            )
            if canonical in occupied:
                raise ValueError
            occupied.add(canonical)
            converted = converted_value(row.reads_as, field_text)
            destination = request_data if row.carrier == OwnerFormCarrier.REQUEST else values_data
            insert_value(destination, actual_path, converted)

        values = OwnerValues.model_validate(values_data)
        parsed = OwnerRequest.model_validate(
            {
                "action": matched_action,
                "confirmation_value": request_data.get("confirmation_value"),
                "csrf_value": csrf_value,
                "declared_length": request_data.get("declared_length"),
                "presented_credential": request_data.get("presented_credential"),
                "stated_version": request_data.get("stated_version"),
                "target": target,
                "values": values,
            }
        )
        return parsed
    except Exception:
        return invalid()


def _render_owner_page(
    request: OwnerRequest,
    answer: OperationAnswer,
    csrf_value: str | None,
) -> HttpResponse:
    def text_value(value: object) -> str:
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

    def flatten(value: object, path: tuple[PathElement, ...] = ()) -> tuple[tuple[tuple[PathElement, ...], object], ...]:
        items = model_items(value)
        if items is not None:
            result: list[tuple[tuple[PathElement, ...], object]] = []
            for name, child in items:
                result.extend(flatten(child, path + (PathElement(name=name, position=None),)))
            return tuple(result)
        if isinstance(value, tuple):
            result = []
            for position, child in enumerate(value):
                result.extend(flatten(child, path + (PathElement(name=None, position=position),)))
            return tuple(result)
        return ((path, value),)

    def leaf_name(path: tuple[PathElement, ...]) -> str | None:
        for element in reversed(path):
            if element.name is not None:
                return element.name
        return None

    def lookup(value: object, wanted: tuple[PathElement, ...]) -> object | None:
        wanted_names = tuple(element.name for element in wanted if element.name not in (None, OWNER_FORM_POSITION_MARK))
        wanted_positions = tuple(element.position for element in wanted if element.position is not None)
        for path, item in flatten(value):
            names = tuple(element.name for element in path if element.name is not None)
            positions = tuple(element.position for element in path if element.position is not None)
            if names[-len(wanted_names):] == wanted_names and positions[-len(wanted_positions):] == wanted_positions:
                return item
        return None

    def form_row(name: str):
        wanted = _read_form_path(name)
        for row in OWNER_FORM_FIELDS:
            pattern = _read_form_path(row.name)
            if len(pattern) != len(wanted):
                continue
            same = True
            for left, right in zip(pattern, wanted):
                if left.name == OWNER_FORM_POSITION_MARK:
                    if right.position is None:
                        same = False
                elif left.name != right.name or left.position != right.position:
                    same = False
            if same:
                return row
        return None

    def field_name(pattern_text: str, positions: tuple[int, ...]) -> str:
        pattern = _read_form_path(pattern_text)
        position_index = 0
        actual: list[PathElement] = []
        for element in pattern:
            if element.name == OWNER_FORM_POSITION_MARK:
                if position_index >= len(positions):
                    raise ValueError
                actual.append(PathElement(name=None, position=positions[position_index]))
                position_index += 1
            else:
                actual.append(element)
        if position_index != len(positions):
            raise ValueError
        return _write_form_path(tuple(actual))

    def route_for(action: OwnerAction):
        for route in OWNER_ACTIONS:
            if route.action == action:
                return route
        return None

    def control_kind(action: OwnerAction) -> OwnerControlKind | None:
        for control in OWNER_ACTION_CONTROLS:
            if control.action == action:
                return control.control
        return None

    def effective_action(action: OwnerAction, payload: object) -> OwnerAction:
        if action == OwnerAction.SHOW_CONFIRMATION:
            confirm_value = lookup(payload, (PathElement(name="confirm_action", position=None),))
            for confirmed in CONFIRMED_OWNER_ACTIONS:
                if confirm_value == confirmed.confirm_action:
                    return confirmed.owner_action
                if isinstance(confirm_value, str) and confirm_value == confirmed.confirm_action.value:
                    return confirmed.owner_action
        return action

    answer_flat = flatten(answer)
    answer_by_name: dict[str, object] = {}
    for path, value in answer_flat:
        name = leaf_name(path)
        if name is not None and name not in answer_by_name:
            answer_by_name[name] = value
    if "floor_area_m2" in answer_by_name:
        answer_by_name["floor_area"] = answer_by_name["floor_area_m2"]

    def render_field(
        action: OwnerAction,
        field: str,
        source: OwnerFormSource,
        payload: object,
        positions: tuple[int, ...] = (),
    ) -> str:
        row = form_row(field_name(field, positions))
        if row is None:
            return ""
        name = field_name(row.name, positions)
        path = _read_form_path(name)
        if source == OwnerFormSource.PAGE:
            value = lookup(payload, path)
        else:
            last = leaf_name(path)
            value = answer_by_name.get(last) if last is not None else None

        escaped_name = escape(name, quote=True)
        escaped_value = escape(text_value(value), quote=True)
        if source == OwnerFormSource.PAGE:
            return f'<input type="hidden" name="{escaped_name}" value="{escaped_value}">'

        if row.reads_as == FormValueKind.BOOLEAN:
            chosen = value if isinstance(value, bool) else False
            false_selected = " selected" if not chosen else ""
            true_selected = " selected" if chosen else ""
            return (
                f'<label>{escaped_name}<select name="{escaped_name}">'
                f'<option value="false"{false_selected}>false</option>'
                f'<option value="true"{true_selected}>true</option>'
                "</select></label>"
            )

        if row.reads_as == FormValueKind.MEMBER:
            choices: tuple[Enum, ...] = ()
            last = leaf_name(path)
            if last == "confirm_action":
                choices = tuple(ConfirmedAction)
            elif last == "transition":
                choices = tuple(CustomerTransition)
            elif last == "erasure":
                choices = tuple(ProjectErasure)
            elif last == "status":
                choices = tuple(ProjectStatus)
            elif last == "pointer_status":
                choices = tuple(PointerStatus)
            if choices:
                selected_text = text_value(value)
                options = "".join(
                    f'<option value="{escape(text_value(choice), quote=True)}"'
                    f'{" selected" if text_value(choice) == selected_text else ""}>'
                    f'{escape(text_value(choice))}</option>'
                    for choice in choices
                )
                return f'<label>{escaped_name}<select name="{escaped_name}">{options}</select></label>'

        input_type = "number" if row.reads_as == FormValueKind.INTEGER else "text"
        return (
            f'<label>{escaped_name}<input type="{input_type}" '
            f'name="{escaped_name}" value="{escaped_value}"></label>'
        )

    def render_control(
        action: OwnerAction,
        target: str | None = None,
        payload: object = None,
        stated_version: int | None = None,
        confirmation_value: str | None = None,
    ) -> str:
        route = route_for(action)
        kind = control_kind(action)
        if route is None or kind is None:
            return ""

        query: list[tuple[str, str]] = []
        if target is not None:
            query.append((OWNER_TARGET_PARAMETER, target))
        address = route.path
        if query:
            address += "?" + urlencode(query)

        if kind == OwnerControlKind.LINK:
            return (
                f'<a href="{escape(address, quote=True)}">'
                f'{escape(action.value)}</a>'
            )

        parts: list[str] = []
        if route.is_change and csrf_value is not None:
            parts.append(
                f'<input type="hidden" name="{escape(OWNER_CSRF_FIELD, quote=True)}" '
                f'value="{escape(csrf_value, quote=True)}">'
            )

        request_extras = {
            "stated_version": stated_version,
            "confirmation_value": confirmation_value,
        }
        for row in OWNER_FORM_FIELDS:
            if row.carrier != OwnerFormCarrier.REQUEST:
                continue
            path = _read_form_path(row.name)
            last = leaf_name(path)
            if last in request_extras and request_extras[last] is not None:
                parts.append(
                    f'<input type="hidden" name="{escape(row.name, quote=True)}" '
                    f'value="{escape(text_value(request_extras[last]), quote=True)}">'
                )

        chosen_action = effective_action(action, payload)
        for action_field in OWNER_ACTION_FIELDS:
            if action_field.action != chosen_action:
                continue
            pattern = _read_form_path(action_field.field)
            marker_count = sum(
                1 for element in pattern if element.name == OWNER_FORM_POSITION_MARK
            )
            if marker_count == 0:
                parts.append(render_field(action, action_field.field, action_field.source, payload))
                continue
            position_sets: set[tuple[int, ...]] = set()
            for path, unused in flatten(payload):
                path_positions = tuple(
                    element.position for element in path if element.position is not None
                )
                if len(path_positions) >= marker_count:
                    position_sets.add(path_positions[-marker_count:])
            for positions in sorted(position_sets):
                parts.append(
                    render_field(
                        action,
                        action_field.field,
                        action_field.source,
                        payload,
                        positions,
                    )
                )

        if action in (OwnerAction.CREATE_PROJECT, OwnerAction.RECORD_CUSTOMER):
            for action_field in OWNER_ACTION_FIELDS:
                if action_field.action == action and leaf_name(_read_form_path(action_field.field)) == "request_id":
                    row = form_row(action_field.field)
                    if row is not None:
                        parts.append(
                            f'<input type="hidden" name="{escape(row.name, quote=True)}" '
                            f'value="{escape(mint_identity(), quote=True)}">'
                        )

        if action == OwnerAction.UPLOAD_IMPORT:
            parts.append('<input type="file" name="file">')

        enctype = (
            ' enctype="multipart/form-data"'
            if action == OwnerAction.UPLOAD_IMPORT
            else ""
        )
        return (
            f'<form method="{escape(route.method.lower(), quote=True)}" '
            f'action="{escape(address, quote=True)}"{enctype}>'
            + "".join(parts)
            + f'<button type="submit">{escape(action.value)}</button></form>'
        )

    def model_html(value: object, excluded: tuple[str, ...] = ()) -> str:
        items = model_items(value)
        if items is not None:
            content: list[str] = []
            for name, child in items:
                if name in excluded:
                    continue
                content.append(
                    f'<section data-field="{escape(name, quote=True)}">'
                    f'<h2>{escape(name)}</h2>{model_html(child)}</section>'
                )
            return "".join(content)
        if isinstance(value, tuple):
            return "<ol>" + "".join(f"<li>{model_html(item)}</li>" for item in value) + "</ol>"
        return f"<span>{escape(text_value(value))}</span>"

    controls: list[str] = []
    unauthenticated = (
        isinstance(answer, RefusedAnswer)
        and answer.refusal.code == RefusalCode.UNAUTHENTICATED
    )
    if isinstance(answer, SignedOutAnswer) or unauthenticated:
        controls.append(render_control(OwnerAction.SIGN_IN))
    else:
        for action_name in OWNER_NAVIGATION_ACTIONS:
            for action in OwnerAction:
                if action.value == action_name:
                    controls.append(render_control(action))
                    break

    if isinstance(answer, ProjectListAnswer):
        controls.append(render_control(OwnerAction.CREATE_PROJECT))
        for item in answer.items:
            controls.append(render_control(OwnerAction.READ_PROJECT, item.project_id))
    elif isinstance(answer, ProjectCardAnswer):
        if isinstance(answer.card, ProjectCard):
            controls.append(
                render_control(
                    OwnerAction.CORRECT_PROJECT,
                    answer.card.project_id,
                    answer.card,
                    answer.card.revision,
                )
            )
            controls.append(render_control(OwnerAction.ADD_ROOM, answer.card.project_id))
            controls.append(render_control(OwnerAction.LIST_POINTERS, answer.card.project_id))
            for confirmation in PROJECT_STATUS_CONFIRMATIONS:
                if confirmation.status == answer.card.status:
                    controls.append(
                        render_control(
                            OwnerAction.SHOW_CONFIRMATION,
                            answer.card.project_id,
                            {"confirm_action": confirmation.confirm_action},
                            answer.card.revision,
                        )
                    )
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
        controls.append(
            render_control(
                OwnerAction.CORRECT_CUSTOMER,
                answer.customer.customer_ref,
                answer.customer,
                answer.customer.revision,
            )
        )
        for transition in CustomerTransition:
            controls.append(
                render_control(
                    OwnerAction.MARK_CUSTOMER,
                    answer.customer.customer_ref,
                    {"transition": transition},
                    answer.customer.revision,
                )
            )
        controls.append(
            render_control(
                OwnerAction.ERASE_CUSTOMER,
                answer.customer.customer_ref,
                answer.customer,
                answer.customer.revision,
            )
        )
    elif isinstance(answer, SessionListAnswer):
        for item in answer.items:
            controls.append(render_control(OwnerAction.READ_SESSION, item.access.session_id))
    elif isinstance(answer, SessionAccessAnswer):
        if answer.access.request_pending:
            controls.append(
                render_control(
                    OwnerAction.ANSWER_ACCESS_REQUEST,
                    answer.access.session_id,
                    {"access_answer": {"answer_kind": "decline"}},
                    answer.access.access_version,
                )
            )
            controls.append(
                render_control(
                    OwnerAction.ANSWER_ACCESS_REQUEST,
                    answer.access.session_id,
                    {"access_answer": {"answer_kind": "grant"}},
                    answer.access.access_version,
                )
            )
        controls.append(
            render_control(
                OwnerAction.GRANT_PROJECT,
                answer.access.session_id,
                answer.access,
                answer.access.access_version,
            )
        )
        for project_id in answer.access.granted_project_ids:
            payload = {"project_id": project_id}
            controls.append(
                render_control(
                    OwnerAction.SET_ACTIVE_PROJECT,
                    answer.access.session_id,
                    payload,
                    answer.access.access_version,
                )
            )
            controls.append(
                render_control(
                    OwnerAction.REVOKE_PROJECT,
                    answer.access.session_id,
                    payload,
                    answer.access.access_version,
                )
            )
        controls.append(
            render_control(
                OwnerAction.SET_ACTIVE_PROJECT,
                answer.access.session_id,
                {"project_id": None},
                answer.access.access_version,
            )
        )
        controls.append(
            render_control(
                OwnerAction.END_SESSION,
                answer.access.session_id,
                answer.access,
                answer.access.access_version,
            )
        )
    elif isinstance(answer, AuditViewAnswer):
        controls.append(
            render_control(
                OwnerAction.SHOW_CONFIRMATION,
                payload={"confirm_action": ConfirmedAction.ERASE_AUDIT_ENTRIES},
            )
        )
    elif isinstance(answer, ImportUploadAnswer):
        picks = tuple(
            {"project_id": project.project_id, "display_name": None, "alias": None}
            for project in answer.projects
        )
        controls.append(
            render_control(
                OwnerAction.SHOW_IMPORT_MAPPING,
                payload={
                    "upload_number": answer.upload_number,
                    "file_digest": answer.file_digest,
                    "import_choices": {"picks": picks, "customers": ()},
                },
            )
        )
        for pick in picks:
            controls.append(
                render_control(
                    OwnerAction.SHOW_IMPORT_MAPPING,
                    payload={
                        "upload_number": answer.upload_number,
                        "file_digest": answer.file_digest,
                        "import_choices": {"picks": (pick,), "customers": ()},
                    },
                )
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
        controls.append(
            render_control(
                OwnerAction.SHOW_IMPORT_MAPPING,
                payload={"file_digest": answer.file_digest, "import_choices": choices},
            )
        )
        for position in range(len(picks)):
            reduced = picks[:position] + picks[position + 1 :]
            controls.append(
                render_control(
                    OwnerAction.SHOW_IMPORT_MAPPING,
                    payload={
                        "file_digest": answer.file_digest,
                        "import_choices": {"picks": reduced, "customers": customers},
                    },
                )
            )
        if answer.mapping.clean:
            controls.append(
                render_control(
                    OwnerAction.SHOW_CONFIRMATION,
                    payload={
                        "confirm_action": ConfirmedAction.CONFIRM_IMPORT,
                        "file_digest": answer.file_digest,
                        "import_choices": request.values.import_choices,
                    },
                )
            )
    elif isinstance(answer, ConfirmationStepAnswer):
        for confirmed in CONFIRMED_OWNER_ACTIONS:
            if confirmed.confirm_action == answer.action:
                payload_items = model_items(answer.inputs)
                payload: dict[str, object] = {"confirm_action": answer.action}
                if payload_items is not None:
                    for name, value in payload_items:
                        if name != "input_kind":
                            payload[name] = value
                controls.append(
                    render_control(
                        confirmed.owner_action,
                        answer.target,
                        payload,
                        answer.shown_version,
                        answer.confirmation_value,
                    )
                )
                break

    if isinstance(answer, RefusedAnswer):
        status = SERVICE_ANSWER_STATUS
        for row in REFUSAL_HTTP_STATUSES:
            if row.code == answer.refusal.code:
                status = row.status
                break
    else:
        status = SERVICE_ANSWER_STATUS

    excluded = ("session_id", "csrf_value") if isinstance(answer, SignedInAnswer) else ()
    document = (
        "<!doctype html><html><head><meta charset=\""
        + escape(TEXT_ENCODING, quote=True)
        + "\"><title>Owner</title></head><body><nav>"
        + "".join(controls)
        + "</nav><main>"
        + model_html(answer, excluded)
        + "</main></body></html>"
    )
    encoded = document.encode(TEXT_ENCODING)
    headers: list[HeaderField] = [
        HeaderField(
            name=OWNER_CONTENT_SECURITY_POLICY_HEADER,
            value=OWNER_CONTENT_SECURITY_POLICY,
        ),
        HeaderField(name=CONTENT_TYPE_HEADER, value=f"text/html; charset={TEXT_ENCODING}"),
        HeaderField(name=CONTENT_LENGTH_HEADER, value=str(len(encoded))),
    ]
    if isinstance(answer, SignedInAnswer):
        cookie = OWNER_SESSION_COOKIE_NAME + "=" + answer.session_id
        for attribute in OWNER_SESSION_COOKIE_ATTRIBUTES:
            cookie += OWNER_SET_COOKIE_ATTRIBUTE_SEPARATOR + attribute
        headers.append(HeaderField(name=OWNER_SET_COOKIE_HEADER, value=cookie))
    return HttpResponse(body=encoded, headers=tuple(headers), status=status)


def _write_form_path(path: tuple[PathElement, ...]) -> str:
    parts: list[str] = []
    for element in path:
        if (element.name is None) == (element.position is None):
            raise ValueError
        if element.name is not None:
            if OWNER_FORM_PATH_SEPARATOR in element.name:
                raise ValueError
            parts.append(element.name)
        elif element.position is not None:
            if element.position < 0:
                raise ValueError
            text = str(element.position)
            if read_digits_text(text) != element.position:
                raise ValueError
            parts.append(text)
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

    def unique_header(name: str) -> str | None:
        values = tuple(field.value for field in request.headers if field.name.lower() == name.lower())
        return values[0] if len(values) == 1 else None

    matched_route = None
    for route in OWNER_ACTIONS:
        if route.method == request.method and route.path == request.path:
            matched_route = route
            break

    upload_body: UploadBody | None = None
    if matched_route is not None and matched_route.action == OwnerAction.UPLOAD_IMPORT:
        try:
            length_text = unique_header(CONTENT_LENGTH_HEADER)
            declared_length = read_digits_text(length_text) if length_text is not None else None
            head = read_upload_head(
                body,
                unique_header(CONTENT_TYPE_HEADER),
                declared_length,
            )
            owner_request = OwnerRequest(
                action=matched_route.action,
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
            owner_request = empty_request(matched_route.action)
            upload_body = None
    else:
        try:
            owner_request = _read_owner_request(request, body)
        except Exception:
            owner_request = empty_request(
                matched_route.action if matched_route is not None else None
            )

    cookie_values: list[str] = []
    for header in request.headers:
        if header.name.lower() != OWNER_COOKIE_HEADER.lower():
            continue
        for piece in header.value.split(";"):
            name, separator, value = piece.strip().partition("=")
            if separator and name == OWNER_SESSION_COOKIE_NAME:
                cookie_values.append(value)
    session_id = cookie_values[0] if len(cookie_values) == 1 else None

    is_change = matched_route.is_change if matched_route is not None else False
    touches_upload = matched_route.touches_upload if matched_route is not None else False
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
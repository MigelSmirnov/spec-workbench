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
    value_names = (
        "access_answer",
        "confirm_action",
        "customer",
        "end_date",
        "erase_before",
        "erasure",
        "file_digest",
        "import_choices",
        "list_choice",
        "make_active",
        "pointer",
        "project",
        "project_id",
        "request_id",
        "room_name",
        "transition",
        "upload_number",
    )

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

    def header_value(name: str) -> str | None:
        matches = tuple(
            field.value for field in request.headers
            if field.name.lower() == name.lower()
        )
        if len(matches) == 1:
            return matches[0]
        return None

    def row_matches(row_path: tuple[PathElement, ...], field_path: tuple[PathElement, ...]) -> bool:
        if len(row_path) != len(field_path):
            return False
        for expected, actual in zip(row_path, field_path):
            if expected.name == OWNER_FORM_POSITION_MARK:
                if actual.position is None:
                    return False
            elif expected.name != actual.name or actual.position is not None:
                return False
        return True

    def read_member(path: tuple[PathElement, ...], text: str) -> object:
        names = tuple(element.name for element in path if element.name is not None)
        leaf = names[-1] if names else ""
        enum_type = None
        if leaf == "confirm_action":
            enum_type = ConfirmedAction
        elif leaf == "transition":
            enum_type = CustomerTransition
        elif leaf == "erasure":
            enum_type = ProjectErasure
        elif leaf == "status":
            enum_type = ProjectStatus
        elif leaf == "pointer_status":
            enum_type = PointerStatus
        if enum_type is None:
            return text
        for member in enum_type:
            if member.value == text:
                return member
        raise ValueError(text)

    def read_value(row: object, path: tuple[PathElement, ...], text: str) -> object:
        if row.reads_as == FormValueKind.TEXT:
            return text
        if row.reads_as == FormValueKind.INTEGER:
            number = read_digits_text(text)
            if number is None:
                raise ValueError(text)
            return number
        if row.reads_as == FormValueKind.BOOLEAN:
            if text == "true":
                return True
            if text == "false":
                return False
            raise ValueError(text)
        if row.reads_as == FormValueKind.MEMBER:
            return read_member(path, text)
        raise ValueError(text)

    def assign(tree: dict[object, object], path: tuple[PathElement, ...], value: object) -> None:
        cursor = tree
        for element in path[:-1]:
            key: object
            if element.name is not None:
                key = element.name
            elif element.position is not None:
                key = element.position
            else:
                raise ValueError(path)
            existing = cursor.get(key)
            if existing is None:
                nested: dict[object, object] = {}
                cursor[key] = nested
                cursor = nested
            elif isinstance(existing, dict):
                cursor = existing
            else:
                raise ValueError(path)
        final = path[-1]
        if final.name is not None:
            final_key: object = final.name
        elif final.position is not None:
            final_key = final.position
        else:
            raise ValueError(path)
        if final_key in cursor:
            raise ValueError(path)
        cursor[final_key] = value

    def finish(value: object) -> object:
        if not isinstance(value, dict):
            return value
        keys = tuple(value)
        if keys and all(isinstance(key, int) for key in keys):
            positions = tuple(int(key) for key in keys)
            if set(positions) != set(range(max(positions) + 1)):
                raise ValueError(positions)
            return tuple(finish(value[position]) for position in range(max(positions) + 1))
        if any(isinstance(key, int) for key in keys):
            raise ValueError(keys)
        return {str(key): finish(item) for key, item in value.items()}

    try:
        query_pairs = parse_qsl(
            request.query,
            keep_blank_values=True,
            strict_parsing=False,
            encoding=TEXT_ENCODING,
            errors="strict",
        )
        targets = tuple(value for name, value in query_pairs if name == OWNER_TARGET_PARAMETER)
        target = targets[0] if len(targets) == 1 else None

        if request.method == "GET":
            pairs = query_pairs
        elif request.method == "POST":
            content_type = header_value(CONTENT_TYPE_HEADER)
            if content_type is None or content_type.split(";", 1)[0].strip().lower() != OWNER_FORM_MEDIA_TYPE.lower():
                pairs = ()
            else:
                chunks = []
                while True:
                    chunk = body.read(65536)
                    if not chunk:
                        break
                    chunks.append(chunk)
                encoded = b"".join(chunks).decode(TEXT_ENCODING, errors="strict")
                pairs = parse_qsl(
                    encoded,
                    keep_blank_values=True,
                    strict_parsing=False,
                    encoding=TEXT_ENCODING,
                    errors="strict",
                )
        else:
            pairs = ()

        csrf_values = tuple(value for name, value in pairs if name == OWNER_CSRF_FIELD)
        if len(csrf_values) > 1:
            raise ValueError(OWNER_CSRF_FIELD)
        csrf_value = csrf_values[0] if csrf_values else None

        request_tree: dict[object, object] = {}
        values_tree: dict[object, object] = {}
        seen_paths: set[tuple[tuple[str | None, int | None], ...]] = set()

        for field_name, field_text in pairs:
            if field_name == OWNER_CSRF_FIELD:
                continue
            field_path = _read_form_path(field_name)
            matched_row = None
            matched_row_path = ()
            for row in OWNER_FORM_FIELDS:
                row_path = _read_form_path(row.name)
                if row_matches(row_path, field_path):
                    matched_row = row
                    matched_row_path = row_path
                    break
            if matched_row is None:
                continue
            canonical = tuple(
                (
                    None if expected.name == OWNER_FORM_POSITION_MARK else expected.name,
                    actual.position if expected.name == OWNER_FORM_POSITION_MARK else None,
                )
                for expected, actual in zip(matched_row_path, field_path)
            )
            if canonical in seen_paths:
                raise ValueError(field_name)
            seen_paths.add(canonical)
            parsed = read_value(matched_row, field_path, field_text)
            destination = request_tree if matched_row.carrier == OwnerFormCarrier.REQUEST else values_tree
            assign(destination, field_path, parsed)

        finished_request = finish(request_tree)
        finished_values = finish(values_tree)
        if not isinstance(finished_request, dict) or not isinstance(finished_values, dict):
            raise ValueError(request.path)

        value_arguments = {name: finished_values.get(name) for name in value_names}
        values = OwnerValues(**value_arguments)
        return OwnerRequest(
            action=matched_action,
            confirmation_value=finished_request.get("confirmation_value"),
            csrf_value=csrf_value,
            declared_length=finished_request.get("declared_length"),
            presented_credential=finished_request.get("presented_credential"),
            stated_version=finished_request.get("stated_version"),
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
        return escape(text_value(value), quote=True)

    def path_matches(template: tuple[PathElement, ...], path: tuple[PathElement, ...]) -> bool:
        if len(template) != len(path):
            return False
        for expected, actual in zip(template, path):
            if expected.name == OWNER_FORM_POSITION_MARK:
                if actual.position is None:
                    return False
            elif expected.name != actual.name or actual.position is not None:
                return False
        return True

    def item_value(value: object, name: str) -> object:
        if isinstance(value, dict):
            return value.get(name)
        items = model_items(value)
        if items is None:
            return None
        for field_name, field_value in items:
            if field_name == name:
                return field_value
        return None

    def descend(value: object, path: tuple[PathElement, ...], index: int) -> object:
        current = value
        for element in path[index:]:
            if element.name is not None:
                current = item_value(current, element.name)
            elif element.position is not None:
                if not isinstance(current, tuple) or element.position >= len(current):
                    return None
                current = current[element.position]
            else:
                return None
        return current

    def expand_paths(
        template: tuple[PathElement, ...],
        root: object,
    ) -> tuple[tuple[tuple[PathElement, ...], object], ...]:
        results: list[tuple[tuple[PathElement, ...], object]] = []

        def visit(position: int, current: object, path: list[PathElement]) -> None:
            if position == len(template):
                results.append((tuple(path), current))
                return
            element = template[position]
            if element.name == OWNER_FORM_POSITION_MARK:
                if isinstance(current, tuple):
                    for tuple_position, item in enumerate(current):
                        visit(
                            position + 1,
                            item,
                            path + [PathElement(name=None, position=tuple_position)],
                        )
                return
            if element.name is None:
                return
            visit(
                position + 1,
                item_value(current, element.name),
                path + [PathElement(name=element.name, position=None)],
            )

        visit(0, root, [])
        return tuple(results)

    def form_row(field_name: str) -> object | None:
        for row in OWNER_FORM_FIELDS:
            if row.name == field_name:
                return row
        return None

    def request_row(leaf: str) -> object | None:
        for row in OWNER_FORM_FIELDS:
            path = _read_form_path(row.name)
            if row.carrier == OwnerFormCarrier.REQUEST and path and path[-1].name == leaf:
                return row
        return None

    def route_for(action: OwnerAction) -> object | None:
        for route in OWNER_ACTIONS:
            if route.action == action:
                return route
        return None

    def control_for(action: OwnerAction) -> OwnerControlKind | None:
        for row in OWNER_ACTION_CONTROLS:
            if row.action == action:
                return row.control
        return None

    def actual_action(action: OwnerAction, confirm_action: ConfirmedAction | None) -> OwnerAction:
        if action != OwnerAction.SHOW_CONFIRMATION or confirm_action is None:
            return action
        for row in CONFIRMED_OWNER_ACTIONS:
            if row.confirm_action == confirm_action:
                return row.owner_action
        return action

    def enum_options(path: tuple[PathElement, ...], shown: object) -> tuple[object, ...]:
        leaf = ""
        for element in reversed(path):
            if element.name is not None:
                leaf = element.name
                break
        if isinstance(shown, Enum):
            return tuple(type(shown))
        if leaf == "confirm_action":
            return tuple(ConfirmedAction)
        if leaf == "transition":
            return tuple(CustomerTransition)
        if leaf == "erasure":
            return tuple(ProjectErasure)
        if leaf == "status":
            return tuple(ProjectStatus)
        if leaf in ("pointer_status", "status"):
            return tuple(PointerStatus)
        if leaf == "answer_kind":
            return ("decline", "grant")
        return ()

    def projection(action: OwnerAction, path: tuple[PathElement, ...]) -> object:
        names = tuple(element.name for element in path if element.name is not None)
        leaf = names[-1] if names else ""
        if action == OwnerAction.CORRECT_PROJECT and isinstance(answer, ProjectCardAnswer) and isinstance(answer.card, ProjectCard):
            if leaf == "floor_area":
                return answer.card.object_facts.floor_area_m2
            if leaf in ("address", "object_kind", "rooms_count", "floor"):
                return item_value(answer.card.object_facts, leaf)
            return item_value(answer.card, leaf)
        if action == OwnerAction.CORRECT_CUSTOMER and isinstance(answer, CustomerAnswer) and isinstance(answer.customer, CustomerDetail):
            return item_value(answer.customer, leaf)
        if action == OwnerAction.SHOW_IMPORT_MAPPING and isinstance(answer, ImportMappingAnswer):
            positions = tuple(element.position for element in path if element.position is not None)
            if "picks" in names and positions:
                position = positions[0]
                if position < len(answer.mapping.projects):
                    return item_value(answer.mapping.projects[position], leaf)
            if "customers" in names and positions:
                position = positions[0]
                if position < len(answer.mapping.customers):
                    return item_value(answer.mapping.customers[position], leaf)
        return None

    def render_field(
        row: object,
        path: tuple[PathElement, ...],
        value: object,
        source: OwnerFormSource,
    ) -> str:
        name = _write_form_path(path)
        escaped_name = escape(name, quote=True)
        rendered = text_value(value)
        escaped_value = escape(rendered, quote=True)
        if source == OwnerFormSource.PAGE:
            return '<input type="hidden" name="' + escaped_name + '" value="' + escaped_value + '">'
        if row.reads_as == FormValueKind.BOOLEAN:
            options = (False, True)
            selected = value if isinstance(value, bool) else options[0]
            pieces = ['<select name="' + escaped_name + '">']
            for option in options:
                option_text = text_value(option)
                marker = " selected" if option == selected else ""
                pieces.append(
                    '<option value="' + escape(option_text, quote=True) + '"' + marker + ">"
                    + escape(option_text, quote=True) + "</option>"
                )
            pieces.append("</select>")
            return "".join(pieces)
        if row.reads_as == FormValueKind.MEMBER:
            options = enum_options(path, value)
            if options:
                selected = value if value is not None else options[0]
                pieces = ['<select name="' + escaped_name + '">']
                for option in options:
                    option_text = text_value(option)
                    marker = " selected" if text_value(selected) == option_text else ""
                    pieces.append(
                        '<option value="' + escape(option_text, quote=True) + '"' + marker + ">"
                        + escape(option_text, quote=True) + "</option>"
                    )
                pieces.append("</select>")
                return "".join(pieces)
        input_type = "number" if row.reads_as == FormValueKind.INTEGER else "text"
        return (
            '<input type="' + input_type + '" name="' + escaped_name
            + '" value="' + escaped_value + '">'
        )

    def render_control(
        action: OwnerAction,
        target: str | None = None,
        page_values: object | None = None,
        stated_version: int | None = None,
        confirmation_value: str | None = None,
        confirm_action: ConfirmedAction | None = None,
        force_owner_empty: bool = False,
    ) -> str:
        route = route_for(action)
        kind = control_for(action)
        if route is None or kind is None:
            return ""
        parameters = []
        if target is not None:
            parameters.append((OWNER_TARGET_PARAMETER, target))
        address = route.path
        if parameters:
            address += "?" + urlencode(parameters, encoding=TEXT_ENCODING, errors="strict")

        if kind == OwnerControlKind.LINK:
            return (
                '<a href="' + escape(address, quote=True) + '">'
                + html_text(action.value) + "</a>"
            )

        effective = actual_action(action, confirm_action)
        pieces = [
            '<form method="' + escape(route.method.lower(), quote=True)
            + '" action="' + escape(address, quote=True) + '"'
        ]
        if action == OwnerAction.UPLOAD_IMPORT:
            pieces.append(' enctype="multipart/form-data"')
        pieces.append(">")

        if route.is_change and csrf_value is not None:
            pieces.append(
                '<input type="hidden" name="' + escape(OWNER_CSRF_FIELD, quote=True)
                + '" value="' + escape(csrf_value, quote=True) + '">'
            )

        if stated_version is not None:
            row = request_row("stated_version")
            if row is not None:
                pieces.append(
                    render_field(
                        row,
                        _read_form_path(row.name),
                        stated_version,
                        OwnerFormSource.PAGE,
                    )
                )

        if confirmation_value is not None:
            row = request_row("confirmation_value")
            if row is not None:
                pieces.append(
                    render_field(
                        row,
                        _read_form_path(row.name),
                        confirmation_value,
                        OwnerFormSource.PAGE,
                    )
                )

        fields = tuple(row for row in OWNER_ACTION_FIELDS if row.action == effective)
        for action_field in fields:
            row = form_row(action_field.field)
            if row is None:
                continue
            template = _read_form_path(row.name)
            expanded = expand_paths(template, page_values) if page_values is not None else ()
            if expanded:
                for field_path, field_value in expanded:
                    shown = field_value
                    if action_field.source == OwnerFormSource.OWNER:
                        shown = projection(action, field_path)
                        if force_owner_empty:
                            shown = None
                    pieces.append(render_field(row, field_path, shown, action_field.source))
            elif OWNER_FORM_POSITION_MARK not in row.name:
                shown = None
                if action_field.source == OwnerFormSource.OWNER and not force_owner_empty:
                    shown = projection(action, template)
                pieces.append(render_field(row, template, shown, action_field.source))

        if action == OwnerAction.UPLOAD_IMPORT:
            pieces.append('<input type="file" name="file">')
        pieces.append('<button type="submit">' + html_text(action.value) + "</button></form>")
        return "".join(pieces)

    def render_value(value: object, omitted: tuple[str, ...] = ()) -> str:
        if value is None:
            return '<span class="none"></span>'
        if isinstance(value, Enum):
            return "<span>" + html_text(value.value) + "</span>"
        if isinstance(value, (str, int, float, bool, Decimal, date, datetime)):
            return "<span>" + html_text(value) + "</span>"
        if isinstance(value, tuple):
            return "<ul>" + "".join("<li>" + render_value(item) + "</li>" for item in value) + "</ul>"
        items = model_items(value)
        if items is None:
            return "<span>" + html_text(value) + "</span>"
        pieces = ["<dl>"]
        for name, field_value in items:
            if name in omitted:
                continue
            pieces.append("<dt>" + html_text(name) + "</dt><dd>" + render_value(field_value) + "</dd>")
        pieces.append("</dl>")
        return "".join(pieces)

    controls: list[str] = []
    unauthenticated = isinstance(answer, RefusedAnswer) and answer.refusal.code == RefusalCode.UNAUTHENTICATED

    if isinstance(answer, SignedOutAnswer) or unauthenticated:
        controls.append(render_control(OwnerAction.SIGN_IN, force_owner_empty=True))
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
                    stated_version=answer.card.revision,
                )
            )
            controls.append(render_control(OwnerAction.ADD_ROOM, answer.card.project_id))
            controls.append(render_control(OwnerAction.LIST_POINTERS, answer.card.project_id))
            for row in PROJECT_STATUS_CONFIRMATIONS:
                if row.status == answer.card.status:
                    values = {"confirm_action": row.confirm_action}
                    if row.confirm_action == ConfirmedAction.ERASE_PROJECT:
                        values["erasure"] = ProjectErasure.ANONYMISE
                    controls.append(
                        render_control(
                            OwnerAction.SHOW_CONFIRMATION,
                            answer.card.project_id,
                            values,
                            stated_version=answer.card.revision,
                            confirm_action=row.confirm_action,
                        )
                    )
                    break
        elif isinstance(answer.card, AnonymisedProject):
            controls.append(render_control(OwnerAction.LIST_POINTERS, answer.card.project_id))
    elif isinstance(answer, PointersAnswer):
        controls.append(render_control(OwnerAction.PUBLISH_POINTER, request.target))
        for pointer in answer.pointers:
            if pointer.status == PointerStatus.PUBLISHED:
                controls.append(
                    render_control(
                        OwnerAction.WITHDRAW_POINTER,
                        request.target,
                        {"list_choice": pointer.pointer_id},
                    )
                )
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
                stated_version=answer.customer.revision,
            )
        )
        for transition in CustomerTransition:
            controls.append(
                render_control(
                    OwnerAction.MARK_CUSTOMER,
                    answer.customer.customer_ref,
                    {"transition": transition},
                    stated_version=answer.customer.revision,
                )
            )
        controls.append(
            render_control(
                OwnerAction.ERASE_CUSTOMER,
                answer.customer.customer_ref,
                stated_version=answer.customer.revision,
            )
        )
    elif isinstance(answer, SessionListAnswer):
        for item in answer.items:
            controls.append(render_control(OwnerAction.READ_SESSION, item.access.session_id))
    elif isinstance(answer, SessionAccessAnswer):
        access = answer.access
        if access.request_pending:
            controls.append(
                render_control(
                    OwnerAction.ANSWER_ACCESS_REQUEST,
                    access.session_id,
                    {"access_answer": {"answer_kind": "decline"}},
                    stated_version=access.access_version,
                )
            )
            controls.append(
                render_control(
                    OwnerAction.ANSWER_ACCESS_REQUEST,
                    access.session_id,
                    {"access_answer": {"answer_kind": "grant"}},
                    stated_version=access.access_version,
                )
            )
        controls.append(
            render_control(
                OwnerAction.GRANT_PROJECT,
                access.session_id,
                stated_version=access.access_version,
            )
        )
        for project_id in access.granted_project_ids:
            values = {"project_id": project_id}
            controls.append(
                render_control(
                    OwnerAction.SET_ACTIVE_PROJECT,
                    access.session_id,
                    values,
                    stated_version=access.access_version,
                )
            )
            controls.append(
                render_control(
                    OwnerAction.REVOKE_PROJECT,
                    access.session_id,
                    values,
                    stated_version=access.access_version,
                )
            )
        controls.append(
            render_control(
                OwnerAction.SET_ACTIVE_PROJECT,
                access.session_id,
                {"project_id": "", "make_active": False},
                stated_version=access.access_version,
            )
        )
        controls.append(
            render_control(
                OwnerAction.END_SESSION,
                access.session_id,
                stated_version=access.access_version,
            )
        )
    elif isinstance(answer, AuditViewAnswer):
        controls.append(
            render_control(
                OwnerAction.SHOW_CONFIRMATION,
                confirm_action=ConfirmedAction.ERASE_AUDIT_ENTRIES,
                page_values={"confirm_action": ConfirmedAction.ERASE_AUDIT_ENTRIES},
            )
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
        controls.append(
            render_control(
                OwnerAction.SHOW_IMPORT_MAPPING,
                page_values={
                    "upload_number": answer.upload_number,
                    "file_digest": answer.file_digest,
                    "import_choices": {"picks": all_picks, "customers": ()},
                },
            )
        )
        for project in answer.projects:
            controls.append(
                render_control(
                    OwnerAction.SHOW_IMPORT_MAPPING,
                    page_values={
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
        mapping_values = {
            "file_digest": answer.file_digest,
            "import_choices": {"picks": picks, "customers": customers},
        }
        controls.append(render_control(OwnerAction.SHOW_IMPORT_MAPPING, page_values=mapping_values))
        if len(picks) > 1:
            for removed in range(len(picks)):
                controls.append(
                    render_control(
                        OwnerAction.SHOW_IMPORT_MAPPING,
                        page_values={
                            "file_digest": answer.file_digest,
                            "import_choices": {
                                "picks": tuple(
                                    pick for position, pick in enumerate(picks)
                                    if position != removed
                                ),
                                "customers": customers,
                            },
                        },
                    )
                )
        if answer.mapping.clean:
            controls.append(
                render_control(
                    OwnerAction.SHOW_CONFIRMATION,
                    page_values={
                        "confirm_action": ConfirmedAction.CONFIRM_IMPORT,
                        "file_digest": request.values.file_digest,
                        "import_choices": request.values.import_choices,
                    },
                    confirm_action=ConfirmedAction.CONFIRM_IMPORT,
                )
            )
    elif isinstance(answer, ConfirmationStepAnswer):
        confirmed_action = None
        for row in CONFIRMED_OWNER_ACTIONS:
            if row.confirm_action == answer.action:
                confirmed_action = row.owner_action
                break
        if confirmed_action is not None:
            controls.append(
                render_control(
                    confirmed_action,
                    answer.target,
                    answer.inputs,
                    stated_version=answer.shown_version,
                    confirmation_value=answer.confirmation_value,
                )
            )

    if isinstance(answer, RefusedAnswer):
        status = SERVICE_ANSWER_STATUS
        for row in REFUSAL_HTTP_STATUSES:
            if row.code == answer.refusal.code:
                status = row.status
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

    document = (
        "<!doctype html><html><head><meta charset=\""
        + escape(TEXT_ENCODING, quote=True)
        + "\"><title>Owner</title></head><body><nav>"
        + "".join(controls)
        + "</nav><main>"
        + rendered_answer
        + "</main></body></html>"
    )
    encoded = document.encode(TEXT_ENCODING)
    headers = [
        HeaderField(name=OWNER_CONTENT_SECURITY_POLICY_HEADER, value=OWNER_CONTENT_SECURITY_POLICY),
        HeaderField(name=CONTENT_TYPE_HEADER, value="text/html; charset=" + TEXT_ENCODING),
        HeaderField(name=CONTENT_LENGTH_HEADER, value=str(len(encoded))),
    ]
    if isinstance(answer, SignedInAnswer):
        cookie = OWNER_SESSION_COOKIE_NAME + "=" + answer.session_id
        for attribute in OWNER_SESSION_COOKIE_ATTRIBUTES:
            cookie += OWNER_SET_COOKIE_ATTRIBUTE_SEPARATOR + attribute
        headers.append(HeaderField(name=OWNER_SET_COOKIE_HEADER, value=cookie))
    return HttpResponse(status=status, headers=tuple(headers), body=encoded)


def _write_form_path(path: tuple[PathElement, ...]) -> str:
    parts = []
    for element in path:
        if (element.name is None) == (element.position is None):
            raise ValueError(path)
        if element.name is not None:
            if OWNER_FORM_PATH_SEPARATOR in element.name:
                raise ValueError(path)
            parts.append(element.name)
        else:
            if element.position is None or element.position < 0:
                raise ValueError(path)
            part = str(element.position)
            if read_digits_text(part) != element.position:
                raise ValueError(path)
            parts.append(part)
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

    def header_values(name: str) -> tuple[str, ...]:
        return tuple(
            field.value for field in request.headers
            if field.name.lower() == name.lower()
        )

    route = None
    for candidate in OWNER_ACTIONS:
        if candidate.method == request.method and candidate.path == request.path:
            route = candidate
            break

    upload_body: UploadBody | None = None
    if route is not None and route.action == OwnerAction.UPLOAD_IMPORT:
        try:
            content_types = header_values(CONTENT_TYPE_HEADER)
            lengths = header_values(CONTENT_LENGTH_HEADER)
            content_type = content_types[0] if len(content_types) == 1 else None
            declared_length = read_digits_text(lengths[0]) if len(lengths) == 1 else None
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

    cookies = header_values(OWNER_COOKIE_HEADER)
    session_matches = []
    for cookie_header in cookies:
        for part in cookie_header.split(";"):
            cookie_pair = part.strip()
            if "=" not in cookie_pair:
                continue
            name, value = cookie_pair.split("=", 1)
            if name == OWNER_SESSION_COOKIE_NAME:
                session_matches.append(value)
    session_id = session_matches[0] if len(session_matches) == 1 else None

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
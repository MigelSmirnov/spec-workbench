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
    def empty_request(action: OwnerAction | None) -> OwnerRequest:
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

    def matching_route() -> object | None:
        for route in OWNER_ACTIONS:
            if route.method == request.method and route.path == request.path:
                return route
        return None

    def header_value(name: str) -> str | None:
        matches = [field.value for field in request.headers if field.name.lower() == name.lower()]
        if len(matches) == 1:
            return matches[0]
        return None

    def decode_pairs(text: str) -> list[tuple[str, str]]:
        return list(
            parse_qsl(
                text,
                keep_blank_values=True,
                strict_parsing=False,
                encoding=TEXT_ENCODING,
                errors="strict",
            )
        )

    def read_body_text() -> str:
        chunks = []
        while True:
            chunk = body.read(65536)
            if not chunk:
                break
            chunks.append(chunk)
        return b"".join(chunks).decode(TEXT_ENCODING, errors="strict")

    def pattern_matches(pattern: tuple[PathElement, ...], actual: tuple[PathElement, ...]) -> bool:
        if len(pattern) != len(actual):
            return False
        for expected, received in zip(pattern, actual):
            if expected.name == OWNER_FORM_POSITION_MARK:
                if received.name is not None or received.position is None:
                    return False
            elif expected.name != received.name or received.position is not None:
                return False
        return True

    def parse_value(row: object, path: tuple[PathElement, ...], text: str) -> object:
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
            final_name = path[-1].name
            enumeration = None
            if final_name == "confirm_action":
                enumeration = ConfirmedAction
            elif final_name == "transition":
                enumeration = CustomerTransition
            elif final_name == "erasure":
                enumeration = ProjectErasure
            elif final_name == "status":
                enumeration = ProjectStatus
            if enumeration is None:
                return text
            for member in enumeration:
                if member.value == text:
                    return member
            raise ValueError
        raise ValueError

    def insert_value(root: dict[object, object], path: tuple[PathElement, ...], value: object) -> None:
        node = root
        for element in path[:-1]:
            key = element.name if element.name is not None else element.position
            existing = node.get(key)
            if existing is None:
                child: dict[object, object] = {}
                node[key] = child
                node = child
            elif isinstance(existing, dict):
                node = existing
            else:
                raise ValueError
        final = path[-1]
        final_key = final.name if final.name is not None else final.position
        if final_key in node:
            raise ValueError
        node[final_key] = value

    def materialise(value: object) -> object:
        if not isinstance(value, dict):
            return value
        keys = tuple(value)
        integer_keys = tuple(key for key in keys if isinstance(key, int) and not isinstance(key, bool))
        text_keys = tuple(key for key in keys if isinstance(key, str))
        if integer_keys:
            if text_keys or len(integer_keys) != len(keys):
                raise ValueError
            ordered = sorted(integer_keys)
            if ordered != list(range(len(ordered))):
                raise ValueError
            return tuple(materialise(value[index]) for index in ordered)
        if len(text_keys) != len(keys):
            raise ValueError
        return {key: materialise(value[key]) for key in text_keys}

    route = matching_route()
    action = route.action if route is not None else None
    fallback = empty_request(action)

    try:
        query_pairs = decode_pairs(request.query)
        target_values = [value for name, value in query_pairs if name == OWNER_TARGET_PARAMETER]
        target = target_values[-1] if target_values else None

        if request.method == "GET":
            form_pairs = query_pairs
        elif request.method == "POST":
            content_type = header_value(CONTENT_TYPE_HEADER)
            media_type = content_type.split(";", 1)[0].strip().lower() if content_type is not None else None
            form_pairs = decode_pairs(read_body_text()) if media_type == OWNER_FORM_MEDIA_TYPE.lower() else []
        else:
            form_pairs = []

        csrf_values = [value for name, value in form_pairs if name == OWNER_CSRF_FIELD]
        if len(csrf_values) > 1:
            raise ValueError
        csrf_value = csrf_values[0] if csrf_values else None

        request_tree: dict[object, object] = {}
        values_tree: dict[object, object] = {}
        row_patterns = tuple((row, _read_form_path(row.name)) for row in OWNER_FORM_FIELDS)

        for name, text in form_pairs:
            if name == OWNER_CSRF_FIELD or name == OWNER_TARGET_PARAMETER:
                continue
            actual_path = _read_form_path(name)
            matches = [
                (row, pattern)
                for row, pattern in row_patterns
                if pattern_matches(pattern, actual_path)
            ]
            if not matches:
                continue
            if len(matches) != 1:
                raise ValueError
            row, pattern = matches[0]
            parsed = parse_value(row, actual_path, text)
            destination = request_tree if row.carrier == OwnerFormCarrier.REQUEST else values_tree
            insert_value(destination, actual_path, parsed)

        request_data = {
            "action": action,
            "confirmation_value": None,
            "csrf_value": csrf_value,
            "declared_length": None,
            "presented_credential": None,
            "stated_version": None,
            "target": target,
        }
        request_data.update(materialise(request_tree))

        values_data = {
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
        values_data.update(materialise(values_tree))
        return OwnerRequest(values=OwnerValues.model_validate(values_data), **request_data)
    except Exception:
        return fallback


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
        if isinstance(value, bool):
            return "true" if value else "false"
        if isinstance(value, (date, datetime)):
            return value.isoformat()
        if isinstance(value, Decimal):
            return str(value)
        return str(value)

    def html_text(value: object) -> str:
        return escape(scalar_text(value), quote=True)

    def model_map(value: object) -> dict[str, object] | None:
        items = model_items(value)
        if items is None:
            return None
        return {name: item for name, item in items}

    def render_value(value: object, path: tuple[PathElement, ...] = ()) -> str:
        items = model_items(value)
        if items is not None:
            parts = ["<dl>"]
            for name, item in items:
                child_path = path + (PathElement(name=name, position=None),)
                parts.append("<dt>" + html_text(_write_form_path(child_path)) + "</dt>")
                parts.append("<dd>" + render_value(item, child_path) + "</dd>")
            parts.append("</dl>")
            return "".join(parts)
        if isinstance(value, tuple):
            parts = ["<ol>"]
            for position, item in enumerate(value):
                child_path = path + (PathElement(name=None, position=position),)
                parts.append("<li>" + render_value(item, child_path) + "</li>")
            parts.append("</ol>")
            return "".join(parts)
        return html_text(value)

    def route_for(action: OwnerAction) -> object:
        for route in OWNER_ACTIONS:
            if route.action == action:
                return route
        raise ValueError

    def control_kind(action: OwnerAction) -> OwnerControlKind:
        for control in OWNER_ACTION_CONTROLS:
            if control.action == action:
                return control.control
        raise ValueError

    def confirmed_owner_action(confirm_action: ConfirmedAction) -> OwnerAction:
        for row in CONFIRMED_OWNER_ACTIONS:
            if row.confirm_action == confirm_action:
                return row.owner_action
        raise ValueError

    def form_row(name: str) -> object:
        for row in OWNER_FORM_FIELDS:
            if row.name == name:
                return row
        raise ValueError

    def request_row(field_name: str) -> object | None:
        for row in OWNER_FORM_FIELDS:
            if row.carrier != OwnerFormCarrier.REQUEST:
                continue
            path = _read_form_path(row.name)
            if path and path[-1].name == field_name:
                return row
        return None

    def path_matches(pattern: tuple[PathElement, ...], actual: tuple[PathElement, ...]) -> bool:
        if len(pattern) != len(actual):
            return False
        for expected, received in zip(pattern, actual):
            if expected.name == OWNER_FORM_POSITION_MARK:
                if received.position is None or received.name is not None:
                    return False
            elif expected.name != received.name or received.position is not None:
                return False
        return True

    def flatten(value: object, path: tuple[PathElement, ...], output: list[tuple[tuple[PathElement, ...], object]]) -> None:
        items = model_items(value)
        if items is not None:
            for name, item in items:
                flatten(item, path + (PathElement(name=name, position=None),), output)
            return
        if isinstance(value, dict):
            for name, item in value.items():
                flatten(item, path + (PathElement(name=str(name), position=None),), output)
            return
        if isinstance(value, tuple) or isinstance(value, list):
            for position, item in enumerate(value):
                flatten(item, path + (PathElement(name=None, position=position),), output)
            return
        output.append((path, value))

    def enum_options(path: tuple[PathElement, ...], shown: object) -> tuple[object, ...]:
        last_name = path[-1].name
        if isinstance(shown, Enum):
            return tuple(type(shown))
        if last_name == "confirm_action":
            return tuple(ConfirmedAction)
        if last_name == "transition":
            return tuple(CustomerTransition)
        if last_name == "erasure":
            return tuple(ProjectErasure)
        if last_name == "status":
            return tuple(ProjectStatus)
        return ()

    def render_input(
        name: str,
        value: object,
        row: object,
        source: OwnerFormSource,
    ) -> str:
        escaped_name = html_text(name)
        text = scalar_text(value)
        if source == OwnerFormSource.PAGE:
            return (
                '<input type="hidden" name="'
                + escaped_name
                + '" value="'
                + html_text(text)
                + '">'
            )
        if row.reads_as in (FormValueKind.TEXT, FormValueKind.INTEGER):
            return (
                '<label>'
                + escaped_name
                + '<input name="'
                + escaped_name
                + '" value="'
                + html_text(text)
                + '"></label>'
            )
        if row.reads_as == FormValueKind.BOOLEAN:
            selected = text if text in ("true", "false") else "true"
            options = []
            for candidate in ("true", "false"):
                marker = " selected" if candidate == selected else ""
                options.append(
                    '<option value="' + candidate + '"' + marker + ">" + candidate + "</option>"
                )
            return (
                '<label>'
                + escaped_name
                + '<select name="'
                + escaped_name
                + '">'
                + "".join(options)
                + "</select></label>"
            )
        options_values = enum_options(_read_form_path(name), value)
        if not options_values:
            return (
                '<label>'
                + escaped_name
                + '<input name="'
                + escaped_name
                + '" value="'
                + html_text(text)
                + '"></label>'
            )
        selected = text if text else scalar_text(options_values[0])
        options = []
        for candidate in options_values:
            candidate_text = scalar_text(candidate)
            marker = " selected" if candidate_text == selected else ""
            options.append(
                '<option value="'
                + html_text(candidate_text)
                + '"'
                + marker
                + ">"
                + html_text(candidate_text)
                + "</option>"
            )
        return (
            '<label>'
            + escaped_name
            + '<select name="'
            + escaped_name
            + '">'
            + "".join(options)
            + "</select></label>"
        )

    def answer_projection(action: OwnerAction) -> object | None:
        if action == OwnerAction.CORRECT_PROJECT and isinstance(answer, ProjectCardAnswer):
            if isinstance(answer.card, ProjectCard):
                card = answer.card
                facts = card.object_facts
                return {
                    "project": {
                        "display_name": card.display_name,
                        "alias": card.alias,
                        "customer_ref": card.customer_ref,
                        "address": facts.address,
                        "object_kind": facts.object_kind,
                        "floor_area": facts.floor_area_m2,
                        "rooms_count": facts.rooms_count,
                        "floor": facts.floor,
                    }
                }
        if action == OwnerAction.CORRECT_CUSTOMER and isinstance(answer, CustomerAnswer):
            if isinstance(answer.customer, CustomerDetail):
                customer = answer.customer
                return {
                    "customer": {
                        "name": customer.name,
                        "customer_kind": customer.customer_kind,
                        "phone": customer.phone,
                        "email": customer.email,
                        "language": customer.language,
                        "tax_id": customer.tax_id,
                        "legal_name": customer.legal_name,
                    }
                }
        if action == OwnerAction.SHOW_IMPORT_MAPPING and isinstance(answer, ImportMappingAnswer):
            projects = []
            for project in answer.mapping.projects:
                projects.append(
                    {
                        "project_id": project.project_id,
                        "display_name": project.display_name,
                        "alias": project.alias,
                    }
                )
            customers = []
            for customer in answer.mapping.customers:
                customers.append(
                    {
                        "v1_value": customer.v1_value,
                        "name": customer.name,
                        "customer_kind": customer.customer_kind,
                        "is_tax_id": customer.is_tax_id,
                    }
                )
            return {"import_choices": {"picks": tuple(projects), "customers": tuple(customers)}}
        return None

    def render_control(
        action: OwnerAction,
        target: str | None = None,
        carried: object | None = None,
        confirm_action: ConfirmedAction | None = None,
        stated_version: int | None = None,
        confirmation_value: str | None = None,
    ) -> str:
        effective_action = (
            confirmed_owner_action(confirm_action)
            if action == OwnerAction.SHOW_CONFIRMATION and confirm_action is not None
            else action
        )
        route = route_for(action)
        kind = control_kind(action)
        query = ""
        if target is not None:
            query = "?" + urlencode(
                ((OWNER_TARGET_PARAMETER, target),),
                doseq=True,
                encoding=TEXT_ENCODING,
                errors="strict",
                quote_via=quote,
            )
        address = route.path + query
        if kind == OwnerControlKind.LINK:
            return (
                '<a href="'
                + html_text(address)
                + '">'
                + html_text(action.value)
                + "</a>"
            )

        values = carried
        if values is None:
            values = answer_projection(action)
        flattened: list[tuple[tuple[PathElement, ...], object]] = []
        if values is not None:
            flatten(values, (), flattened)

        fields = []
        if route.is_change and csrf_value is not None:
            fields.append(
                '<input type="hidden" name="'
                + html_text(OWNER_CSRF_FIELD)
                + '" value="'
                + html_text(csrf_value)
                + '">'
            )

        request_extras = (
            ("stated_version", stated_version),
            ("confirmation_value", confirmation_value),
        )
        for field_name, value in request_extras:
            if value is None:
                continue
            row = request_row(field_name)
            if row is not None:
                fields.append(render_input(row.name, value, row, OwnerFormSource.PAGE))

        action_rows = [row for row in OWNER_ACTION_FIELDS if row.action == effective_action]
        for action_row in action_rows:
            row = form_row(action_row.field)
            pattern = _read_form_path(row.name)
            matching = [(path, value) for path, value in flattened if path_matches(pattern, path)]
            if matching:
                for path, value in matching:
                    fields.append(
                        render_input(
                            _write_form_path(path),
                            value,
                            row,
                            action_row.source,
                        )
                    )
            elif OWNER_FORM_POSITION_MARK not in tuple(
                element.name for element in pattern
            ):
                value = None
                if pattern and pattern[-1].name == "request_id":
                    value = mint_identity()
                fields.append(
                    render_input(
                        _write_form_path(pattern),
                        value,
                        row,
                        action_row.source,
                    )
                )

        if action == OwnerAction.UPLOAD_IMPORT:
            return (
                '<form method="'
                + html_text(route.method)
                + '" action="'
                + html_text(address)
                + '" enctype="multipart/form-data">'
                + "".join(fields)
                + '<input type="file" name="file">'
                + '<button type="submit">'
                + html_text(action.value)
                + "</button></form>"
            )

        return (
            '<form method="'
            + html_text(route.method)
            + '" action="'
            + html_text(address)
            + '">'
            + "".join(fields)
            + '<button type="submit">'
            + html_text(action.value)
            + "</button></form>"
        )

    def navigation_controls() -> list[str]:
        if isinstance(answer, SignedOutAnswer) or (
            isinstance(answer, RefusedAnswer)
            and answer.refusal.code == RefusalCode.UNAUTHENTICATED
        ):
            return [render_control(OwnerAction.SIGN_IN)]
        controls = []
        for action_name in OWNER_NAVIGATION_ACTIONS:
            action = None
            for candidate in OwnerAction:
                if candidate.value == action_name:
                    action = candidate
                    break
            if action is not None:
                controls.append(render_control(action))
        return controls

    def specific_controls() -> list[str]:
        controls: list[str] = []
        if isinstance(answer, ProjectListAnswer):
            controls.append(render_control(OwnerAction.CREATE_PROJECT))
            for item in answer.items:
                controls.append(render_control(OwnerAction.READ_PROJECT, item.project_id))
        elif isinstance(answer, ProjectCardAnswer):
            if isinstance(answer.card, ProjectCard):
                card = answer.card
                controls.append(
                    render_control(
                        OwnerAction.CORRECT_PROJECT,
                        card.project_id,
                        stated_version=card.revision,
                    )
                )
                controls.append(render_control(OwnerAction.ADD_ROOM, card.project_id))
                controls.append(render_control(OwnerAction.LIST_POINTERS, card.project_id))
                for row in PROJECT_STATUS_CONFIRMATIONS:
                    if row.status == card.status:
                        carried: object | None = {"confirm_action": row.confirm_action}
                        if row.confirm_action == ConfirmedAction.ERASE_PROJECT:
                            carried = {
                                "confirm_action": row.confirm_action,
                                "erasure": ProjectErasure.ANONYMISE,
                            }
                        controls.append(
                            render_control(
                                OwnerAction.SHOW_CONFIRMATION,
                                card.project_id,
                                carried=carried,
                                confirm_action=row.confirm_action,
                                stated_version=card.revision,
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
                        render_control(OwnerAction.WITHDRAW_POINTER, pointer.pointer_id)
                    )
        elif isinstance(answer, CustomerListAnswer):
            controls.append(render_control(OwnerAction.RECORD_CUSTOMER))
            for item in answer.items:
                controls.append(render_control(OwnerAction.READ_CUSTOMER, item.customer_ref))
        elif isinstance(answer, CustomerAnswer) and isinstance(answer.customer, CustomerDetail):
            customer = answer.customer
            controls.append(
                render_control(
                    OwnerAction.CORRECT_CUSTOMER,
                    customer.customer_ref,
                    stated_version=customer.revision,
                )
            )
            for transition in CustomerTransition:
                controls.append(
                    render_control(
                        OwnerAction.MARK_CUSTOMER,
                        customer.customer_ref,
                        carried={"transition": transition},
                        stated_version=customer.revision,
                    )
                )
            controls.append(
                render_control(
                    OwnerAction.ERASE_CUSTOMER,
                    customer.customer_ref,
                    stated_version=customer.revision,
                )
            )
        elif isinstance(answer, SessionListAnswer):
            for item in answer.items:
                controls.append(
                    render_control(OwnerAction.READ_SESSION, item.access.session_id)
                )
        elif isinstance(answer, SessionAccessAnswer):
            access = answer.access
            if access.request_pending:
                controls.append(
                    render_control(
                        OwnerAction.ANSWER_ACCESS_REQUEST,
                        access.session_id,
                        carried={"access_answer": {"answer_kind": "decline"}},
                        stated_version=access.access_version,
                    )
                )
                controls.append(
                    render_control(
                        OwnerAction.ANSWER_ACCESS_REQUEST,
                        access.session_id,
                        carried={
                            "access_answer": {
                                "answer_kind": "grant",
                                "project_id": None,
                                "make_active": False,
                            }
                        },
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
                controls.append(
                    render_control(
                        OwnerAction.SET_ACTIVE_PROJECT,
                        access.session_id,
                        carried={"project_id": project_id, "make_active": True},
                        stated_version=access.access_version,
                    )
                )
                controls.append(
                    render_control(
                        OwnerAction.REVOKE_PROJECT,
                        access.session_id,
                        carried={"project_id": project_id},
                        stated_version=access.access_version,
                    )
                )
            controls.append(
                render_control(
                    OwnerAction.SET_ACTIVE_PROJECT,
                    access.session_id,
                    carried={"project_id": "", "make_active": False},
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
                    carried={"confirm_action": ConfirmedAction.ERASE_AUDIT_ENTRIES},
                    confirm_action=ConfirmedAction.ERASE_AUDIT_ENTRIES,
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
            common = {
                "upload_number": answer.upload_number,
                "file_digest": answer.file_digest,
            }
            controls.append(
                render_control(
                    OwnerAction.SHOW_IMPORT_MAPPING,
                    carried={
                        **common,
                        "import_choices": {"picks": all_picks, "customers": ()},
                    },
                )
            )
            for pick in all_picks:
                controls.append(
                    render_control(
                        OwnerAction.SHOW_IMPORT_MAPPING,
                        carried={
                            **common,
                            "import_choices": {"picks": (pick,), "customers": ()},
                        },
                    )
                )
        elif isinstance(answer, ImportMappingAnswer):
            projection = answer_projection(OwnerAction.SHOW_IMPORT_MAPPING)
            carried = {
                "file_digest": answer.file_digest,
                **(projection if isinstance(projection, dict) else {}),
            }
            controls.append(
                render_control(OwnerAction.SHOW_IMPORT_MAPPING, carried=carried)
            )
            picks = carried["import_choices"]["picks"]
            if len(picks) > 1:
                for position in range(len(picks)):
                    reduced = tuple(
                        pick for index, pick in enumerate(picks) if index != position
                    )
                    controls.append(
                        render_control(
                            OwnerAction.SHOW_IMPORT_MAPPING,
                            carried={
                                "file_digest": answer.file_digest,
                                "import_choices": {
                                    "picks": reduced,
                                    "customers": carried["import_choices"]["customers"],
                                },
                            },
                        )
                    )
            if answer.mapping.clean:
                request_values = model_map(request.values)
                import_choices = (
                    request_values["import_choices"]
                    if request_values is not None
                    else carried["import_choices"]
                )
                controls.append(
                    render_control(
                        OwnerAction.SHOW_CONFIRMATION,
                        carried={
                            "confirm_action": ConfirmedAction.CONFIRM_IMPORT,
                            "file_digest": answer.file_digest,
                            "import_choices": import_choices,
                        },
                        confirm_action=ConfirmedAction.CONFIRM_IMPORT,
                    )
                )
        elif isinstance(answer, ConfirmationStepAnswer):
            input_items = model_items(answer.inputs)
            carried = {
                name: value
                for name, value in (input_items if input_items is not None else ())
                if name != "input_kind"
            }
            controls.append(
                render_control(
                    confirmed_owner_action(answer.action),
                    answer.target,
                    carried=carried,
                    stated_version=answer.shown_version,
                    confirmation_value=answer.confirmation_value,
                )
            )
        return controls

    status = SERVICE_ANSWER_STATUS
    if isinstance(answer, RefusedAnswer):
        for row in REFUSAL_HTTP_STATUSES:
            if row.code == answer.refusal.code:
                status = row.status
                break

    displayed_answer: object = answer
    if isinstance(answer, SignedInAnswer):
        displayed_answer = {"answer_kind": answer.answer_kind}

    page = (
        "<!doctype html><html><head><meta charset=\""
        + html_text(TEXT_ENCODING)
        + '"><title>Owner</title></head><body><nav>'
        + "".join(navigation_controls())
        + "</nav><main>"
        + render_value(displayed_answer)
        + "".join(specific_controls())
        + "</main></body></html>"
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
    def header_values(name: str) -> tuple[str, ...]:
        return tuple(
            field.value
            for field in request.headers
            if field.name.lower() == name.lower()
        )

    def cookie_session() -> str | None:
        cookies = []
        for header in request.headers:
            if header.name.lower() != OWNER_COOKIE_HEADER.lower():
                continue
            for part in header.value.split(";"):
                item = part.strip()
                if "=" not in item:
                    continue
                name, value = item.split("=", 1)
                if name.strip() == OWNER_SESSION_COOKIE_NAME:
                    cookies.append(value.strip())
        if len(cookies) == 1:
            return cookies[0]
        return None

    def empty_owner_request(action: OwnerAction | None) -> OwnerRequest:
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
            declared_length = (
                read_digits_text(lengths[0]) if len(lengths) == 1 else None
            )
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

    touches_upload = route.touches_upload if route is not None else False
    if (
        owner_request.action == OwnerAction.SHOW_CONFIRMATION
        and owner_request.values.confirm_action == ConfirmedAction.CONFIRM_IMPORT
    ):
        touches_upload = True

    admission = OwnerAdmission(
        csrf_value=owner_request.csrf_value,
        is_change=route.is_change if route is not None else False,
        is_sign_out=owner_request.action == OwnerAction.SIGN_OUT,
        session_id=cookie_session(),
        touches_upload=touches_upload,
    )
    answer = perform_owner_operation(admission, owner_request, upload_body)
    page_csrf = (
        answer.csrf_value
        if isinstance(answer, SignedInAnswer)
        else give_session_csrf(admission.session_id)
    )
    return _render_owner_page(owner_request, answer, page_csrf)
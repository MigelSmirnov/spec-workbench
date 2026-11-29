"""Experimental deterministic projection of selected record fields.

Run: python field_projection_proto.py (self-tests, no dependencies).
No Registry, HTML, persistence or Factory imports. This is not a backend yet.
"""
from dataclasses import dataclass
from enum import Enum
from collections.abc import Mapping
from typing import Callable


class ProjectionError(ValueError):
    pass


class _Missing(Enum):
    VALUE = 'missing'


MISSING = _Missing.VALUE
RecordItems = Callable[[object], tuple[tuple[str, object], ...] | None]


@dataclass(frozen=True)
class FieldCodec:
    pattern: str
    carrier: str
    kind: object


@dataclass(frozen=True)
class ActionField:
    action: object
    pattern: str
    source: object


@dataclass(frozen=True)
class ProjectedField:
    name: str
    value: object
    carrier: str
    kind: object
    source: object


def _parts(pattern: str, separator: str, marker: str) -> tuple[str, ...]:
    if not separator or not marker or separator in marker or marker.isdecimal():
        raise ProjectionError('invalid path grammar')
    if not isinstance(pattern, str) or not pattern:
        raise ProjectionError('empty field pattern')
    parts = tuple(pattern.split(separator))
    if any(not p or (p != marker and p.isdecimal()) for p in parts):
        raise ProjectionError(f'invalid field pattern: {pattern!r}')
    return parts


def expand_field_path(value: object, pattern: str, *, model_items: RecordItems,
                      separator: str = '.', marker: str = '#') -> tuple[tuple[str, object], ...]:
    """Expand each marker over a real tuple; named paths survive missing values.

    Only explicit mappings and the supplied model_items port are read. No
    reflection, string-key lookup of a whole path, or guessed tuple positions.
    MISSING differs from None and empty text. None/absent tuple gives no rows;
    wrong runtime shape raises. Schema validity and inactive union branches
    must be resolved by the caller; this function is not a schema validator.
    """
    parts = _parts(pattern, separator, marker)
    result = []

    def read(current, name):
        if current is MISSING or current is None:
            return MISSING
        if isinstance(current, Mapping):
            return current.get(name, MISSING)
        items = model_items(current)
        if items is None:
            raise ProjectionError(f'expected record before {name!r}')
        matches = [item for key, item in items if key == name]
        if len(matches) > 1:
            raise ProjectionError(f'duplicate record field: {name!r}')
        return matches[0] if matches else MISSING

    def walk(index, current, built):
        if index == len(parts):
            result.append((separator.join(built), current))
            return
        part = parts[index]
        if part == marker:
            if current is MISSING or current is None:
                return
            if not isinstance(current, tuple):
                raise ProjectionError(f'expected tuple at {separator.join(built)!r}')
            for position, item in enumerate(current):
                walk(index + 1, item, (*built, str(position)))
        else:
            walk(index + 1, read(current, part), (*built, part))

    walk(0, value, ())
    return tuple(result)


def collect_action_fields(action: object, roots: Mapping[str, object],
                          action_fields: tuple[ActionField, ...],
                          codecs: tuple[FieldCodec, ...], *, model_items: RecordItems,
                          separator: str = '.', marker: str = '#') -> tuple[ProjectedField, ...]:
    """Select only the supplied effective action; expand with the codec's root.

    Row order and tuple order are preserved. Reject ambiguous configuration,
    missing codecs/roots and duplicate output names. Values are not converted
    or rendered. Missing page values are not silently made into hidden inputs;
    the caller must resolve missing/optional policy before transport.
    """
    by_pattern = {}
    for codec in codecs:
        _parts(codec.pattern, separator, marker)
        if codec.pattern in by_pattern:
            raise ProjectionError(f'duplicate codec: {codec.pattern!r}')
        by_pattern[codec.pattern] = codec
    selected = set()
    names = set()
    result = []
    for field in action_fields:
        if field.action != action:
            continue
        if field.pattern in selected:
            raise ProjectionError(f'duplicate action field: {field.pattern!r}')
        selected.add(field.pattern)
        codec = by_pattern.get(field.pattern)
        if codec is None:
            raise ProjectionError(f'missing codec: {field.pattern!r}')
        if codec.carrier not in roots:
            raise ProjectionError(f'missing carrier root: {codec.carrier!r}')
        for name, value in expand_field_path(roots[codec.carrier], codec.pattern,
                                             model_items=model_items, separator=separator, marker=marker):
            if name in names:
                raise ProjectionError(f'duplicate output field: {name!r}')
            names.add(name)
            result.append(ProjectedField(name, value, codec.carrier, codec.kind, field.source))
    return tuple(result)


def _self_test():
    import unittest

    # Independent record fixture: the projection sees only its public adapter.
    @dataclass(frozen=True)
    class Record:
        items: tuple[tuple[str, object], ...]

    def record(**values):
        return Record(tuple(values.items()))

    def items(value):
        return value.items if isinstance(value, Record) else None

    def expand(value, pattern, **kw):
        return expand_field_path(value, pattern, model_items=items, **kw)

    class Tests(unittest.TestCase):
        def test_registry_shape(self):
            value = record(import_choices=record(picks=(record(project_id='P1'), record(project_id='P2'))))
            self.assertEqual(expand(value, 'import_choices.picks.#.project_id'), (
                ('import_choices.picks.0.project_id', 'P1'), ('import_choices.picks.1.project_id', 'P2')))

        def test_mapping_and_confirmation_inputs(self):
            choices = {'picks': ({'project_id': 'P1', 'display_name': 'Kitchen'},
                                 {'project_id': 'P2', 'display_name': ''}), 'customers': ()}
            root = {'import_choices': choices}
            self.assertEqual(expand(root, 'import_choices.picks.#.display_name'), (
                ('import_choices.picks.0.display_name', 'Kitchen'), ('import_choices.picks.1.display_name', '')))
            self.assertEqual(expand(root, 'import_choices.customers.#.name'), ())
            self.assertEqual(expand(record(import_choices=record(picks=choices['picks'])),
                                    'import_choices.picks.#.project_id'), expand(root, 'import_choices.picks.#.project_id'))

        def test_nested_positions_and_other_grammar(self):
            root = record(groups=(record(entries=(record(code=0), record(code=False))), record(entries=()),
                                  record(entries=(record(code=None),))))
            self.assertEqual(expand(root, 'groups/*/entries/*/code', separator='/', marker='*'), (
                ('groups/0/entries/0/code', 0), ('groups/0/entries/1/code', False), ('groups/2/entries/0/code', None)))

        def test_missing_scalar_not_lost(self):
            self.assertEqual(expand({}, 'project.display_name'), (('project.display_name', MISSING),))
            self.assertEqual(expand({'x': None}, 'x'), (('x', None),))
            self.assertEqual(expand({'x': ''}, 'x'), (('x', ''),))
            self.assertEqual(expand({'x': ()}, 'x.#.name'), ())
            self.assertEqual(expand({}, 'x.#.name'), ())

        def test_bad_shapes_and_patterns(self):
            for value, path in [({'x': []}, 'x.#.name'), ({'x': 1}, 'x.name'), ({}, 'x..name'), ({}, 'x.0.name')]:
                with self.subTest(path=path), self.assertRaises(ProjectionError):
                    expand(value, path)

        def test_collect_selects_action_and_carrier(self):
            codecs = (FieldCodec('project.name', 'values', 'text'), FieldCodec('credential', 'request', 'text'),
                      FieldCodec('picks.#.id', 'values', 'text'))
            rows = (ActionField('create', 'project.name', 'owner'), ActionField('sign_in', 'credential', 'owner'),
                    ActionField('import', 'picks.#.id', 'page'))
            roots = {'values': {'picks': ({'id': 'P1'}, {'id': 'P2'})}, 'request': {'credential': 'secret'}}
            def collect(action):
                return collect_action_fields(action, roots, rows, codecs, model_items=items)
            self.assertEqual(collect('create'), (ProjectedField('project.name', MISSING, 'values', 'text', 'owner'),))
            self.assertEqual(collect('sign_in'), (ProjectedField('credential', 'secret', 'request', 'text', 'owner'),))
            self.assertEqual(tuple(f.name for f in collect('import')), ('picks.0.id', 'picks.1.id'))
            self.assertEqual(collect('none'), ())

        def test_invalid_configuration_fails_closed(self):
            c = FieldCodec('x', 'values', 'text')
            f = ActionField('a', 'x', 'owner')
            for roots, rows, codecs in [({}, (f,), (c,)), ({'values': {}}, (f,), ()),
                                        ({'values': {}}, (f, f), (c,)), ({'values': {}}, (f,), (c, c))]:
                with self.assertRaises(ProjectionError):
                    collect_action_fields('a', roots, rows, codecs, model_items=items)

    suite = unittest.defaultTestLoader.loadTestsFromTestCase(Tests)
    return 0 if unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful() else 1


if __name__ == '__main__':
    raise SystemExit(_self_test())

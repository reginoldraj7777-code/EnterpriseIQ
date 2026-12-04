"""Desktop compatibility checks missing from generic TMDL deserialization."""

from pathlib import Path
import re

# Measures is an intrinsic Desktop/Analysis Services name, even when quoted.
# Also exclude the documented Analysis Services device-name restrictions.
RESERVED_TABLE_NAMES = {'measures', 'aux', 'clock$', 'con', 'nul', 'prn'} | {
    f'{prefix}{number}' for prefix in ('com', 'lpt') for number in range(1, 10)
}


def validate_table_names(names: list[str]) -> None:
    seen = set()
    for name in names:
        if not name or name != name.strip() or any(ord(c) < 32 for c in name):
            raise ValueError(f'Invalid semantic model table name: {name!r}')
        key = name.casefold()
        if key in RESERVED_TABLE_NAMES:
            raise ValueError(f'Reserved semantic model table name: {name!r}; use _Measures for measures')
        if key in seen:
            raise ValueError(f'Duplicate semantic model table name: {name!r}')
        seen.add(key)


def inspect_model_definitions(definition: Path) -> dict:
    def names(text, pattern):
        return [a.replace("''", "'") if a else b for a, b in re.findall(pattern, text, re.M)]
    declaration = r"^table\s+(?:'((?:[^']|'')+)'|(\S+))\s*$"
    tables = {}
    all_measures = []
    for path in sorted((definition/'tables').glob('*.tmdl')):
        text = path.read_text(encoding='utf-8-sig')
        declared = names(text, declaration)
        if len(declared) != 1 or declared[0] != path.stem:
            raise ValueError(f'Table declaration/filename mismatch: {path.name}')
        name = declared[0]
        if name in tables:
            raise ValueError(f'Duplicate table definition: {name}')
        columns = names(text, r"^\tcolumn\s+(?:'((?:[^']|'')+)'|(\S+))\s*$")
        measures = names(text, r"^\tmeasure\s+(?:'((?:[^']|'')+)'|(\S+))\s*=")
        if len(columns) != len({v.casefold() for v in columns}):
            raise ValueError(f'Duplicate columns in {name}')
        if {v.casefold() for v in columns} & {v.casefold() for v in measures}:
            raise ValueError(f'Column/measure name collision in {name}')
        tables[name] = {'columns': columns, 'measures': measures}
        all_measures.extend(measures)
    validate_table_names(list(tables))
    if len(all_measures) != len({v.casefold() for v in all_measures}):
        raise ValueError('Duplicate case-insensitive DAX measure names')
    refs = names((definition/'model.tmdl').read_text(encoding='utf-8-sig'), r"^ref table\s+(?:'((?:[^']|'')+)'|(\S+))\s*$")
    if len(refs) != len(set(v.casefold() for v in refs)) or set(refs) != set(tables):
        raise ValueError('Model table references are missing, duplicated or stale')
    return {'tables': tables, 'measure_count': len(all_measures), 'reserved_and_duplicate_name_checks': 'PASS'}


def validate_projection(projection, tables):
    field = projection['field']
    kind, binding = next(iter(field.items()))
    table = binding['Expression']['SourceRef']['Entity']
    name = binding['Property']
    members = {'Measure': 'measures', 'Column': 'columns'}
    if kind not in members or name not in tables.get(table, {}).get(members[kind], []):
        raise ValueError(f'Unknown {kind} binding {table}[{name}]')

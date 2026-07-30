import re
from datetime import datetime, timedelta

from .model import CronEntry, CronField, Issue, Overlap

ENV_LINE = re.compile(r'^[A-Za-z_][A-Za-z0-9_]*\s*=')
BOUNDS = {
    'minute': (0, 59),
    'hour': (0, 23),
    'day_of_month': (1, 31),
    'month': (1, 12),
    'day_of_week': (0, 7),
}


def _to_int(text: str, field: str) -> int:
    try:
        return int(text)
    except ValueError as exc:
        raise ValueError(f'invalid value {text!r}') from exc


def _expand_field(name: str, raw: str) -> frozenset[int]:
    low, high = BOUNDS[name]
    values: set[int] = set()
    for part in raw.split(','):
        part = part.strip()
        if not part:
            raise ValueError('empty list item')
        if '/' in part:
            base, step_text = part.split('/', 1)
            step = _to_int(step_text, name)
            if step < 1:
                raise ValueError('step must be positive')
        else:
            base, step = part, 1
        if base == '*':
            start, end = low, high
        elif '-' in base:
            left, right = base.split('-', 1)
            start = _to_int(left, name)
            end = _to_int(right, name)
        else:
            start = _to_int(base, name)
            end = start
        if start < low or end > high or start > end:
            raise ValueError(f'out of range {base!r}')
        values.update(range(start, end + 1, step))
    if not values:
        raise ValueError('no values')
    if name == 'day_of_week':
        values = {0 if value == 7 else value for value in values}
    return frozenset(values)


def parse_entry(line_no: int, text: str) -> tuple[CronEntry | None, list[Issue]]:
    parts = text.split(None, 5)
    if len(parts) < 6:
        return None, [Issue(line_no, 'entry', 'expected five fields and a command')]
    issues: list[Issue] = []
    fields: dict[str, CronField] = {}
    for name, raw in zip(('minute', 'hour', 'day_of_month', 'month', 'day_of_week'), parts[:5]):
        try:
            values = _expand_field(name, raw)
        except ValueError as exc:
            issues.append(Issue(line_no, name, str(exc)))
            continue
        fields[name] = CronField(name=name, values=values, raw=raw)
    if issues:
        return None, issues
    command = parts[5].strip()
    if not command:
        return None, [Issue(line_no, 'command', 'empty command')]
    expression = ' '.join(parts[:5])
    return CronEntry(line_no, expression, fields, command), []


def parse_crontab(text: str) -> tuple[list[CronEntry], list[Issue]]:
    entries: list[CronEntry] = []
    issues: list[Issue] = []
    for line_no, raw_line in enumerate(text.splitlines(), start=1):
        line = raw_line.strip()
        if not line or line.startswith('#'):
            continue
        if ENV_LINE.match(line):
            continue
        entry, line_issues = parse_entry(line_no, line)
        if entry is not None:
            entries.append(entry)
        issues.extend(line_issues)
    return entries, issues


def _pair_overlaps(left: CronEntry, right: CronEntry, start: datetime, window: int) -> bool:
    for offset in range(window):
        moment = start + timedelta(minutes=offset)
        if left.matches(moment) and right.matches(moment):
            return True
    return False


def find_overlaps(entries: list[CronEntry], window: int = 60, start: datetime | None = None) -> list[Overlap]:
    if window < 1:
        return []
    moment = start or datetime.now().replace(second=0, microsecond=0)
    overlaps: list[Overlap] = []
    for index, left in enumerate(entries):
        for right in entries[index + 1:]:
            if _pair_overlaps(left, right, moment, window):
                overlaps.append(Overlap(left, right))
    return overlaps

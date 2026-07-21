from dataclasses import dataclass, field
from datetime import datetime
from typing import Iterable

FIELD_NAMES = ('minute', 'hour', 'day_of_month', 'month', 'day_of_week')


@dataclass(frozen=True)
class CronField:
    name: str
    values: frozenset[int]
    raw: str


@dataclass(frozen=True)
class CronEntry:
    line_no: int
    expression: str
    fields: dict[str, CronField]
    command: str

    def matches(self, moment: datetime) -> bool:
        if moment.minute not in self.fields['minute'].values:
            return False
        if moment.hour not in self.fields['hour'].values:
            return False
        if moment.month not in self.fields['month'].values:
            return False
        dom = self.fields['day_of_month']
        dow = self.fields['day_of_week']
        dom_match = moment.day in dom.values
        dow_match = (moment.isoweekday() % 7) in dow.values
        dom_wild = dom.raw == '*'
        dow_wild = dow.raw == '*'
        if dom_wild and dow_wild:
            return True
        if dom_wild:
            return dow_match
        if dow_wild:
            return dom_match
        return dom_match or dow_match


@dataclass(frozen=True)
class Issue:
    line_no: int
    field: str
    message: str

    def render(self) -> str:
        return f'line {self.line_no}: {self.field}: {self.message}'


@dataclass(frozen=True)
class Overlap:
    left: CronEntry
    right: CronEntry

    def render(self) -> str:
        return f'lines {self.left.line_no} and {self.right.line_no} can fire in the same minute'


@dataclass
class LintReport:
    entries: list[CronEntry] = field(default_factory=list)
    issues: list[Issue] = field(default_factory=list)
    overlaps: list[Overlap] = field(default_factory=list)

    @property
    def clean(self) -> bool:
        return not self.issues and not self.overlaps

    def lines(self) -> Iterable[str]:
        for issue in self.issues:
            yield issue.render()
        for overlap in self.overlaps:
            yield overlap.render()

import argparse
from datetime import datetime
from pathlib import Path

from .model import LintReport
from .parser import find_overlaps, parse_crontab


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog='cronlint')
    parser.add_argument('path', help='crontab file to inspect')
    parser.add_argument('--window', type=int, default=60, help='lookahead minutes (default: 60)')
    return parser


def lint_file(path: Path, window: int, start: datetime | None = None) -> LintReport:
    text = path.read_text(encoding='utf-8')
    entries, issues = parse_crontab(text)
    overlaps = find_overlaps(entries, window=window, start=start)
    return LintReport(entries=entries, issues=issues, overlaps=overlaps)


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.window < 1:
        parser.error('--window must be positive')
    report = lint_file(Path(args.path), args.window)
    for line in report.lines():
        print(line)
    return 0 if report.clean else 1


if __name__ == '__main__':
    raise SystemExit(main())

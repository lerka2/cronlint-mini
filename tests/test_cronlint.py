import sys
import tempfile
import unittest
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))

from cronlint.cli import lint_file
from cronlint.parser import find_overlaps, parse_crontab, parse_entry


class FieldParsingTest(unittest.TestCase):
    def test_expands_ranges_and_steps(self):
        entry, issues = parse_entry(1, '*/15 9-17 * * 1-5 echo hi')
        self.assertEqual(issues, [])
        self.assertIsNotNone(entry)
        self.assertEqual(entry.fields['minute'].values, frozenset({0, 15, 30, 45}))
        self.assertEqual(entry.fields['hour'].values, frozenset(range(9, 18)))

    def test_reports_bad_minute(self):
        entry, issues = parse_entry(3, '61 * * * * echo bad')
        self.assertIsNone(entry)
        self.assertEqual(len(issues), 1)
        self.assertEqual(issues[0].field, 'minute')
        self.assertIn('out of range', issues[0].message)

    def test_skips_comments_and_env(self):
        text = 'SHELL=/bin/sh\n# every minute\n* * * * * echo tick\n'
        entries, issues = parse_crontab(text)
        self.assertEqual(issues, [])
        self.assertEqual(len(entries), 1)
        self.assertEqual(entries[0].command, 'echo tick')


class OverlapTest(unittest.TestCase):
    def test_overlap_inside_window(self):
        entries, issues = parse_crontab('0 9 * * * first\n0 9 * * * second\n')
        self.assertEqual(issues, [])
        start = datetime(2024, 1, 1, 8, 30)
        overlaps = find_overlaps(entries, window=60, start=start)
        self.assertEqual(len(overlaps), 1)

    def test_no_overlap_outside_window(self):
        entries, _ = parse_crontab('0 9 * * * first\n1 9 * * * second\n')
        start = datetime(2024, 1, 1, 8, 30)
        overlaps = find_overlaps(entries, window=30, start=start)
        self.assertEqual(overlaps, [])


class CliTest(unittest.TestCase):
    def test_lint_file_returns_report(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'crontab.txt'
            path.write_text('*/5 * * * * echo a\n*/5 * * * * echo b\n', encoding='utf-8')
            report = lint_file(path, window=10, start=datetime(2024, 1, 1, 0, 0))
            self.assertFalse(report.clean)
            self.assertEqual(len(report.overlaps), 1)


if __name__ == '__main__':
    unittest.main()

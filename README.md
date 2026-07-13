# cronlint-mini

Crontab linter for catching invalid fields and schedules that can fire in the same minute inside a short lookahead window. It reads plain crontab files, skips comments and environment assignments, and prints one finding per line.

```sh
PYTHONPATH=src python -m cronlint.cli crontab.txt --window 60
```

Exit code 0 means clean; 1 means findings. Numeric fields only; comments and KEY=VALUE lines are ignored.

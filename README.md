# sqlite-backup-keeper

Copy a live SQLite database through the online backup API, run
`PRAGMA integrity_check` on the snapshot, then prune older copies by count.

```sh
PYTHONPATH=src python -m sqlitebackup.cli app.db --out backups --keep 5
```

Backups are named `<prefix>-<utc-stamp>.sqlite3`. `--keep` must be at least
1. Use `--json` for a machine-readable summary and `--pages` to tune the
copy batch size.

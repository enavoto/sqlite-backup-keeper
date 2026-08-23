'''Command-line entry point for sqlitebackup.'''
from __future__ import annotations

import argparse
import json
import sqlite3
import sys
from pathlib import Path

from .core import backup_database, prune_backups
from .model import BackupSpec


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog='sqlitebackup',
        description='Copy a live SQLite database and verify the snapshot.',
    )
    parser.add_argument('database', type=Path)
    parser.add_argument('--out', type=Path, default=Path('backups'))
    parser.add_argument('--keep', type=int, default=5)
    parser.add_argument('--prefix')
    parser.add_argument('--pages', type=int, default=256)
    parser.add_argument('--json', action='store_true')
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    prefix = args.prefix or args.database.stem
    try:
        spec = BackupSpec(
            source=args.database,
            out_dir=args.out,
            keep=args.keep,
            prefix=prefix,
            pages=args.pages,
        )
        result = backup_database(spec)
        pruned = prune_backups(spec)
    except (OSError, sqlite3.Error, RuntimeError, ValueError) as exc:
        print(f'sqlitebackup: {exc}', file=sys.stderr)
        return 1
    if args.json:
        payload = {
            'backup': str(result.path),
            'bytes': result.size_bytes,
            'integrity': result.integrity,
            'pages': result.pages,
            'pruned': [str(path) for path in pruned],
        }
        print(json.dumps(payload, sort_keys=True))
    else:
        print(f'backup: {result.path}')
        print(f'integrity: {result.integrity}; bytes: {result.size_bytes}; pages: {result.pages}')
        for path in pruned:
            print(f'pruned: {path}')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())

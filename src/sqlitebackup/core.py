'''Copy and verify SQLite databases with the online backup API.'''
from __future__ import annotations

import sqlite3
from datetime import datetime, timezone
from pathlib import Path

from .model import BackupResult, BackupSpec


def _readonly_uri(path: Path) -> str:
    return path.resolve().as_uri() + '?mode=ro'


def _timestamp() -> str:
    return datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')


def _next_path(spec: BackupSpec) -> Path:
    stamp = _timestamp()
    candidate = spec.out_dir / f'{spec.prefix}-{stamp}.sqlite3'
    counter = 1
    while candidate.exists():
        candidate = spec.out_dir / f'{spec.prefix}-{stamp}-{counter}.sqlite3'
        counter += 1
    return candidate


def _integrity(path: Path) -> str:
    with sqlite3.connect(str(path)) as conn:
        row = conn.execute('PRAGMA integrity_check;').fetchone()
    if not row:
        raise RuntimeError('integrity_check returned no rows')
    value = str(row[0])
    if value != 'ok':
        raise RuntimeError(f'integrity_check failed: {value}')
    return value


def backup_database(spec: BackupSpec) -> BackupResult:
    '''Copy spec.source to a new file and verify the copy.'''
    if not spec.source.is_file():
        raise FileNotFoundError(f'database not found: {spec.source}')
    spec.out_dir.mkdir(parents=True, exist_ok=True)
    dest = _next_path(spec)
    pages = 0
    try:
        with sqlite3.connect(_readonly_uri(spec.source), uri=True) as source:
            with sqlite3.connect(str(dest)) as target:
                def progress(status: int, remaining: int, total: int) -> None:
                    nonlocal pages
                    pages = total - remaining
                source.backup(target, pages=spec.pages, progress=progress)
                target.commit()
        integrity = _integrity(dest)
        return BackupResult(
            path=dest,
            source=spec.source,
            pages=pages,
            size_bytes=dest.stat().st_size,
            integrity=integrity,
        )
    except Exception:
        if dest.exists():
            dest.unlink()
        raise


def _backup_files(spec: BackupSpec) -> list[Path]:
    pattern = f'{spec.prefix}-*.sqlite3'
    return sorted(spec.out_dir.glob(pattern), reverse=True)


def prune_backups(spec: BackupSpec, keep: int | None = None) -> tuple[Path, ...]:
    '''Remove old snapshots, keeping the newest keep files.'''
    limit = spec.keep if keep is None else keep
    if limit < 1:
        raise ValueError('keep must be at least 1')
    files = _backup_files(spec)
    stale = files[limit:]
    for path in stale:
        path.unlink()
    return tuple(stale)

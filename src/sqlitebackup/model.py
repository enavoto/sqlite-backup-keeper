'''Dataclasses for backup requests and results.'''
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class BackupSpec:
    '''Validated inputs for one backup run.'''

    source: Path
    out_dir: Path
    keep: int = 5
    prefix: str = 'app'
    pages: int = 256

    def __post_init__(self) -> None:
        object.__setattr__(self, 'source', Path(self.source))
        object.__setattr__(self, 'out_dir', Path(self.out_dir))
        if self.keep < 1:
            raise ValueError('keep must be at least 1')
        if self.pages < 1:
            raise ValueError('pages must be at least 1')
        allowed = 'abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789-_.'
        if not self.prefix or any(char not in allowed for char in self.prefix):
            raise ValueError('prefix must be a simple file name component')


@dataclass(frozen=True)
class BackupResult:
    '''Outcome of one verified snapshot.'''

    path: Path
    source: Path
    pages: int
    size_bytes: int
    integrity: str


@dataclass(frozen=True)
class BackupRun:
    '''Snapshot plus any old files removed by retention.'''

    result: BackupResult
    pruned: tuple[Path, ...]

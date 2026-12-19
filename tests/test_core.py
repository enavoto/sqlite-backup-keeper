import sqlite3
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))

from sqlitebackup.core import backup_database, prune_backups
from sqlitebackup.model import BackupSpec


class BackupCoreTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.source = self.root / 'app.db'
        with sqlite3.connect(self.source) as conn:
            conn.execute('CREATE TABLE dns (name TEXT PRIMARY KEY, kind TEXT NOT NULL)')
            conn.executemany(
                'INSERT INTO dns VALUES (?, ?)',
                [('alpha.zone', 'A'), ('mx.zone', 'MX')],
            )
        self.out = self.root / 'backups'

    def tearDown(self):
        self.tmp.cleanup()

    def spec(self, keep=5):
        return BackupSpec(source=self.source, out_dir=self.out, keep=keep, prefix='app')

    def test_backup_copies_rows_and_checks_integrity(self):
        result = backup_database(self.spec())
        self.assertTrue(result.path.exists())
        self.assertEqual(result.integrity, 'ok')
        self.assertGreater(result.size_bytes, 0)
        with sqlite3.connect(result.path) as conn:
            rows = conn.execute('SELECT name, kind FROM dns ORDER BY name').fetchall()
        self.assertEqual(rows, [('alpha.zone', 'A'), ('mx.zone', 'MX')])

    def test_prune_keeps_newest_and_leaves_other_files(self):
        self.out.mkdir()
        names = [
            'app-20240101T000000000000Z.sqlite3',
            'app-20240102T000000000000Z.sqlite3',
            'app-20240103T000000000000Z.sqlite3',
        ]
        for name in names:
            (self.out / name).write_text('', encoding='utf-8')
        keep_file = self.out / 'notes.txt'
        keep_file.write_text('keep', encoding='utf-8')
        pruned = prune_backups(self.spec(keep=2))
        self.assertEqual([path.name for path in pruned], [names[0]])
        self.assertTrue((self.out / names[1]).exists())
        self.assertTrue((self.out / names[2]).exists())
        self.assertTrue(keep_file.exists())

    def test_invalid_keep_is_rejected(self):
        with self.assertRaises(ValueError):
            BackupSpec(source=self.source, out_dir=self.out, keep=0)

    def test_missing_source_is_rejected(self):
        spec = BackupSpec(source=self.root / 'missing.db', out_dir=self.out, keep=1)
        with self.assertRaises(FileNotFoundError):
            backup_database(spec)


class CliTest(unittest.TestCase):
    def test_json_summary(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / 'app.db'
            with sqlite3.connect(source) as conn:
                conn.execute('CREATE TABLE t (id INTEGER PRIMARY KEY)')
            from sqlitebackup.cli import main
            code = main([str(source), '--out', str(root / 'backups'), '--keep', '1', '--json'])
            self.assertEqual(code, 0)

    def test_zero_keep_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / 'app.db'
            with sqlite3.connect(source) as conn:
                conn.execute('CREATE TABLE t (id INTEGER PRIMARY KEY)')
            from sqlitebackup.cli import main
            code = main([str(source), '--out', str(root / 'backups'), '--keep', '0'])
            self.assertEqual(code, 1)

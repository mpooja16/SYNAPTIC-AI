from contextlib import closing
from pathlib import Path
import sqlite3
import sys

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))
from backup_database import backup


def test_backup_preserves_data_and_never_overwrites(tmp_path):
    source, dest = tmp_path / "source.db", tmp_path / "backup.db"
    with closing(sqlite3.connect(source)) as db:
        db.execute("CREATE TABLE sample (value TEXT)")
        db.execute("INSERT INTO sample VALUES ('example')")
        db.commit()
        backup(source, dest)
    with closing(sqlite3.connect(dest)) as db:
        assert db.execute("SELECT value FROM sample").fetchone()[0] == "example"
    with pytest.raises(FileExistsError):
        backup(source, dest)

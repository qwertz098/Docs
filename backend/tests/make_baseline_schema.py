"""Writes the schema of 0.1.0's baseline (schema version 1) as SQL for the upgrade test (test_upgrade.py):
tests/data/schema-0.1.0-sqlite.sql and tests/data/schema-0.1.0-postgresql.sql.

The schema is taken from the code itself at commit 7835968 (the first state with schema versions, step 1 only, still with
contracts and accounts): its models' CREATE TABLE and CREATE INDEX statements, compiled for each database, the same as
that version's create_all made them. Kept in the repository so the test needs no Git history; run again only to check
the files (from backend/):  python tests/make_baseline_schema.py"""
import subprocess
import sys
import tempfile
from pathlib import Path

COMMIT = "7835968"
HERE = Path(__file__).resolve().parent


def ddl(root: Path) -> dict[str, str]:
    """The DDL of the models below `root` (an unpacked backend/), one text per dialect."""
    import importlib
    import pkgutil
    sys.path.insert(0, str(root))
    import app
    from app import db
    for mod in pkgutil.iter_modules(app.__path__):
        if mod.name != "main":
            importlib.import_module("app." + mod.name)
    from sqlalchemy.dialects import postgresql, sqlite
    from sqlalchemy.schema import CreateIndex, CreateTable
    out = {}
    for name, dialect in (("sqlite", sqlite.dialect()), ("postgresql", postgresql.dialect())):
        parts = [f"-- Schema of Docs 0.1.0, schema version 1 (commit {COMMIT}), {name}. Made by tests/make_baseline_schema.py."]
        for table in db.Base.metadata.sorted_tables:
            parts.append(str(CreateTable(table).compile(dialect=dialect)).strip() + ";")
            for index in sorted(table.indexes, key=lambda i: i.name or ""):
                parts.append(str(CreateIndex(index).compile(dialect=dialect)).strip() + ";")
        out[name] = "\n\n".join(parts) + "\n"
    return out


def main() -> None:
    if len(sys.argv) > 1:  # the child: print the DDL of the unpacked code
        import json
        print(json.dumps(ddl(Path(sys.argv[1]))))
        return
    import json
    with tempfile.TemporaryDirectory() as tmp:
        archive = subprocess.run(["git", "archive", COMMIT, "backend/app"], cwd=HERE.parents[1], check=True, capture_output=True).stdout
        subprocess.run(["tar", "-x", "-C", tmp], input=archive, check=True)
        res = subprocess.run([sys.executable, __file__, str(Path(tmp) / "backend")], check=True, capture_output=True, text=True,
                             env={"DOCS_DATA_DIR": tmp, "PATH": "/usr/bin:/bin"})
    for name, text in json.loads(res.stdout).items():
        (HERE / "data" / f"schema-0.1.0-{name}.sql").write_text(text, encoding="utf-8")
        print("written", HERE / "data" / f"schema-0.1.0-{name}.sql")


if __name__ == "__main__":
    main()

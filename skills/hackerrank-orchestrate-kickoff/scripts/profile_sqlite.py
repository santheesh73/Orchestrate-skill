#!/usr/bin/env python3
"""Profile the SQLite files and media in a starter's dataset/ folder (read-only).

  profile_sqlite.py dataset/ [--sample 2] [--media]

For each .sqlite/.db file: every table with its row count and columns, a few sample values, and the
column names shared across files (candidate join keys such as ad_id or scope_id). With --media it
also counts files in media/ by extension. Databases are opened read-only; nothing is written.
Use it at kickoff to decide which files the tools must expose. Prints PASS/UNKNOWN lines and a
summary; exit 1 only if a database cannot be opened. Standard library only.
"""

from __future__ import annotations

import argparse
import sqlite3
import sys
from collections import Counter, defaultdict
from pathlib import Path

DB_SUFFIXES = {".sqlite", ".sqlite3", ".db"}
MAX_VALUE_CHARS = 40


def table_names(con: sqlite3.Connection) -> list[str]:
    rows = con.execute("SELECT name FROM sqlite_master WHERE type IN ('table', 'view') ORDER BY name").fetchall()
    return [r[0] for r in rows if not r[0].startswith("sqlite_")]


def short(value: object) -> str:
    text = repr(value)
    return text if len(text) <= MAX_VALUE_CHARS else text[:MAX_VALUE_CHARS - 3] + "..."


def profile_table(con: sqlite3.Connection, table: str, sample: int) -> tuple[int, list[str], list[tuple]]:
    quoted = '"' + table.replace('"', '""') + '"'
    count = con.execute(f"SELECT COUNT(*) FROM {quoted}").fetchone()[0]
    cursor = con.execute(f"SELECT * FROM {quoted} LIMIT ?", (sample,))
    columns = [d[0] for d in cursor.description]
    return count, columns, cursor.fetchall()


def profile_db(path: Path, sample: int, shared: dict[str, set[str]]) -> list[tuple[str, str, str]]:
    out = []
    try:
        con = sqlite3.connect(f"file:{path.resolve().as_posix()}?mode=ro", uri=True)
    except sqlite3.Error as exc:
        return [("FAIL", path.name, f"cannot open: {exc}")]
    with con:
        try:
            tables = table_names(con)
            for table in tables:
                count, columns, rows = profile_table(con, table, sample)
                for column in columns:
                    shared[column].add(f"{path.name}:{table}")
                out.append(("PASS", f"{path.name}:{table}", f"{count} rows; columns {columns}"))
                for row in rows:
                    pairs = ", ".join(f"{c}={short(v)}" for c, v in zip(columns, row, strict=False))
                    out.append(("PASS", f"{path.name}:{table}:sample", pairs))
            if not tables:
                out.append(("UNKNOWN", path.name, "no tables"))
        except sqlite3.Error as exc:
            out.append(("FAIL", path.name, f"query failed: {exc}"))
    con.close()
    return out


def media_summary(root: Path) -> tuple[str, str, str]:
    folder = root / "media"
    if not folder.is_dir():
        return ("UNKNOWN", "media", f"no media/ folder in {root}")
    counts = Counter(p.suffix.lower() or "(none)" for p in folder.rglob("*") if p.is_file())
    return ("PASS", "media", f"{sum(counts.values())} files by type {dict(counts)}; inspect samples before trusting tags")


def join_keys(shared: dict[str, set[str]]) -> list[tuple[str, str, str]]:
    keys = sorted((c, sorted(where)) for c, where in shared.items() if len({w.split(":")[0] for w in where}) > 1)
    return [("PASS", "join_key", f"{column} appears in {len(where)} tables: {where[:6]}") for column, where in keys]


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("folder", type=Path, help="dataset folder holding .sqlite files")
    ap.add_argument("--sample", type=int, default=2, help="sample rows printed per table (default 2)")
    ap.add_argument("--media", action="store_true", help="also count files under media/")
    a = ap.parse_args(argv)
    if not a.folder.is_dir():
        ap.error(f"{a.folder} is not a folder")
    databases = sorted(p for p in a.folder.iterdir() if p.suffix.lower() in DB_SUFFIXES)
    if not databases:
        print(f"UNKNOWN databases: no .sqlite/.db files in {a.folder}")
        return 0
    shared: dict[str, set[str]] = defaultdict(set)
    results = [line for path in databases for line in profile_db(path, a.sample, shared)]
    results += join_keys(shared) + ([media_summary(a.folder)] if a.media else [])
    for status, name, detail in results:
        print(f"{status} {name}: {detail}")
    fails = sum(r[0] == "FAIL" for r in results)
    print(f"SUMMARY: {len(databases)} databases, {fails} FAIL")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())

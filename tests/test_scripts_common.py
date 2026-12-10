"""Every script: --help works, exit 0; and imports only the standard library."""

import ast
import sys

import pytest
from conftest import SCRIPTS, run


@pytest.mark.parametrize("name", sorted(SCRIPTS))
def test_help(name):
    r = run(name, "--help")
    assert r.returncode == 0, r.stderr
    assert "usage" in r.stdout.lower()


@pytest.mark.parametrize("name", sorted(SCRIPTS))
def test_stdlib_only(name):
    tree = ast.parse(SCRIPTS[name].read_text(encoding="utf-8"))
    mods = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            mods |= {a.name.split(".")[0] for a in node.names}
        elif isinstance(node, ast.ImportFrom) and node.level == 0:
            mods.add(node.module.split(".")[0])
    siblings = {p.stem for p in SCRIPTS[name].parent.glob("*.py")}  # helper modules shipped next to the script
    allowed = set(sys.stdlib_module_names) | siblings
    assert mods <= allowed, mods - allowed

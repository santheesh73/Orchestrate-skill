"""Checks behind code_quality.py: Python via ast (exact), JS/TS via regex (labelled APPROX).

Each per-file check takes a SourceFile and the run Options and returns Findings; the two
cross-file checks (duplicate_blocks, over_abstraction's implementation count) take every file.
code_quality.py owns the CLI, file walking, generated_in_source, ruff, allows and the report.
The rules and why the judge cares: build skill references/code-quality.md. Standard library only.
"""

from __future__ import annotations

import ast
import re
from collections.abc import Callable, Iterator
from dataclasses import dataclass, field
from pathlib import PurePosixPath

FAIL = "FAIL"
WARN = "WARN"
FUNCS = (ast.FunctionDef, ast.AsyncFunctionDef)
SCOPES = (*FUNCS, ast.ClassDef, ast.Lambda)
NEST = tuple(getattr(ast, name) for name in ("If", "For", "AsyncFor", "While", "With", "AsyncWith",
                                             "Try", "TryStar", "Match") if hasattr(ast, name))
BRANCHES = (ast.If, ast.IfExp, ast.For, ast.AsyncFor, ast.While, ast.ExceptHandler, ast.match_case)
MAX_PARAMS = 5
MAX_DEPTH = 4
COMPLEXITY_WARN = 10
COMPLEXITY_FAIL = 15
MAX_PROMPT_CHARS = 400
DUPLICATE_WINDOW = 6
ALLOWED_NUMBERS = {0, 1, -1, 2}
BANNED = {"data", "tmp", "temp", "res", "helper", "stuff", "do_it"}
BANNED_FUNCTIONS = {"process", "handle"}  # as variable names (a file handle) they are fine
NUMBERED = re.compile(r"^(data|result|res|tmp|temp)\d+$")
BANNED_MODULES = {"helpers", "helper", "utils", "misc"}
CONSTANT_MODULES = {"constants", "config", "settings"}
NOT_ABSTRACT_BASES = {"Enum", "IntEnum", "StrEnum", "Flag", "TypedDict", "NamedTuple", "BaseModel"}


@dataclass(frozen=True)
class CheckInfo:
    section: str
    hint: str


CHECKS: dict[str, CheckInfo] = {
    "bare_except": CheckInfo("§4", "catch the specific exception (parse, timeout, rate limit, schema)"),
    "broad_except": CheckInfo("§4", "catch the specific exception; the one broad catch is run_row"),
    "print_calls": CheckInfo("§5", "log with logging.getLogger(__name__); print only in main()"),
    "unused_imports": CheckInfo("§10", "delete the import"),
    "public_type_hints": CheckInfo("§2", "annotate every parameter and the return type"),
    "banned_names": CheckInfo("§1", "rename it to what it holds or decides, in the problem's words"),
    "too_many_params": CheckInfo("§7", "group related parameters into a frozen dataclass"),
    "nesting_depth": CheckInfo("§7", "return early, or extract the inner block into a named function"),
    "complexity": CheckInfo("§7", "split the decision into named functions or a rule table"),
    "magic_numbers": CheckInfo("§6", "name it in decide/constants.py or config.py with provenance"),
    "duplicate_blocks": CheckInfo("§7", "extract the repeated block into one function"),
    "over_abstraction": CheckInfo("§3", "use a plain function until a second implementation exists"),
    "generated_in_source": CheckInfo("§11", "move it out of the source tree and git-ignore it"),
    "prompt_literals": CheckInfo("§3", "move the prompt to agent/prompts/system_v1.md, load it once"),
    "docstrings": CheckInfo("§7", "one line on what it decides or returns, and why"),
    "syntax": CheckInfo("§8", "fix the syntax error; no other check can read this file"),
    "ruff": CheckInfo("§8", "run ruff check --fix and ruff format, then fix the rest by hand"),
    "allows": CheckInfo("Allowing a finding", "write # quality: allow <check> — <reason>"),
}


@dataclass(frozen=True)
class Finding:
    check: str
    path: str
    line: int
    message: str
    level: str
    approx: bool = False


@dataclass(frozen=True)
class Options:
    boundaries: tuple[tuple[str, str | None], ...] = (("agent/runner.py", "run_row"),)


@dataclass
class SourceFile:
    path: str
    text: str
    lang: str  # "py" or "js" (JS and TS share the regex checks)
    tree: ast.Module | None = None
    parents: dict[ast.AST, ast.AST] = field(default_factory=dict)

    @property
    def lines(self) -> list[str]:
        return self.text.splitlines()

    @property
    def dirs(self) -> set[str]:
        return set(PurePosixPath(self.path).parts[:-1])

    @property
    def stem(self) -> str:
        return PurePosixPath(self.path).stem

    @property
    def is_typescript(self) -> bool:
        return PurePosixPath(self.path).suffix in {".ts", ".tsx"}


def parse_python(src: SourceFile) -> None:
    """Fill tree and parent links; raises SyntaxError for the caller to report."""
    src.tree = ast.parse(src.text)
    src.parents = {child: node for node in ast.walk(src.tree) for child in ast.iter_child_nodes(node)}


# --- shared helpers -------------------------------------------------------------------------------

def finding(src: SourceFile, check: str, line: int, message: str, level: str = WARN) -> Finding:
    return Finding(check, src.path, line, message, level, approx=src.lang == "js")


def ancestors(src: SourceFile, node: ast.AST) -> Iterator[ast.AST]:
    current = src.parents.get(node)
    while current is not None:
        yield current
        current = src.parents.get(current)


def public_functions(tree: ast.Module) -> Iterator[ast.FunctionDef | ast.AsyncFunctionDef]:
    """Module-level functions and methods of module-level classes whose names have no leading _."""
    for node in tree.body:
        members = node.body if isinstance(node, ast.ClassDef) else [node]
        for member in members:
            if isinstance(member, FUNCS) and not member.name.startswith("_"):
                yield member


def all_functions(tree: ast.Module) -> Iterator[ast.FunctionDef | ast.AsyncFunctionDef]:
    return (node for node in ast.walk(tree) if isinstance(node, FUNCS))


def own_nodes(scope: ast.AST) -> Iterator[ast.AST]:
    """Walk a function's body without entering nested functions, classes or lambdas."""
    stack = list(ast.iter_child_nodes(scope))
    while stack:
        node = stack.pop()
        yield node
        if not isinstance(node, SCOPES):
            stack.extend(ast.iter_child_nodes(node))


def params(func: ast.FunctionDef | ast.AsyncFunctionDef | ast.Lambda) -> list[ast.arg]:
    """Every named parameter, without a leading self or cls."""
    args = func.args
    named = [*args.posonlyargs, *args.args, *args.kwonlyargs]
    if named and named[0].arg in {"self", "cls"}:
        named = named[1:]
    return named


def caught_names(node: ast.expr | None) -> set[str]:
    if isinstance(node, ast.Name):
        return {node.id}
    if isinstance(node, ast.Attribute):
        return {node.attr}
    if isinstance(node, ast.Tuple):
        return set().union(*(caught_names(element) for element in node.elts))
    return set()


def is_silent(body: list[ast.stmt]) -> bool:
    return all(isinstance(stmt, ast.Pass) or (isinstance(stmt, ast.Expr) and isinstance(stmt.value, ast.Constant))
               for stmt in body)


def is_main_guard(test: ast.expr) -> bool:
    return (isinstance(test, ast.Compare) and isinstance(test.left, ast.Name) and test.left.id == "__name__"
            and any(isinstance(item, ast.Constant) and item.value == "__main__" for item in test.comparators))


def banned_reason(name: str, is_function: bool = False) -> str | None:
    if name in BANNED or NUMBERED.match(name) or (is_function and name in BANNED_FUNCTIONS):
        return f"`{name}` says nothing about what it holds"
    if len(name) == 1 and name != "_":
        return f"single-letter name `{name}` outside a loop, comprehension or lambda"
    return None


# --- Python checks ---------------------------------------------------------------------------------

def check_bare_except(src: SourceFile, opts: Options) -> list[Finding]:
    out = []
    for node in ast.walk(src.tree):
        if not isinstance(node, ast.ExceptHandler):
            continue
        caught = caught_names(node.type)
        if node.type is None:
            message = "bare `except:` also catches KeyboardInterrupt and SystemExit"
        elif "BaseException" in caught:
            message = "`except BaseException` also catches KeyboardInterrupt and SystemExit"
        elif "Exception" in caught and is_silent(node.body):
            message = "`except Exception` with an empty body swallows the error"
        else:
            continue
        out.append(finding(src, "bare_except", node.lineno, message, FAIL))
    return out


def in_boundary(src: SourceFile, node: ast.AST, opts: Options) -> bool:
    enclosing = {parent.name for parent in ancestors(src, node) if isinstance(parent, FUNCS)}
    for path, function in opts.boundaries:
        if (src.path == path or src.path.endswith("/" + path)) and (function is None or function in enclosing):
            return True
    return False


def check_broad_except(src: SourceFile, opts: Options) -> list[Finding]:
    out = []
    for node in ast.walk(src.tree):
        if not isinstance(node, ast.ExceptHandler) or "Exception" not in caught_names(node.type):
            continue
        reraises = any(isinstance(inner, ast.Raise) and inner.exc is None for inner in ast.walk(node))
        if is_silent(node.body) or reraises or in_boundary(src, node, opts):
            continue
        out.append(finding(src, "broad_except", node.lineno, "`except Exception` outside the per-row boundary"))
    return out


def check_print_calls(src: SourceFile, opts: Options) -> list[Finding]:
    out = []
    for node in ast.walk(src.tree):
        if not (isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == "print"):
            continue
        in_main = any((isinstance(parent, FUNCS) and parent.name == "main")
                      or (isinstance(parent, ast.If) and is_main_guard(parent.test))
                      for parent in ancestors(src, node))
        if not in_main:
            out.append(finding(src, "print_calls", node.lineno, "print() outside main()", FAIL))
    return out


def imported_names(tree: ast.Module) -> Iterator[tuple[str, ast.stmt]]:
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom) and node.module == "__future__":
            continue
        if not isinstance(node, (ast.Import, ast.ImportFrom)):
            continue
        for alias in node.names:
            if alias.name == "*" or alias.asname == alias.name:  # `import x as x` is an explicit re-export
                continue
            yield (alias.asname or alias.name.split(".")[0]), node


def annotation_string_names(tree: ast.Module) -> set[str]:
    """Names inside string annotations such as "Observation" or "list[Rule]"."""
    annotations = [node.annotation for node in ast.walk(tree) if isinstance(node, (ast.arg, ast.AnnAssign))]
    annotations += [node.returns for node in all_functions(tree)]
    strings = [node.value for annotation in filter(None, annotations) for node in ast.walk(annotation)
               if isinstance(node, ast.Constant) and isinstance(node.value, str)]
    return {name for text in strings for name in re.findall(r"[A-Za-z_]\w*", text)}


def dunder_all_names(tree: ast.Module) -> set[str]:
    assigns = [node for node in ast.walk(tree) if isinstance(node, ast.Assign)
               and any(getattr(target, "id", "") == "__all__" for target in node.targets)]
    return {item.value for node in assigns for item in ast.walk(node.value) if isinstance(item, ast.Constant)}


def used_names(tree: ast.Module) -> set[str]:
    """Every name read anywhere, plus string annotations and __all__ (both count as uses)."""
    used = {node.id for node in ast.walk(tree) if isinstance(node, ast.Name)}
    return used | annotation_string_names(tree) | dunder_all_names(tree)


def check_unused_imports(src: SourceFile, opts: Options) -> list[Finding]:
    if src.stem == "__init__":
        return []
    used, lines = used_names(src.tree), src.lines
    out = []
    for name, node in imported_names(src.tree):
        span = lines[node.lineno - 1:node.end_lineno]
        if name not in used and not any("noqa" in line for line in span):
            out.append(finding(src, "unused_imports", node.lineno, f"`{name}` is imported but never used", FAIL))
    return out


def check_public_type_hints(src: SourceFile, opts: Options) -> list[Finding]:
    out = []
    for func in public_functions(src.tree):
        args = func.args
        everything = [*params(func), *filter(None, (args.vararg, args.kwarg))]
        missing = [arg.arg for arg in everything if arg.annotation is None]
        missing += ["return"] if func.returns is None else []
        if missing:
            out.append(finding(src, "public_type_hints", func.lineno, f"{func.name}(): no hint for {', '.join(missing)}"))
    return out


def loop_targets(tree: ast.Module) -> set[ast.AST]:
    targets = [node.target for node in ast.walk(tree) if isinstance(node, (ast.For, ast.AsyncFor, ast.comprehension))]
    return {name for target in targets for name in ast.walk(target)}


def named_sites(tree: ast.Module) -> Iterator[tuple[str, int, bool]]:
    """Every name the author chose (name, line, is_function): functions, classes, parameters, variables."""
    exempt = loop_targets(tree)
    for node in ast.walk(tree):
        if isinstance(node, (*FUNCS, ast.ClassDef)):
            yield node.name, node.lineno, isinstance(node, FUNCS)
        if isinstance(node, FUNCS):
            yield from ((arg.arg, arg.lineno, False) for arg in params(node))
        if isinstance(node, ast.Name) and isinstance(node.ctx, ast.Store) and node not in exempt:
            yield node.id, node.lineno, False


def check_banned_names(src: SourceFile, opts: Options) -> list[Finding]:
    out = []
    if src.stem in BANNED_MODULES:
        out.append(finding(src, "banned_names", 1, f"module `{src.stem}` is a dumping ground; name it by its role"))
    seen = set()
    for name, line, is_function in named_sites(src.tree):
        reason = banned_reason(name, is_function)
        if reason and (name, line) not in seen:
            seen.add((name, line))
            out.append(finding(src, "banned_names", line, reason))
    return out


def check_too_many_params(src: SourceFile, opts: Options) -> list[Finding]:
    return [finding(src, "too_many_params", func.lineno, f"{func.name}() takes {len(params(func))} parameters")
            for func in all_functions(src.tree) if len(params(func)) > MAX_PARAMS]


def block_depth(stmts: list[ast.stmt], depth: int) -> int:
    """Deepest control-flow nesting in a block; an `elif` stays at its `if`'s depth."""
    deepest = depth
    for stmt in stmts:
        if isinstance(stmt, NEST):
            deepest = max(deepest, statement_depth(stmt, depth + 1))
    return deepest


def statement_depth(stmt: ast.stmt, depth: int) -> int:
    orelse = getattr(stmt, "orelse", [])
    is_elif = isinstance(stmt, ast.If) and len(orelse) == 1 and isinstance(orelse[0], ast.If)
    blocks = [stmt.body, getattr(stmt, "finalbody", [])]
    blocks += [handler.body for handler in getattr(stmt, "handlers", [])]
    blocks += [case.body for case in getattr(stmt, "cases", [])]
    deepest = max(block_depth(block, depth) for block in blocks)
    if is_elif:
        return max(deepest, statement_depth(orelse[0], depth))
    return max(deepest, block_depth(orelse, depth))


def check_nesting_depth(src: SourceFile, opts: Options) -> list[Finding]:
    out = []
    for func in all_functions(src.tree):
        depth = block_depth(func.body, 0)
        if depth > MAX_DEPTH:
            out.append(finding(src, "nesting_depth", func.lineno, f"{func.name}() nests {depth} levels deep"))
    return out


def complexity(func: ast.FunctionDef | ast.AsyncFunctionDef) -> int:
    """McCabe-style: 1 + branches + extra boolean operands + comprehension ifs + except handlers."""
    score = 1
    for node in own_nodes(func):
        if isinstance(node, BRANCHES):
            score += 1
        elif isinstance(node, ast.BoolOp):
            score += len(node.values) - 1
        elif isinstance(node, ast.comprehension):
            score += len(node.ifs)
    return score


def check_complexity(src: SourceFile, opts: Options) -> list[Finding]:
    out = []
    for func in all_functions(src.tree):
        score = complexity(func)
        if score > COMPLEXITY_WARN:
            level = FAIL if score > COMPLEXITY_FAIL else WARN
            out.append(finding(src, "complexity", func.lineno, f"{func.name}() complexity {score}", level))
    return out


def constant_assignments(tree: ast.Module) -> list[ast.stmt]:
    """Module- and class-level assignments to UPPER_CASE names: the place numbers belong."""
    scopes = [tree, *(node for node in ast.walk(tree) if isinstance(node, ast.ClassDef))]
    found = []
    for stmt in (stmt for scope in scopes for stmt in scope.body if isinstance(stmt, (ast.Assign, ast.AnnAssign))):
        targets = stmt.targets if isinstance(stmt, ast.Assign) else [stmt.target]
        if all(isinstance(target, ast.Name) and target.id.isupper() for target in targets):
            found.append(stmt)
    return found


def exempt_number_nodes(tree: ast.Module) -> set[ast.AST]:
    """Constants in default arguments, annotations, subscripts and UPPER_CASE assignments."""
    roots: list[ast.AST] = list(constant_assignments(tree))
    for node in ast.walk(tree):
        if isinstance(node, FUNCS):
            roots += [*node.args.defaults, *filter(None, [*node.args.kw_defaults, node.returns])]
        elif isinstance(node, (ast.arg, ast.AnnAssign)):
            roots += filter(None, [node.annotation])
        elif isinstance(node, ast.Subscript):
            roots.append(node.slice)
    return {inner for root in roots for inner in ast.walk(root)}


def check_magic_numbers(src: SourceFile, opts: Options) -> list[Finding]:
    if not src.dirs & {"decide", "agent"} or src.stem in CONSTANT_MODULES:
        return []
    exempt, out = exempt_number_nodes(src.tree), []
    for node in ast.walk(src.tree):
        is_number = isinstance(node, ast.Constant) and type(node.value) in (int, float)
        if not is_number or node in exempt:
            continue
        parent = src.parents.get(node)
        value = -node.value if isinstance(parent, ast.UnaryOp) and isinstance(parent.op, ast.USub) else node.value
        if value not in ALLOWED_NUMBERS:
            out.append(finding(src, "magic_numbers", node.lineno, f"magic number {value} in logic"))
    return out


def docstring_nodes(tree: ast.Module) -> set[ast.AST]:
    scopes = [tree, *(node for node in ast.walk(tree) if isinstance(node, (*FUNCS, ast.ClassDef)))]
    return {scope.body[0].value for scope in scopes
            if scope.body and isinstance(scope.body[0], ast.Expr) and isinstance(scope.body[0].value, ast.Constant)}


def check_prompt_literals(src: SourceFile, opts: Options) -> list[Finding]:
    if "agent" not in src.dirs:
        return []
    skip, out = docstring_nodes(src.tree), []
    for node in ast.walk(src.tree):
        if isinstance(node, ast.JoinedStr):
            skip |= set(node.values)
            size = sum(len(part.value) for part in node.values if isinstance(part, ast.Constant))
        elif isinstance(node, ast.Constant) and isinstance(node.value, str) and node not in skip:
            size = len(node.value)
        else:
            continue
        if size > MAX_PROMPT_CHARS:
            out.append(finding(src, "prompt_literals", node.lineno, f"{size}-character string literal in agent/"))
    return out


def check_docstrings(src: SourceFile, opts: Options) -> list[Finding]:
    if not src.dirs & {"decide", "agent"}:
        return []
    out = []
    if ast.get_docstring(src.tree) is None and src.tree.body:
        out.append(finding(src, "docstrings", 1, "module has no docstring saying its role in the 2-minute path"))
    out += [finding(src, "docstrings", func.lineno, f"{func.name}() has no docstring")
            for func in public_functions(src.tree) if ast.get_docstring(func) is None]
    return out


def class_has_state(node: ast.ClassDef) -> bool:
    if any(isinstance(stmt, (ast.Assign, ast.AnnAssign)) for stmt in node.body):
        return True
    for inner in ast.walk(node):
        if isinstance(inner, ast.Attribute) and isinstance(inner.ctx, ast.Store):
            return True
        if isinstance(inner, FUNCS) and inner.name == "__init__":
            return True
    return False


def base_names(node: ast.ClassDef) -> set[str]:
    bases = [base.value if isinstance(base, ast.Subscript) else base for base in node.bases]
    return set().union(*(caught_names(base) for base in bases)) if bases else set()


def is_plain_class(node: ast.ClassDef) -> bool:
    bases = base_names(node)
    special = bases & (NOT_ABSTRACT_BASES | {"ABC", "Protocol"}) or any(name.endswith(("Error", "Exception"))
                                                                         for name in bases)
    return not node.decorator_list and not special


def single_call(func: ast.FunctionDef | ast.AsyncFunctionDef) -> ast.Call | None:
    """The call, when the body (after any docstring) is one `return call(...)` or `call(...)`."""
    body = func.body[1:] if ast.get_docstring(func) is not None else func.body
    if func.decorator_list or len(body) != 1 or not isinstance(body[0], (ast.Return, ast.Expr)):
        return None
    return body[0].value if isinstance(body[0].value, ast.Call) else None


def is_renaming_wrapper(func: ast.FunctionDef | ast.AsyncFunctionDef) -> bool:
    """True when the function only forwards its own parameters, unchanged, to one other call."""
    call, names = single_call(func), [arg.arg for arg in params(func)]
    if call is None or not names:
        return False
    positional = [arg.id for arg in call.args if isinstance(arg, ast.Name)]
    keywords = [kw.arg for kw in call.keywords if isinstance(kw.value, ast.Name) and kw.value.id == kw.arg]
    passed_through = len(positional) == len(call.args) and len(keywords) == len(call.keywords)
    return passed_through and positional == names[:len(positional)] and set(positional + keywords) == set(names)


def check_over_abstraction(src: SourceFile, opts: Options) -> list[Finding]:
    out = []
    for node in ast.walk(src.tree):
        if isinstance(node, ast.ClassDef) and is_plain_class(node) and not class_has_state(node):
            methods = [item for item in node.body if isinstance(item, FUNCS)]
            if len([item for item in methods if not item.name.startswith("_")]) == 1:
                out.append(finding(src, "over_abstraction", node.lineno,
                                   f"class {node.name} has one public method and no state; use a function"))
        elif isinstance(node, FUNCS) and is_renaming_wrapper(node):
            out.append(finding(src, "over_abstraction", node.lineno,
                               f"{node.name}() only passes its arguments to another call"))
    return out


# --- cross-file checks -----------------------------------------------------------------------------

def method_names(node: ast.ClassDef) -> set[str]:
    return {item.name for item in node.body if isinstance(item, FUNCS)
            and (not item.name.startswith("__") or item.name == "__call__")}


def is_abstract(node: ast.ClassDef) -> bool:
    metaclass = any(kw.arg == "metaclass" and "ABCMeta" in caught_names(kw.value) for kw in node.keywords)
    return bool(base_names(node) & {"ABC", "Protocol"}) or metaclass


def implementations(abstract: ast.ClassDef, classes: list[ast.ClassDef]) -> list[str]:
    """Classes that subclass it by name, or (for a Protocol) define all of its methods."""
    wanted = method_names(abstract)
    nominal = {node.name for node in classes if abstract.name in base_names(node)}
    structural = {node.name for node in classes
                  if wanted and wanted <= method_names(node) and not is_abstract(node)}
    return sorted((nominal | structural) - {abstract.name})


def implementation_counts(files: list[SourceFile]) -> list[Finding]:
    """An ABC or Protocol with at most one implementation across the shipped code is a WARN."""
    located = [(src, node) for src in files if src.tree for node in ast.walk(src.tree) if isinstance(node, ast.ClassDef)]
    classes = [node for _, node in located]
    out = []
    for src, abstract in ((src, node) for src, node in located if is_abstract(node)):
        impls = implementations(abstract, classes)
        if len(impls) <= 1:
            named = f" ({impls[0]})" if impls else ""
            message = f"{abstract.name} has {len(impls)} implementation{named}; a second one earns the abstraction"
            out.append(finding(src, "over_abstraction", abstract.lineno, message))
    return out


def normalized_lines(src: SourceFile) -> list[tuple[int, str]]:
    """Code lines worth comparing: no blanks, comments, imports or near-empty punctuation lines."""
    kept = []
    for number, line in enumerate(src.lines, 1):
        text = " ".join(line.split())
        if text.startswith(("#", "//", "import ", "from ")) or sum(char.isalnum() for char in text) < 4:
            continue
        kept.append((number, text))
    return kept


def duplicate_blocks(files: list[SourceFile]) -> list[Finding]:
    """A window of DUPLICATE_WINDOW identical normalized lines seen twice; one finding per copied run."""
    first_seen: dict[tuple[str, ...], tuple[str, int]] = {}
    out, last_reported = [], {}
    for src in files:
        kept = normalized_lines(src)
        for start in range(len(kept) - DUPLICATE_WINDOW + 1):
            window = tuple(text for _, text in kept[start:start + DUPLICATE_WINDOW])
            line = kept[start][0]
            origin = first_seen.setdefault(window, (src.path, line))
            if origin == (src.path, line) or last_reported.get(src.path, -DUPLICATE_WINDOW) > start - DUPLICATE_WINDOW:
                continue
            last_reported[src.path] = start
            out.append(Finding("duplicate_blocks", src.path, line,
                               f"{DUPLICATE_WINDOW}+ lines repeat {origin[0]}:{origin[1]}", WARN))
    return out


# --- JS / TS checks (regex, APPROX) ------------------------------------------------------------------

JS_COMMENT = re.compile(r"/\*.*?\*/|//[^\n]*", re.S)
JS_IMPORT = re.compile(r"\bimport\s+(?:type\s+)?([\w$*\s{},]+?)\s+from\s+['\"][^'\"]+['\"]", re.S)
JS_DECL = re.compile(r"\b(?:function|const|let|var|class)\s+([A-Za-z_$][\w$]*)")
JS_EXPORT_FN = re.compile(r"export\s+(?:default\s+)?(?:async\s+)?function\s+(\w+)\s*(?:<[^>]*>)?\s*\(([^)]*)\)\s*(:)?")
JS_STRING = re.compile(r"`(?:[^`\\]|\\.)*`|\"(?:[^\"\\\n]|\\.)*\"|'(?:[^'\\\n]|\\.)*'", re.S)


def js_code(src: SourceFile) -> str:
    """Source with comments blanked out (newlines kept, so line numbers still match)."""
    return JS_COMMENT.sub(lambda match: re.sub(r"[^\n]", " ", match.group()), src.text)


def line_of(text: str, offset: int) -> int:
    return text.count("\n", 0, offset) + 1


def js_bare_except(src: SourceFile, opts: Options) -> list[Finding]:
    code = js_code(src)
    return [finding(src, "bare_except", line_of(code, match.start()), "empty catch block swallows the error", FAIL)
            for match in re.finditer(r"\bcatch\s*(?:\([^)]*\))?\s*\{\s*\}", code)]


def js_print_calls(src: SourceFile, opts: Options) -> list[Finding]:
    if src.stem in {"main", "cli", "index"}:
        return []
    code = js_code(src)
    return [finding(src, "print_calls", line_of(code, match.start()), "console.log outside the CLI entry", FAIL)
            for match in re.finditer(r"\bconsole\.(?:log|debug|info)\s*\(", code)]


def js_import_names(clause: str) -> list[str]:
    names = re.findall(r"\*\s*as\s+([\w$]+)", clause)
    braces = re.search(r"\{([^}]*)\}", clause)
    if braces:
        for item in filter(None, (part.strip() for part in braces.group(1).split(","))):
            names.append(item.split(" as ")[-1].replace("type ", "").strip())
    default = re.match(r"\s*([\w$]+)\s*(?:,|$)", clause)
    return names + ([default.group(1)] if default else [])


def js_unused_imports(src: SourceFile, opts: Options) -> list[Finding]:
    code, out = js_code(src), []
    for match in JS_IMPORT.finditer(code):
        rest = code[:match.start()] + code[match.end():]
        for name in js_import_names(match.group(1)):
            if not re.search(rf"(?<![\w$]){re.escape(name)}(?![\w$])", rest):
                out.append(finding(src, "unused_imports", line_of(code, match.start()),
                                   f"`{name}` is imported but never used", FAIL))
    return out


def js_public_type_hints(src: SourceFile, opts: Options) -> list[Finding]:
    if not src.is_typescript:
        return []
    code, out = js_code(src), []
    for match in JS_EXPORT_FN.finditer(code):
        parts = [part.strip() for part in match.group(2).split(",") if part.strip()]
        missing = [part.split(":")[0].strip() for part in parts if ":" not in part or re.search(r":\s*any\b", part)]
        missing += [] if match.group(3) else ["return"]
        if missing:
            out.append(finding(src, "public_type_hints", line_of(code, match.start()),
                               f"{match.group(1)}(): no type (or any) for {', '.join(missing)}"))
    return out


def js_banned_names(src: SourceFile, opts: Options) -> list[Finding]:
    code = js_code(src)
    out = [finding(src, "banned_names", 1, f"module `{src.stem}` is a dumping ground; name it by its role")
           ] if src.stem in BANNED_MODULES else []
    for match in JS_DECL.finditer(code):
        line_start = code.rfind("\n", 0, match.start()) + 1
        in_loop_head = re.search(r"\bfor\s*\(\s*$", code[line_start:match.start()])
        is_function = match.group().startswith("function")
        reason = None if in_loop_head else banned_reason(match.group(1), is_function)
        if reason:
            out.append(finding(src, "banned_names", line_of(code, match.start()), reason))
    return out


def js_prompt_literals(src: SourceFile, opts: Options) -> list[Finding]:
    if "agent" not in src.dirs:
        return []
    code = js_code(src)
    return [finding(src, "prompt_literals", line_of(code, match.start()),
                    f"{len(match.group()) - 2}-character string literal in agent/")
            for match in JS_STRING.finditer(code) if len(match.group()) - 2 > MAX_PROMPT_CHARS]


CheckFn = Callable[[SourceFile, Options], list[Finding]]

PY_CHECKS: dict[str, CheckFn] = {
    "bare_except": check_bare_except, "broad_except": check_broad_except, "print_calls": check_print_calls,
    "unused_imports": check_unused_imports, "public_type_hints": check_public_type_hints,
    "banned_names": check_banned_names, "too_many_params": check_too_many_params,
    "nesting_depth": check_nesting_depth, "complexity": check_complexity, "magic_numbers": check_magic_numbers,
    "over_abstraction": check_over_abstraction, "prompt_literals": check_prompt_literals,
    "docstrings": check_docstrings,
}
JS_CHECKS: dict[str, CheckFn] = {
    "bare_except": js_bare_except, "print_calls": js_print_calls, "unused_imports": js_unused_imports,
    "public_type_hints": js_public_type_hints, "banned_names": js_banned_names,
    "prompt_literals": js_prompt_literals,
}
CROSS_FILE_CHECKS: dict[str, Callable[[list[SourceFile]], list[Finding]]] = {
    "duplicate_blocks": duplicate_blocks, "over_abstraction": implementation_counts,
}


def run_file_checks(src: SourceFile, opts: Options, selected: set[str]) -> list[Finding]:
    table = PY_CHECKS if src.lang == "py" else JS_CHECKS
    return [item for name, check in table.items() if name in selected for item in check(src, opts)]

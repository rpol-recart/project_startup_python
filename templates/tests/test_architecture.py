"""Python AST-страж архитектуры, размеров, сложности, клонов, магии и I/O-границ."""

from __future__ import annotations

import ast
import hashlib
import re
from pathlib import Path

# === КОНФИГУРАЦИЯ ПРОЕКТА (настроить при старте) ===
PACKAGE_NAME = "<pkg>"
ROOT_DIR = Path(__file__).resolve().parents[1]
SRC_ROOT = ROOT_DIR / "src" / PACKAGE_NAME
REPORTS_ROOT = ROOT_DIR / "reports"

ALLOWED_BLOCK_DEPS: dict[str, frozenset[str]] = {"core": frozenset(), "cli": frozenset({"core"})}
PURE_BLOCKS: frozenset[str] = frozenset()  # Блоки чистой логики без БД, сети и subprocess
CAUSAL_BLOCKS: frozenset[str] = frozenset()  # (Опц.) блоки временных рядов (запрет доступа к будущему)
FORBIDDEN_EXTERNAL_PACKAGES: frozenset[str] = frozenset()  # Напр.: {"scipy", "matplotlib"}
FORBIDDEN_PURE_BLOCK_IMPORTS: frozenset[str] = frozenset({
    "sqlite3",
    "psycopg",
    "psycopg2",
    "asyncpg",
    "pymysql",
    "sqlalchemy",
    "requests",
    "httpx",
    "aiohttp",
    "urllib",
    "socket",
    "subprocess",
})
FORBIDDEN_PURE_BLOCK_CALLS: frozenset[str] = frozenset({"query", "query_df", "execute", "cursor", "connect"})
REPORTS_FORBIDDEN_IMPORTS: frozenset[str] = frozenset({PACKAGE_NAME, "reports"})

# Бюджеты Дня 0
MAX_FILE_LOC, MAX_FUNC_LOC, MAX_MCCABE, MAX_NESTING, MAX_ARGS, MAX_TOP_DEFS = 350, 70, 12, 4, 6, 12
MAX_PARAMS_USE_FLAGS, MIN_CLONE_STMTS, MIN_CLONE_SPAN_LINES, MAX_BAKED_NUM_TUPLE = 3, 8, 18, 10
TRIVIAL_LITERALS: frozenset[int | float] = frozenset({0, 1, -1, 2, 0.0, 1.0, 0.5})

REQUIRE_PROVENANCE_TAGS = True
# Универсальные теги; проект может расширить (напр. "[ФИЗИКА]", "[РЕГУЛЯТОРИКА]")
PROVENANCE_TAGS: tuple[str, ...] = ("[СТАНДАРТ]", "[ДОМЕН]", "[КОНТРАКТ]", "[КАЛИБРОВКА]", "[ЭВРИСТИКА]", "[ЧИСЛЕННЫЙ]")

# Храповики (ratchet) для legacy-кода: на Дне 0 пусты, меняются только в сторону уменьшения!
BASELINE_FILE_LOC: dict[str, int] = {}
BASELINE_FUNC_METRICS: dict[str, tuple[int, int, int]] = {}  # "rel:qual" -> (loc, mccabe, nesting)
BASELINE_CLONE_HASHES: frozenset[str] = frozenset()
BASELINE_MAGIC_FILES: dict[str, int] = {}
LEGACY_IMPORT_ALLOWLIST: frozenset[tuple[str, str]] = frozenset()
LEGACY_PRIVATE_IMPORT_ALLOWLIST: frozenset[tuple[str, str, str]] = frozenset()

_ROOT_FILE_BLOCK = {"__init__.py": "core", "__main__.py": "cli"}
_BRANCH_NODES = (ast.If, ast.While, ast.For, ast.AsyncFor, ast.ExceptHandler, ast.IfExp)
_NESTING_NODES = (ast.For, ast.AsyncFor, ast.While, ast.With, ast.AsyncWith)
_SKIP_SCOPE = (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)
_TRY_STAR = getattr(ast, "TryStar", None)
_MATCH = getattr(ast, "Match", None)


def _iter_parsed_sources() -> list[tuple[str, ast.Module, list[str]]]:
    if not SRC_ROOT.exists():
        return []
    return [
        (p.relative_to(SRC_ROOT).as_posix(), ast.parse(t := p.read_text(encoding="utf-8"), filename=str(p)), t.splitlines())
        for p in sorted(SRC_ROOT.rglob("*.py"))
    ]


def _file_block(rel: str) -> str:
    if "/" in rel:
        return rel.split("/", 1)[0]
    if rel in _ROOT_FILE_BLOCK:
        return _ROOT_FILE_BLOCK[rel]
    raise AssertionError(f"Запрещённый модуль верхнего уровня в src/{PACKAGE_NAME}: {rel}")


def _module_block(mod: str) -> str | None:
    parts = mod.split(".")
    if parts[0] != PACKAGE_NAME:
        return None
    if len(parts) == 1:
        return "core"
    if parts[1] in ALLOWED_BLOCK_DEPS:
        return parts[1]
    raise AssertionError(f"Импорт неизвестного подмодуля: {mod}")


def _is_num(val: object) -> bool:
    return isinstance(val, (int, float)) and not isinstance(val, bool)


def _has_num_in(node: ast.AST) -> bool:
    return any(isinstance(s, ast.Constant) and _is_num(s.value) for s in ast.walk(node))


def _iter_imports(tree: ast.AST) -> list[tuple[int, str, list[str]]]:
    out: list[tuple[int, str, list[str]]] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            out.extend((node.lineno, a.name, []) for a in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            out.append((node.lineno, node.module, [a.name for a in node.names]))
    return out


def _mccabe(fn: ast.AST) -> int:
    score = 1
    stack = list(ast.iter_child_nodes(fn))
    while stack:
        node = stack.pop()
        if isinstance(node, _BRANCH_NODES):
            score += 1
        elif _MATCH is not None and isinstance(node, _MATCH):
            score += len(node.cases)
        elif isinstance(node, ast.BoolOp):
            score += len(node.values) - 1
        elif isinstance(node, ast.comprehension):
            score += 1 + len(node.ifs)
        if not isinstance(node, _SKIP_SCOPE):
            stack.extend(ast.iter_child_nodes(node))
    return score


def _child_branches(stmt: ast.stmt, depth: int) -> list[tuple[list[ast.stmt], int]]:
    if isinstance(stmt, ast.If):
        is_elif = len(stmt.orelse) == 1 and isinstance(stmt.orelse[0], ast.If)
        tail = [(stmt.orelse, depth if is_elif else depth + 1)] if stmt.orelse else []
        return [(stmt.body, depth + 1), *tail]
    if isinstance(stmt, _NESTING_NODES):
        orelse = getattr(stmt, "orelse", [])
        return [(stmt.body, depth + 1), *([(orelse, depth + 1)] if orelse else [])]
    try_types = (ast.Try, _TRY_STAR) if _TRY_STAR is not None else (ast.Try,)
    if isinstance(stmt, try_types):
        groups = (stmt.body, stmt.orelse, stmt.finalbody, *(h.body for h in stmt.handlers))
        return [(g, depth + 1) for g in groups if g]
    if _MATCH is not None and isinstance(stmt, _MATCH):
        return [(case.body, depth + 1) for case in stmt.cases if case.body]
    return []


def _max_nesting_stmts(stmts: list[ast.stmt], depth: int) -> int:
    best = depth
    for stmt in stmts:
        if not isinstance(stmt, _SKIP_SCOPE):
            for branch, next_depth in _child_branches(stmt, depth):
                best = max(best, _max_nesting_stmts(branch, next_depth))
    return best


def _count_args(fn: ast.FunctionDef | ast.AsyncFunctionDef) -> int:
    pos = list(fn.args.posonlyargs) + list(fn.args.args)
    if pos and pos[0].arg in {"self", "cls"}:
        pos = pos[1:]
    return len(pos) + len(fn.args.kwonlyargs)


class _CloneNorm(ast.NodeTransformer):
    def visit_Name(self, node: ast.Name) -> ast.AST:
        return ast.copy_location(ast.Name(id="V", ctx=node.ctx), node)

    def visit_arg(self, node: ast.arg) -> ast.AST:
        return ast.copy_location(ast.arg(arg="A", annotation=None), node)

    def visit_Constant(self, node: ast.Constant) -> ast.AST:
        tag = f"<{type(node.value).__name__}>" if isinstance(node.value, (int, float, str)) and not isinstance(node.value, bool) else node.value
        return ast.copy_location(ast.Constant(value=tag), node)


def _signed_num_literal(node: ast.AST) -> float | int | None:
    if isinstance(node, ast.Constant) and _is_num(node.value):
        return node.value
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.UAdd, ast.USub)) and isinstance(node.operand, ast.Constant):
        v = node.operand.value
        return (-v if isinstance(node.op, ast.USub) else v) if _is_num(v) else None
    return None


def _scan_magic(node: ast.AST, out: list[tuple[int, float | int]], in_sub: bool = False) -> None:
    if isinstance(node, _SKIP_SCOPE):
        return
    if isinstance(node, ast.Subscript):
        _scan_magic(node.value, out, False)
        _scan_magic(node.slice, out, True)
        return
    num = _signed_num_literal(node)
    if num is not None:
        if not (in_sub and isinstance(num, int)) and num not in TRIVIAL_LITERALS:
            out.append((node.lineno, num))
        return
    for child in ast.iter_child_nodes(node):
        _scan_magic(child, out, in_sub)


def _has_provenance_tag(lines: list[str], lineno: int) -> bool:
    window = lines[max(0, lineno - 4) : min(len(lines), lineno)]
    return any("#" in ln and any(tag in ln.split("#", 1)[1] for tag in PROVENANCE_TAGS) for ln in window)


def _iter_functions(tree: ast.Module) -> list[tuple[str, ast.FunctionDef | ast.AsyncFunctionDef]]:
    found: list[tuple[str, ast.FunctionDef | ast.AsyncFunctionDef]] = []

    def _walk(body: list[ast.stmt], prefix: str) -> None:
        for st in body:
            if isinstance(st, ast.ClassDef):
                _walk(st.body, f"{prefix}{st.name}.")
            elif isinstance(st, (ast.FunctionDef, ast.AsyncFunctionDef)):
                q = f"{prefix}{st.name}"
                found.append((q, st))
                _walk(st.body, f"{q}.")

    _walk(tree.body, "")
    return found


def test_dependency_graph_is_acyclic() -> None:
    color: dict[str, int] = {}

    def _dfs(node: str, trail: list[str]) -> None:
        color[node] = 1
        for nxt in sorted(ALLOWED_BLOCK_DEPS.get(node, frozenset())):
            if color.get(nxt, 0) == 1:
                raise AssertionError(f"Цикл в ALLOWED_BLOCK_DEPS: {' -> '.join([*trail, nxt])}")
            if color.get(nxt, 0) == 0:
                _dfs(nxt, [*trail, nxt])
        color[node] = 2

    for blk in sorted(ALLOWED_BLOCK_DEPS):
        if color.get(blk, 0) == 0:
            _dfs(blk, [blk])


def test_block_dependency_matrix_and_private_imports() -> None:
    violations: list[str] = []
    for rel, tree, _ in _iter_parsed_sources():
        src_blk = _file_block(rel)
        for ln, mod, names in _iter_imports(tree):
            dst = _module_block(mod)
            if dst is None or dst == src_blk:
                continue
            if (rel, dst) not in LEGACY_IMPORT_ALLOWLIST and dst not in ALLOWED_BLOCK_DEPS.get(src_blk, frozenset()):
                violations.append(f"{rel}:{ln}: {src_blk} -> {mod}")
            violations.extend(
                f"{rel}:{ln}: приватный импорт {mod}.{n}"
                for n in names
                if n.startswith("_") and not (n.startswith("__") and n.endswith("__")) and (rel, mod, n) not in LEGACY_PRIVATE_IMPORT_ALLOWLIST
            )
    assert not violations, "Нарушения границ блоков:\n" + "\n".join(violations)


def test_no_forbidden_packages_or_io_in_pure_blocks() -> None:
    violations: list[str] = []
    for rel, tree, _ in _iter_parsed_sources():
        blk = _file_block(rel)
        imports = _iter_imports(tree)
        violations.extend(
            f"{rel}:{ln}: запрещённый пакет {mod}"
            for ln, mod, _ in imports
            if mod.split(".", 1)[0] in FORBIDDEN_EXTERNAL_PACKAGES
        )
        if blk in PURE_BLOCKS:
            violations.extend(
                f"{rel}:{ln}: запрещённый I/O-импорт {mod} в PURE_BLOCKS"
                for ln, mod, _ in imports
                if mod.split(".", 1)[0] in FORBIDDEN_PURE_BLOCK_IMPORTS
            )
            violations.extend(
                f"{rel}:{n.lineno}: прямой I/O вызов .{n.func.attr}() в PURE_BLOCKS"
                for n in ast.walk(tree)
                if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and n.func.attr in FORBIDDEN_PURE_BLOCK_CALLS
            )
    assert not violations, "\n".join(violations)


def test_file_loc_and_top_defs_budget() -> None:
    violations: list[str] = []
    for rel, tree, lines in _iter_parsed_sources():
        limit = BASELINE_FILE_LOC.get(rel, MAX_FILE_LOC)
        if len(lines) > limit:
            violations.append(f"{rel}: {len(lines)} строк > лимита {limit}")
        top_defs = sum(isinstance(st, _SKIP_SCOPE) for st in tree.body)
        if rel not in BASELINE_FILE_LOC and top_defs > MAX_TOP_DEFS:
            violations.append(f"{rel}: {top_defs} определений верхнего уровня > {MAX_TOP_DEFS}")
    assert not violations, "Превышен бюджет размера модуля:\n" + "\n".join(violations)


def test_function_loc_complexity_and_args_budget() -> None:
    violations: list[str] = []
    for rel, tree, _ in _iter_parsed_sources():
        for qual, fn in _iter_functions(tree):
            loc = (fn.end_lineno or fn.lineno) - fn.lineno + 1
            cc, nest, key = _mccabe(fn), _max_nesting_stmts(fn.body, 0), f"{rel}:{qual}"
            lim_loc, lim_cc, lim_nest = BASELINE_FUNC_METRICS.get(key, (MAX_FUNC_LOC, MAX_MCCABE, MAX_NESTING))
            if loc > lim_loc or cc > lim_cc or nest > lim_nest:
                violations.append(f"{key}: LOC={loc}/{lim_loc}, McCabe={cc}/{lim_cc}, nest={nest}/{lim_nest}")
            if key not in BASELINE_FUNC_METRICS and _count_args(fn) > MAX_ARGS:
                violations.append(f"{key}: {_count_args(fn)} аргументов > {MAX_ARGS}")
    assert not violations, "Превышен бюджет функции:\n" + "\n".join(violations)


def _file_clone_hashes(tree: ast.AST, norm: _CloneNorm) -> list[tuple[str, int]]:
    out: list[tuple[str, int]] = []
    for node in ast.walk(tree):
        for attr in ("body", "orelse", "finalbody"):
            stmts = getattr(node, attr, None)
            if not (isinstance(stmts, list) and len(stmts) >= MIN_CLONE_STMTS):
                continue
            dumped = [(s.lineno, s.end_lineno or s.lineno, ast.dump(norm.visit(s), include_attributes=False)) for s in stmts]
            for i in range(len(dumped) - MIN_CLONE_STMTS + 1):
                win = dumped[i : i + MIN_CLONE_STMTS]
                if win[-1][1] - win[0][0] + 1 >= MIN_CLONE_SPAN_LINES:
                    out.append((hashlib.sha256("\n".join(w[2] for w in win).encode("utf-8")).hexdigest()[:16], win[0][0]))
    return out


def test_no_copy_paste_clones() -> None:
    norm, seen = _CloneNorm(), {}
    for rel, tree, _ in _iter_parsed_sources():
        for digest, lineno in _file_clone_hashes(tree, norm):
            seen.setdefault(digest, []).append(f"{rel}:{lineno}")
    clones = [f"[{h}] {', '.join(locs)}" for h, locs in seen.items() if len(locs) > 1 and h not in BASELINE_CLONE_HASHES]
    assert not clones, "Обнаружена AST-копипаста (>=8 операторов и >=18 строк):\n" + "\n".join(clones)


def test_no_magic_numbers_and_baked_tuples() -> None:
    violations: list[str] = []
    for rel, tree, _ in _iter_parsed_sources():
        magic: list[tuple[int, float | int]] = []
        for _, fn in _iter_functions(tree):
            for st in fn.body:
                _scan_magic(st, magic)
        base = BASELINE_MAGIC_FILES.get(rel, 0)
        if len(magic) > base:
            violations.append(f"{rel}: магия {len(magic)} > {base} ({', '.join(f'L{ln}:{v}' for ln, v in magic[:5])})")
        violations.extend(
            f"{rel}:{n.lineno}: кортеж/список из {len(n.elts)} чисел (вынести в JSON)"
            for n in ast.walk(tree)
            if isinstance(n, (ast.Tuple, ast.List)) and len(n.elts) >= MAX_BAKED_NUM_TUPLE and all(isinstance(e, ast.Constant) and _is_num(e.value) for e in n.elts)
        )
    assert not violations, "Нарушения работы с числами:\n" + "\n".join(violations)


def _check_params_class(cls: ast.ClassDef, rel: str, lines: list[str]) -> list[str]:
    errs: list[str] = []
    use_flags = 0
    for fld in cls.body:
        if not (isinstance(fld, ast.AnnAssign) and isinstance(fld.target, ast.Name)):
            continue
        use_flags += int(fld.target.id.startswith("use_"))
        if REQUIRE_PROVENANCE_TAGS and fld.value is not None and _has_num_in(fld.value) and not _has_provenance_tag(lines, fld.lineno):
            errs.append(f"{rel}:{fld.lineno}: {cls.name}.{fld.target.id} без тега происхождения")
    if use_flags > MAX_PARAMS_USE_FLAGS:
        errs.append(f"{rel}:{cls.lineno}: {cls.name} имеет {use_flags} use_*-флагов > {MAX_PARAMS_USE_FLAGS}")
    return errs


def test_provenance_tags_and_params_flag_budget() -> None:
    violations: list[str] = []
    for rel, tree, lines in _iter_parsed_sources():
        for st in tree.body:
            if isinstance(st, ast.ClassDef) and st.name.endswith("Params"):
                violations.extend(_check_params_class(st, rel, lines))
            elif REQUIRE_PROVENANCE_TAGS and isinstance(st, (ast.Assign, ast.AnnAssign)) and _has_num_in(st):
                tgt = st.targets[0] if isinstance(st, ast.Assign) else st.target
                if isinstance(tgt, ast.Name) and re.fullmatch(r"[A-Z][A-Z0-9_]*", tgt.id) and not _has_provenance_tag(lines, st.lineno):
                    violations.append(f"{rel}:{st.lineno}: константа {tgt.id} без тега происхождения")
    assert not violations, "\n".join(violations)


def test_no_causal_leaks_in_causal_blocks() -> None:
    bad_kws = {("center", True), ("mode", "same"), ("limit_area", "inside"), ("method", "bfill"), ("method", "backfill")}
    violations: list[str] = []
    for rel, tree, _ in _iter_parsed_sources():
        if _file_block(rel) not in CAUSAL_BLOCKS:
            continue
        for n in ast.walk(tree):
            if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and n.func.attr in {"bfill", "backfill"}:
                violations.append(f"{rel}:{n.lineno}: запрещён .{n.func.attr}() в причинном блоке")
            elif isinstance(n, ast.keyword) and isinstance(n.value, ast.Constant) and (n.arg, n.value.value) in bad_kws:
                violations.append(f"{rel}:{n.lineno}: некаузальный аргумент {n.arg}={n.value.value!r}")
    assert not violations, "\n".join(violations)


def test_reports_isolated_from_src() -> None:
    if not REPORTS_ROOT.exists():
        return
    violations = [
        f"reports/{p.name}:{ln}: запрещённый импорт {mod}"
        for p in sorted(REPORTS_ROOT.glob("*.py"))
        for ln, mod, _ in _iter_imports(ast.parse(p.read_text(encoding="utf-8"), filename=str(p)))
        if mod.split(".", 1)[0] in REPORTS_FORBIDDEN_IMPORTS
    ]
    assert not violations, "\n".join(violations)

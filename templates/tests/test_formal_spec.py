"""Офлайн-страж формального ядра Lean 4: lock Spec/, air-gap, анти-читинг, сборка и аксиомы."""

from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import subprocess
from pathlib import Path

import pytest

# === КОНФИГУРАЦИЯ ПРОЕКТА ===
REQUIRE_LEAN = False  # Включить True, когда каталог formal/ развёрнут в проекте
REQUIRE_OFFLINE_LAKEFILE = True  # Запретить сетевые URL в lakefile.toml / lakefile.lean
PKG_LEAN_NAME = "AppSpec"
ROOT_DIR = Path(__file__).resolve().parents[1]
FORMAL_ROOT = ROOT_DIR / "formal"
SPEC_DIR = FORMAL_ROOT / PKG_LEAN_NAME / "Spec"
MODELS_DIR = FORMAL_ROOT / PKG_LEAN_NAME / "Models"
LOCK_FILE = FORMAL_ROOT / "spec.lock.json"
VERIFY_AXIOMS_FILE = FORMAL_ROOT / "VerifyAxioms.lean"

ALLOWED_AXIOMS: frozenset[str] = frozenset({"propext", "Classical.choice", "Quot.sound"})
_BANNED_GENERAL_RE = re.compile(r"\b(sorry|admit|native_decide|unsafe)\b")
_BANNED_SPEC_RE = re.compile(r"\bpartial\b")
_BANNED_MODELS_RE = re.compile(r"\b(axiom|implemented_by|extern)\b")
_REMOTE_URL_RE = re.compile(r"(https?://|git@)")


def _find_lake() -> str | None:
    lake = shutil.which("lake")
    if lake is not None:
        return lake
    elan_home = os.environ.get("ELAN_HOME")
    candidates: list[Path] = []
    if elan_home:
        candidates.append(Path(elan_home) / "bin" / "lake")
    candidates.append(Path.home() / ".elan" / "bin" / "lake")
    candidates.append(Path("/opt/lean4/bin/lake"))
    for cand in candidates:
        if cand.is_file() and os.access(cand, os.X_OK):
            return str(cand)
    return None


def _strip_lean_comments(src: str) -> str:
    """Удалить `--`, вложенные `/- ... -/` комментарии и строковые литералы для анти-читинга."""
    out: list[str] = []
    i = 0
    n = len(src)
    block_depth = 0
    while i < n:
        ch2 = src[i : i + 2]
        if block_depth > 0:
            if ch2 == "/-":
                block_depth += 1
                i += 2
            elif ch2 == "-/":
                block_depth -= 1
                i += 2
            else:
                if src[i] == "\n":
                    out.append("\n")
                i += 1
            continue
        if ch2 == "/-":
            block_depth = 1
            i += 2
        elif ch2 == "--":
            while i < n and src[i] != "\n":
                i += 1
        elif src[i] == '"':
            i += 1
            while i < n and src[i] != '"':
                if src[i] == "\\":
                    i += 2
                else:
                    i += 1
            i += 1
        else:
            out.append(src[i])
            i += 1
    return "".join(out)


def _require_formal_dir() -> None:
    if FORMAL_ROOT.exists():
        return
    if REQUIRE_LEAN:
        pytest.fail(f"Отсутствует {FORMAL_ROOT}, хотя REQUIRE_LEAN=True")
    pytest.skip("formal/ ещё не развёрнут (REQUIRE_LEAN=False)")


def test_lakefile_is_offline_safe() -> None:
    _require_formal_dir()
    if not REQUIRE_OFFLINE_LAKEFILE:
        return
    violations: list[str] = []
    lake_toml = FORMAL_ROOT / "lakefile.toml"
    if lake_toml.is_file():
        for idx, line in enumerate(lake_toml.read_text(encoding="utf-8").splitlines(), start=1):
            code = line.split("#", 1)[0]
            if _REMOTE_URL_RE.search(code):
                violations.append(f"formal/lakefile.toml:{idx}: запрещён сетевой URL в закрытом контуре")
    lake_lean = FORMAL_ROOT / "lakefile.lean"
    if lake_lean.is_file():
        for idx, line in enumerate(lake_lean.read_text(encoding="utf-8").splitlines(), start=1):
            code = line.split("--", 1)[0]
            if _REMOTE_URL_RE.search(code):
                violations.append(f"formal/lakefile.lean:{idx}: запрещён сетевой URL в закрытом контуре")
    assert not violations, "Нарушен офлайн-режим Lake:\n" + "\n".join(violations)


def test_spec_lock_hashes() -> None:
    _require_formal_dir()
    if not SPEC_DIR.exists():
        if REQUIRE_LEAN:
            pytest.fail(f"Отсутствует замороженный каталог {SPEC_DIR}")
        pytest.skip("Spec/ отсутствует")
    assert LOCK_FILE.is_file(), f"Отсутствует lock-файл спецификации {LOCK_FILE}"
    expected = json.loads(LOCK_FILE.read_text(encoding="utf-8"))
    actual = {
        p.relative_to(SPEC_DIR).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
        for p in sorted(SPEC_DIR.rglob("*.lean"))
    }
    assert actual == expected, (
        "Нарушен SHA-256 lock замороженной спецификации Spec/! "
        "Изменение Spec/ запрещено без утверждённого ADR и обновления spec.lock.json."
    )


def test_no_sorry_or_banned_lean_tokens() -> None:
    _require_formal_dir()
    violations: list[str] = []
    for path in sorted(FORMAL_ROOT.rglob("*.lean")):
        if ".lake" in path.parts:
            continue
        clean = _strip_lean_comments(path.read_text(encoding="utf-8"))
        for idx, line in enumerate(clean.splitlines(), start=1):
            m = _BANNED_GENERAL_RE.search(line)
            if m:
                violations.append(f"{path.relative_to(ROOT_DIR)}:{idx}: запрещённый токен {m.group(1)!r}")
            if SPEC_DIR in path.parents:
                m_spec = _BANNED_SPEC_RE.search(line)
                if m_spec:
                    violations.append(f"{path.relative_to(ROOT_DIR)}:{idx}: запрещён 'partial' в Spec/")
            if MODELS_DIR in path.parents:
                m_mod = _BANNED_MODELS_RE.search(line)
                if m_mod:
                    violations.append(f"{path.relative_to(ROOT_DIR)}:{idx}: запрещён {m_mod.group(1)!r} в Models/")
    assert not violations, "Нарушен анти-читинг Lean 4:\n" + "\n".join(violations)


def test_lake_build_and_verify_axioms() -> None:
    _require_formal_dir()
    lake = _find_lake()
    if lake is None:
        if REQUIRE_LEAN:
            pytest.fail("Команда 'lake' не найдена в PATH, $ELAN_HOME/bin, ~/.elan/bin или /opt/lean4/bin при REQUIRE_LEAN=True")
        pytest.skip("Тулчейн Lean/lake не установлен в окружении")

    subprocess.run([lake, "build"], cwd=FORMAL_ROOT, check=True, capture_output=True, text=True)
    if not VERIFY_AXIOMS_FILE.is_file():
        return
    res = subprocess.run(
        [lake, "env", "lean", VERIFY_AXIOMS_FILE.name],
        cwd=FORMAL_ROOT,
        check=True,
        capture_output=True,
        text=True,
    )
    checked_count = 0
    bad_axioms: list[str] = []
    for line in (res.stdout + "\n" + res.stderr).splitlines():
        if "depends on axioms:" in line:
            checked_count += 1
            rhs = line.split("depends on axioms:", 1)[1].strip().strip("[]")
            used = {tok.strip() for tok in rhs.split(",") if tok.strip()}
            disallowed = sorted(used - ALLOWED_AXIOMS)
            if disallowed:
                bad_axioms.append(f"{line.strip()} -> недопустимые: {disallowed}")
        elif "does not depend on any axioms" in line:
            checked_count += 1
    assert checked_count > 0, "VerifyAxioms.lean не проверил ни одной теоремы (#print axioms)"
    assert not bad_axioms, "Обнаружены неразрешённые аксиомы Lean:\n" + "\n".join(bad_axioms)

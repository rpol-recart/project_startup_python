"""Проверка гигиены знаний: бюджеты L0/L1, покрытие блоков, живые ссылки и скиллы."""

from __future__ import annotations

import re
from pathlib import Path

# === КОНФИГУРАЦИЯ ПРОЕКТА ===
PACKAGE_NAME = "<pkg>"
ROOT_DIR = Path(__file__).resolve().parents[1]
SRC_ROOT = ROOT_DIR / "src" / PACKAGE_NAME
DOCS_ROOT = ROOT_DIR / "docs"
BLOCKS_DOCS_ROOT = DOCS_ROOT / "blocks"
SKILLS_ROOT = ROOT_DIR / ".agents" / "skills"

MAX_AGENTS_BYTES = 4096
MAX_CARD_BYTES = 3072
MAX_STATUS_BYTES = 3072

_FENCED_RE = re.compile(r"```.*?```", re.DOTALL)
_LINK_RE = re.compile(r"\[[^\]]+\]\(([^)]+)\)")


def test_agents_md_size_budget() -> None:
    agents = ROOT_DIR / "AGENTS.md"
    assert agents.is_file(), "Отсутствует корневой AGENTS.md"
    size = agents.stat().st_size
    assert size <= MAX_AGENTS_BYTES, f"AGENTS.md слишком велик: {size} байт > {MAX_AGENTS_BYTES} (L0 бюджет)"


def test_every_block_has_card_and_status_within_budget() -> None:
    if not SRC_ROOT.exists():
        return
    block_dirs = sorted(
        p.name for p in SRC_ROOT.iterdir() if p.is_dir() and not p.name.startswith(("__", "."))
    )
    violations: list[str] = []
    for block in block_dirs:
        bdir = BLOCKS_DOCS_ROOT / block
        card = bdir / "CARD.md"
        status = bdir / "STATUS.md"
        if not card.is_file():
            violations.append(f"У блока {block!r} отсутствует {card.relative_to(ROOT_DIR)}")
        elif card.stat().st_size > MAX_CARD_BYTES:
            violations.append(f"{card.relative_to(ROOT_DIR)}: {card.stat().st_size} > {MAX_CARD_BYTES} байт")
        if not status.is_file():
            violations.append(f"У блока {block!r} отсутствует {status.relative_to(ROOT_DIR)}")
        elif status.stat().st_size > MAX_STATUS_BYTES:
            violations.append(f"{status.relative_to(ROOT_DIR)}: {status.stat().st_size} > {MAX_STATUS_BYTES} байт")
    assert not violations, "Нарушения знаний блоков:\n" + "\n".join(violations)


def test_no_broken_relative_links_in_docs() -> None:
    md_files: list[Path] = []
    agents = ROOT_DIR / "AGENTS.md"
    if agents.is_file():
        md_files.append(agents)
    if DOCS_ROOT.exists():
        md_files.extend(sorted(DOCS_ROOT.rglob("*.md")))
    if SKILLS_ROOT.exists():
        md_files.extend(sorted(SKILLS_ROOT.rglob("*.md")))

    broken: list[str] = []
    for md in md_files:
        text = _FENCED_RE.sub("", md.read_text(encoding="utf-8"))
        for raw_target in _LINK_RE.findall(text):
            target = raw_target.strip().split()[0]
            if not target or target.startswith(("#", "http://", "https://", "mailto:", "file://")):
                continue
            rel_path = target.split("#", 1)[0]
            if not rel_path:
                continue
            resolved = (md.parent / rel_path).resolve()
            if not resolved.exists():
                broken.append(f"{md.relative_to(ROOT_DIR)} -> {raw_target}")
    assert not broken, "Битые относительные ссылки в документации и скиллах:\n" + "\n".join(broken)


def test_skills_have_valid_frontmatter() -> None:
    if not SKILLS_ROOT.exists():
        return
    violations: list[str] = []
    for skill_md in sorted(SKILLS_ROOT.glob("*/SKILL.md")):
        text = skill_md.read_text(encoding="utf-8")
        if not text.startswith("---\n"):
            violations.append(f"{skill_md.relative_to(ROOT_DIR)}: нет YAML frontmatter")
            continue
        parts = text.split("\n---\n", 1)
        if len(parts) < 2:
            violations.append(f"{skill_md.relative_to(ROOT_DIR)}: незакрытый YAML frontmatter")
            continue
        fm = parts[0]
        if not re.search(r"(?m)^name:\s*\S+", fm):
            violations.append(f"{skill_md.relative_to(ROOT_DIR)}: нет поля name")
        if not re.search(r"(?m)^description:\s*\S+", fm):
            violations.append(f"{skill_md.relative_to(ROOT_DIR)}: нет поля description")
    assert not violations, "Невалидные скиллы:\n" + "\n".join(violations)

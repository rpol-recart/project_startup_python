---
name: python-project-bootstrap
description: >-
  Bootstrap a new disciplined Python repository (or retrofit an existing Python codebase
  with ratchets) with an AI-agent constitution, DAG modular architecture, stdlib AST guards,
  clone/magic-number checks, knowledge hygiene tests, and an optional air-gapped pure Lean 4
  formal core with the lean4-offline skill for weak local models.
  Use when starting a new Python project from scratch or setting up strict architectural guardrails.
---

# Старт нового Python-проекта (`python-project-bootstrap`)

Процедура развёртывания каркаса **Python-репозитория (Python 3.11+)** с **Дня 0**, защищающая код от раздувания, копипасты, god-модулей, магических чисел, смешения I/O с ядром и дрейфа спецификации.

> Нормативная база комплекта:
> - Конституция: [CONSTITUTION.md](../../CONSTITUTION.md)
> - Архитектура и Python-архетипы: [architecture_rules.md](../../guides/architecture_rules.md)
> - Лимиты кода, клоны и храповики: [anti_bloat_and_guards.md](../../guides/anti_bloat_and_guards.md)
> - Правила Lean 4: [lean4_governance.md](../../guides/lean4_governance.md)
> - Руководство Lean 4 для закрытого контура: [lean4_offline_playbook.md](../../guides/lean4_offline_playbook.md)
> - Установка Lean 4 через Sonatype Nexus: [lean4_install_nexus.md](../../guides/lean4_install_nexus.md)

---

## Шаг 0. Сбор параметров проекта (до создания файлов)
Уточни у пользователя или из постановки задачи 6 параметров (если чего-то не хватает — спроси, а не угадывай):
1. **Архетип Python-проекта** (`backend/API` | `fintech/protocol` | `data/ML/R&D` | `engineering/physics` | `CLI/library`), `package_name` (`src/<package_name>/`) и целевая версия Python (`>=3.11`).
2. **Список блоков L1:** какие блоки — чистое ядро (`PURE_BLOCKS`), а какие — I/O-адаптеры (`storage/`, `clients/`, `datasets/`, `ingest/`).
3. **Требования домена:** нужна ли строгая причинность временных рядов (`CAUSAL_BLOCKS`), есть ли кастомные теги происхождения сверх 6 базовых.
4. **Режим экспериментов и данных:** нужен ли карантин `experiments/` и (для Data/ML) 3-слойное разделение `dev / holdout / lockbox`.
5. **Точка входа:** `cli/`, `api/` или только библиотека.
6. **Формальное ядро Lean 4 (`formal/`):** `не нужно` | `чистый Lean 4 (закрытый контур, без Mathlib — по умолчанию)` | `Lean 4 + локальный vendored Mathlib`.

---

## Шаг 1. Инициализация `git` и каркаса Python-каталогов
1. Скопируй [templates/pyproject.toml](../../templates/pyproject.toml) и [templates/.gitignore](../../templates/.gitignore) в корень проекта; замени `<pkg>` на `package_name` и при необходимости скорректируй `requires-python`.
2. Создай структуру под выбранный архетип (за основу `core/` возьми файлы из [templates/src/pkg/](../../templates/src/pkg/__init__.py)):
```text
src/<package_name>/
  __init__.py          # только __version__, без реэкспорта подмодулей
  core/                # __init__.py, constants.py, contracts.py
  <pure_block>/        # чистая доменная/алгоритмическая логика (Functional Core)
  <io_block>/          # БД, внешние API, файлы, subprocess (Imperative Shell)
  cli/ (или api/)      # тонкие точки входа (<= 150 строк/файл рекомендуется)
experiments/           # (опц.) карантин прототипов/гипотез (не импортируется из src/)
reports/               # (опц.) отчёты и графики только из outputs/
tests/
  fixtures/<block>/
  golden/
docs/
  adr/
  blocks/<block>/
  contracts/
  domain/
  facts/
.agents/skills/
```
3. Если в репозитории ещё нет `.git`, выполни `git init`. Проверь, что `.gitignore` игнорирует `outputs/`, `.venv/`, `__pycache__/`, `formal/.lake/`, но НЕ игнорирует `tests/golden/`, `docs/facts/` и `formal/spec.lock.json`.

---

## Шаг 2. Конституция, L0/L1-документация и решения
1. Скопируй [CONSTITUTION.md](../../CONSTITUTION.md) в корень проекта.
2. Из [templates/AGENTS.md](../../templates/AGENTS.md) создай корневой `AGENTS.md`: заполни команды тестов/окружения, карту блоков и нерушимые правила. **Размер строго `<= 4096` байт.**
3. Создай `docs/PROJECT.md` (1–2 стр.: цель, карта блоков, таблица статусов) и `docs/architecture.md` (схема L0–L3 и матрица `ALLOWED_BLOCK_DEPS`).
4. Создай `docs/adr/0001-initial-architecture.md` по [templates/docs/ADR_TEMPLATE.md](../../templates/docs/ADR_TEMPLATE.md) (зафиксируй границы блоков, DAG, разделение I/O и чистых блоков, правила контрактов).
5. Для **каждого** блока в `src/<package_name>/` (включая `core` и `cli`/`api`) создай `docs/blocks/<блок>/`:
   - `CARD.md` по [templates/docs/CARD.md](../../templates/docs/CARD.md) (`<= 3072` байт);
   - `STATUS.md` по [templates/docs/STATUS.md](../../templates/docs/STATUS.md) (`<= 3072` байт);
   - `JOURNAL.md` по [templates/docs/JOURNAL.md](../../templates/docs/JOURNAL.md).

---

## Шаг 3. Активация автоматических AST- и Doc-гвардов
1. Скопируй [templates/tests/test_architecture.py](../../templates/tests/test_architecture.py) в `tests/test_architecture.py`:
   - заполни `# === КОНФИГУРАЦИЯ ПРОЕКТА ===`: `PACKAGE_NAME`, `ALLOWED_BLOCK_DEPS`, `PURE_BLOCKS`, `CAUSAL_BLOCKS`, `FORBIDDEN_EXTERNAL_PACKAGES`, `FORBIDDEN_PURE_BLOCK_IMPORTS`, `REQUIRE_PROVENANCE_TAGS` (при необходимости расширь `PROVENANCE_TAGS` под домен);
   - **новый проект:** оставь словари `BASELINE_*` пустыми (`{}` / `frozenset()`);
   - **legacy-проект:** разово сними текущие превышения в `BASELINE_*` (храповик только на сжатие).
2. Скопируй [templates/tests/test_docs.py](../../templates/tests/test_docs.py) в `tests/test_docs.py` и укажи `PACKAGE_NAME`.

---

## Шаг 4. Контракты и (по архетипу) R&D-контур
1. Определи в `src/<package_name>/core/contracts.py` схемы межблочных контрактов (`@dataclass(frozen=True, slots=True)` / `TypedDict`) и их описания в `docs/contracts/contracts.md`.
2. Если выбран архетип `data/ML/R&D`: зафиксируй 3-слойное разбиение `dev / holdout / lockbox` (скрытый `lockbox` недоступен агентам-исследователям), помести черновые прогоны в `experiments/` и применяй паттерн `prepare → step → run → pack` ([architecture_rules.md §3](../../guides/architecture_rules.md)).

---

## Шаг 5. Офлайн-ядро Lean 4 (если выбрано на Шаге 0)
1. Скопируй каталог [templates/formal/](../../templates/formal/README.md) целиком в `formal/`. При необходимости переименуй `AppSpec` под имя проекта в `lakefile.toml`, `AppSpec.lean`, `VerifyAxioms.lean`, `Export.lean` и каталоге `formal/<Pkg>/`.
2. Выстави в `formal/lean-toolchain` **точную** строку установленной версии из `elan toolchain list` (например, `leanprover/lean4:v4.37.1`) и пересчитай `formal/spec.lock.json` по команде из `formal/README.md`. Если тулчейн Lean 4 ещё не установлен в закрытом контуре, установи его через корпоративный Nexus по [lean4_install_nexus.md](../../guides/lean4_install_nexus.md).
3. Скопируй [templates/tests/test_formal_spec.py](../../templates/tests/test_formal_spec.py) в `tests/test_formal_spec.py`, включи `REQUIRE_LEAN = True`, `REQUIRE_OFFLINE_LAKEFILE = True` и настрой `PKG_LEAN_NAME`.
4. **Обязательно скопируй папку [skills/lean4-offline/](../lean4-offline/SKILL.md) целиком (вместе с `references/`) в `<repo>/.agents/skills/lean4-offline/`** — чтобы слабые модели в закрытом контуре имели локальный доступ ко всей документации Lean 4 внутри самого репозитория.
5. Убедись, что `CARD.md` верифицированных блоков ссылаются на свой `formal/<Pkg>/Spec/<Block>.lean` и на `.agents/skills/lean4-offline/SKILL.md`.

---

## Шаг 6. Проверка готовности (Gate Дня 0)
1. Запусти полную проверку:
   ```bash
   .venv/bin/pytest -v
   ```
   Ожидаемый результат: все проверки `test_architecture.py`, `test_docs.py` (и `test_formal_spec.py`, если включён Lean) **зелёные**, `0 failed / 0 skipped`.
2. Убедись, что размеры `AGENTS.md <= 4096` байт и всех `CARD.md`/`STATUS.md <= 3072` байт.
3. Сделай первый коммит (`chore: day-0 disciplined python project bootstrap`) **до** написания доменной логики.

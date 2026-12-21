# Правила Python-проекта `<PROJECT_NAME>` (L0)

Полные принципы: [CONSTITUTION.md](CONSTITUTION.md). Размер файла `<= 4 КБ`.

## 1. Окружение и базовые ограничения
- **Стек:** Python `>=3.11`, `src/<pkg>/`, тесты `.venv/bin/pytest -v`, стиль `ruff check`. Зависимости контролирует `tests/test_architecture.py`.
- **I/O и данные:** `<часовой пояс/валюта; БД, сеть и subprocess только в I/O-блоках, не в PURE_BLOCKS>`.
- **Канон:** не меняй `src/<pkg>/core/`, `core/contracts.py` и `formal/*/Spec/` без ADR и одобрения человека.

## 2. Анти-разрастание и код-стандарты
- Лимиты (`350 / 70` строк, McCabe `<= 12`, nesting `<= 4`, args `<= 6`), AST-клоны, магию и теги происхождения проверяет `tests/test_architecture.py`.
- Числовые параметры выноси в `core/constants.py` или `*Params` с тегом `[СТАНДАРТ | ДОМЕН | КОНТРАКТ | КАЛИБРОВКА | ЭВРИСТИКА | ЧИСЛЕННЫЙ]`.
- Разделяй чистое ядро и I/O (`prepare → step → run → pack` для stateful-логики).
- Прототипы и черновые гипотезы — только в `experiments/`; проигравшие ветки удаляются.
- **Запрещено:** ослаблять тесты, накручивать `BASELINE_*`, писать `sorry`/`admit`/`axiom`/`native_decide` или добавлять сетевые URL в `formal/lakefile.toml`.

## 3. Карта чтения (L1 → L2)
- В начале задачи в блоке `<block>` читай только `docs/blocks/<block>/CARD.md` и `STATUS.md`.
- Для задач с Lean 4 (офлайн, без Mathlib) открывай [.agents/skills/lean4-offline/SKILL.md](.agents/skills/lean4-offline/SKILL.md) и ровно 1 файл из `references/`.
- Обзор: [docs/PROJECT.md](docs/PROJECT.md) · DAG: [docs/architecture.md](docs/architecture.md) · Контракты: [docs/contracts/contracts.md](docs/contracts/contracts.md) · Решения: `docs/adr/`.

## 4. Ритуал закрытия сессии (одним коммитом)
1. `.venv/bin/pytest -v` (и `ruff check`) — строго `0 failed`.
2. Запись сверху в `docs/blocks/<block>/JOURNAL.md` (неудачи с `❌`).
3. Обнови `docs/blocks/<block>/STATUS.md` (`<= 3 КБ`).
4. Новое решение → `docs/adr/NNNN-*.md`; особенность данных → `docs/facts/`.
5. Закоммить код и знания вместе.

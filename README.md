# Project Startup Python — стартовый комплект дисциплинированного Python-проекта с AI-агентами

Специализированный набор правил, руководств, скиллов и автоматических тестовых «замков» (stdlib AST-гвардов, проверок гигиены знаний и изолированного офлайн-ядра Lean 4), рассчитанный **исключительно на Python-проекты** (Python 3.11+, `src/`-layout, `pyproject.toml`, `.venv/bin/pytest`, `ruff`). В комплект встроен скилл и модульная документация по **Lean 4 для слабых локальных моделей в закрытом контуре** (без интернета и без Mathlib).

---

## Карта комплекта

| Путь | Назначение |
|---|---|
| [CONSTITUTION.md](CONSTITUTION.md) | Неизменяемая Конституция Python-проекта: единый источник истины, 6 тегов происхождения чисел, зоны доступа, анти-читинг (включая офлайн-правила Lean 4), ритуал закрытия сессии |
| [guides/architecture_rules.md](guides/architecture_rules.md) | Слои (`L0..L3`) и Python-архетипы, однонаправленный DAG, контракты (`dataclass`/`TypedDict`), `Functional Core / Imperative Shell`, `Code vs Data`, память `L0–L3` |
| [guides/anti_bloat_and_guards.md](guides/anti_bloat_and_guards.md) | 4 перекоса LLM-агентов, бюджеты Дня 0 (`350 / 70 / 12`), храповик (`ratchet`) для legacy-кода, AST-клоны и Python-матрица инструментов (`ruff`, `ast`, `pytest`, Lean 4) |
| [guides/lean4_governance.md](guides/lean4_governance.md) | Границы применимости Lean 4 для Python-доменов (Зоны A/B/C, чистый Lean 4 в закрытом контуре), 5 замков дисциплины, `Spec-first` и `Promotion Gate` |
| [guides/lean4_offline_playbook.md](guides/lean4_offline_playbook.md) | Инженерное руководство по работе слабых локальных моделей (7B–32B) с Lean 4 без интернета: причины сбоев, офлайн-принципы, чек-лист закрытого контура |
| [guides/lean4_install_nexus.md](guides/lean4_install_nexus.md) | Пошаговая установка Lean 4 (с `elan` и standalone/Docker) и публикация архивов через корпоративный Sonatype Nexus (Raw Hosted/Proxy) |
| [skills/python-project-bootstrap/SKILL.md](skills/python-project-bootstrap/SKILL.md) | Скилл пошагового развёртывания нового Python-проекта с Дня 0 (включая установку `lean4-offline` в репозиторий) |
| [skills/lean4-offline/SKILL.md](skills/lean4-offline/SKILL.md) | Компактный скилл для слабых локальных моделей: работа с чистым Lean 4 без Mathlib и интернета (7 микро-шагов + мини-шпаргалка) |
| [skills/lean4-offline/references/00_index.md](skills/lean4-offline/references/00_index.md) | Маршрутизатор справочников `lean4-offline` и preflight-чек-лист закрытого контура |
| [skills/lean4-offline/references/01_syntax_and_traps.md](skills/lean4-offline/references/01_syntax_and_traps.md) | Минимальный чистый синтаксис Lean 4 и таблица ловушек (Lean 3 / Mathlib → чистый Lean 4) |
| [skills/lean4-offline/references/02_tactics_pure_lean4.md](skills/lean4-offline/references/02_tactics_pure_lean4.md) | Дерево выбора тактик чистого Lean 4 и 6 ключевых приёмов (`dsimp only` перед `omega`, `Int`, Bool-отражение, `decide`) |
| [skills/lean4-offline/references/03_domain_patterns.md](skills/lean4-offline/references/03_domain_patterns.md) | 5 компилируемых доменных шаблонов (`ValidConfig`, FSM, Ledger, RBAC, Mealy-фильтр на `Int`) |
| [skills/lean4-offline/references/04_error_decoder.md](skills/lean4-offline/references/04_error_decoder.md) | Декодер топ-15 реальных ошибок компилятора Lean 4 и микро-цикл отладки без `sorry` |
| [skills/lean4-offline/references/05_python_bridge_and_airgap.md](skills/lean4-offline/references/05_python_bridge_and_airgap.md) | Мост Lean 4 ↔ Python (`Export.lean`, Differential Oracle, Action Gateway, `ctypes`) и перенос тулчейна в закрытый контур |
| [templates/AGENTS.md](templates/AGENTS.md) | Шаблон корневого `AGENTS.md` (уровень L0, строго `≤ 4 КБ`) |
| [templates/pyproject.toml](templates/pyproject.toml) | Минимальный PEP 621 шаблон Python `>=3.11` (`src/`-layout, `pytest` с `pythonpath = ["src"]`, `ruff`) |
| [templates/.gitignore](templates/.gitignore) | Шаблон `.gitignore` для Python + `formal/.lake/` (не скрывает `tests/golden/`, `docs/facts/`, `formal/spec.lock.json`) |
| [templates/src/pkg/\_\_init\_\_.py](templates/src/pkg/__init__.py) | Корневой модуль пакета (только `__version__`, без реэкспорта подмодулей) |
| [templates/src/pkg/core/constants.py](templates/src/pkg/core/constants.py) | Шаблон именованных констант с тегами происхождения |
| [templates/src/pkg/core/contracts.py](templates/src/pkg/core/contracts.py) | Шаблон контрактов и `*Params` на `@dataclass(frozen=True, slots=True)` |
| [templates/docs/CARD.md](templates/docs/CARD.md) | Шаблон карточки блока (`≤ 3 КБ`) |
| [templates/docs/STATUS.md](templates/docs/STATUS.md) | Шаблон состояния блока (`≤ 3 КБ`) |
| [templates/docs/JOURNAL.md](templates/docs/JOURNAL.md) | Шаблон журнала экспериментов и задач (`✅` и `❌`) |
| [templates/docs/ADR_TEMPLATE.md](templates/docs/ADR_TEMPLATE.md) | Шаблон архитектурного решения (ADR) |
| [templates/formal/README.md](templates/formal/README.md) | Готовый офлайн-каркас `formal/` для чистого Lean 4 (`lakefile.toml`, `Spec/`, `Models/`, `VerifyAxioms.lean`, `Export.lean`, `spec.lock.json`) |
| [templates/tests/test_architecture.py](templates/tests/test_architecture.py) | Python AST-страж (только stdlib): DAG, LOC/McCabe/nesting/аргументы, `match`/`try*`, AST-клоны, магия, теги, I/O-импорты и храповики |
| [templates/tests/test_docs.py](templates/tests/test_docs.py) | Автопроверка гигиены знаний: бюджеты L0/L1, карточки блоков, живые ссылки (в `AGENTS.md`, `docs/` и `.agents/skills/`), frontmatter скиллов |
| [templates/tests/test_formal_spec.py](templates/tests/test_formal_spec.py) | Офлайн-страж Lean 4: lock-хеш `Spec/`, запрет URL в `lakefile.toml`, анти-читинг, автопоиск `~/.elan/bin/lake`, `lake build`, строгая проверка `#print axioms` |

---

## Два сценария использования

### 1. Новый Python-проект с нуля (День 0)
1. Подключите скилл `python-project-bootstrap` (см. ниже) и попросите агента: *«Разверни каркас нового Python-проекта по скиллу `python-project-bootstrap`»*.
2. Агент уточнит архетип Python-проекта, скопирует `CONSTITUTION.md`, `pyproject.toml`, `.gitignore`, настроит `src/<pkg>/`, шаблоны `docs/`, `AGENTS.md` и активирует `test_architecture.py` + `test_docs.py`.
3. Если нужны формальные инварианты (биллинг, автоматы, права доступа, валидация конфигов, строгая причинность) — дополнительно разворачивается офлайн-каркас `formal/`, `test_formal_spec.py` и локальная копия скилла `skills/lean4-offline/` в `.agents/skills/lean4-offline/`.
4. Делается первый коммит **до написания бизнес-логики**.

### 2. Существующий Python-проект («Храповик» / Ratchet)
1. Скопируйте [templates/tests/test_architecture.py](templates/tests/test_architecture.py) и [templates/tests/test_docs.py](templates/tests/test_docs.py) в `tests/` проекта и заполните блок `# === КОНФИГУРАЦИЯ ПРОЕКТА ===`.
2. Зафиксируйте текущие превышения legacy-файлов/функций/клонов в словарях `BASELINE_*`: **расти вверх запрещено ни на строку, новые файлы и функции обязаны укладываться в жёсткие лимиты с первого дня**.
3. Постепенно сжимайте legacy-модули отдельными санитарными сессиями, каждый раз опуская потолок `BASELINE_*`.

---

## Подключение скиллов (`python-project-bootstrap` и `lean4-offline`)

- **В конкретный проект (рекомендуется для команды и закрытого контура):**
  ```bash
  mkdir -p <repo>/.agents/skills
  cp -r ~/project_startup_python/skills/python-project-bootstrap <repo>/.agents/skills/
  cp -r ~/project_startup_python/skills/lean4-offline <repo>/.agents/skills/
  ```
- **Глобально на машине (для всех проектов Antigravity):**
  ```bash
  mkdir -p ~/.gemini/config/skills
  ln -s ~/project_startup_python/skills/python-project-bootstrap ~/.gemini/config/skills/python-project-bootstrap
  ln -s ~/project_startup_python/skills/lean4-offline ~/.gemini/config/skills/lean4-offline
  ```

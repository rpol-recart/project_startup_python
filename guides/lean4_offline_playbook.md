# Lean 4 для слабых моделей в закрытом контуре — руководство инженера

Это руководство описывает, как настроить и эксплуатировать формальное ядро Lean 4 в Python-проектах, когда над задачами работают **слабые локальные LLM (7B–32B, контекст 8K–32K токенов)** без доступа к интернету и без Mathlib.

---

## 1. Почему слабые модели ломаются на Lean 4 (6 главных причин)

1. **Смешение синтаксиса Lean 3 и Lean 4.** Модели в обучающих выборках видели много кода Lean 3 (`begin ... end`, `fun x, ...`, `rw h`, `import data.nat.basic`). В Lean 4 это сразу даёт синтаксическую ошибку.
2. **Галлюцинация тактик Mathlib.** Слабые модели автоматически пишут `linarith`, `ring`, `use`, `by_contra`, `norm_num`, `push_neg`, `tauto`. В чистом Lean 4 без Mathlib этих тактик нет (в Lean 4.37.1 отсутствуют `linarith`, `ring`, `use`, `by_contra` — проверено компилятором).
3. **Монолитные доказательства на 30–60 строк.** Модель пытается закрыть всю теорему одним блоком, путает скобки/ветки, ловит `unsolved goals` и начинает вставлять `sorry`.
4. **Усечённое вычитание `Nat`.** В Lean `3 - 5 = 0 : Nat`. Попытка доказать сохранение баланса или дельт на `Nat` без гипотезы `b ≤ a` приводит к ложным целям, которые не закрывает ни одна тактика.
5. **`omega` без `dsimp only` на полях структур.** В Lean 4 тактика `omega` не редуцирует проекцию `{ alice := a - x, bob := b + x }.alice` напрямую — нужно предварительно вызвать `dsimp only`. Без этой подсказки даже сильные модели тратят несколько итераций.
6. **Попытки выйти в сеть.** Получив ошибку `unknown tactic` или отсутствие библиотеки, модель пытается дописать GitHub URL в `lakefile.toml` или запустить `lake update`.

---

## 2. Принципы офлайн-архитектуры для слабых моделей

1. **Только чистый Lean 4 (`Init` + `Std`) без Mathlib.** Все контракты, балансы, автоматы, RBAC и потоковые фильтры проектируются на `Nat`, `Int`, `Bool`, `Option`, `List`, `structure` и `inductive`.
2. **Целочисленная фиксированная точка (`Int`) вместо `Float`.** Для денег, лимитов, процентов и потоковых оценок храните масштаб (копейки, базисные пункты, `value * 1000` в `Int`). `Float` (IEEE-754) не подходит для простых алгебраических доказательств.
3. **Паттерн Bool-отражения (`Prop` + `Bool` + `iff`).** Для каждого предиката `ValidConfig (c) : Prop` рядом пишется вычислимая функция `checkConfig (c) : Bool` и теорема эквивалентности `checkConfig_iff_valid`. Так логику можно и доказать, и исполнить в `Export.lean` / Differential Oracle.
4. **Микро-леммы по 5–15 строк.** Любое доказательство длиннее 15 строк дробится на вспомогательные `private theorem` или `have h1 : ... := by ...`.
5. **Компилятор — единственный судья (исправлять только первую ошибку).** После каждой небольшой правки модель запускает `lake env lean <file>` и чинит **только первую** ошибку по [04_error_decoder.md](../skills/lean4-offline/references/04_error_decoder.md) — остальные ошибки часто исчезают каскадом.
6. **Прогрессивная загрузка документации (`L0 → L1 → L2`).** Никогда не подавайте слабой модели все справочники сразу в один промпт: сначала она читает компактный `SKILL.md` (`≤ 5 КБ`), затем открывает **ровно один** нужный файл из `references/`.

---

## 3. Подготовка закрытого контура (чек-лист инженера)

Выполняется один раз на машине сборки или при переносе образа в изолированную сеть:

- [ ] **Установить/перенести тулчейн Lean 4** (через корпоративный Sonatype Nexus по [lean4_install_nexus.md](lean4_install_nexus.md) — с `elan` в `~/.elan/toolchains/...` или standalone в `/opt/lean4/bin/`).
- [ ] **Проверить установленные версии:**
  ```bash
  export PATH="$HOME/.elan/bin:$PATH"
  elan toolchain list
  lean --version
  lake --version
  ```
- [ ] **Зафиксировать точную строку версии в `formal/lean-toolchain`** (например, `leanprover/lean4:v4.37.1`) — она должна байт-в-байт совпадать с версией из `elan toolchain list`, иначе `elan` попытается скачать недостающую версию из интернета.
- [ ] **Убедиться, что `formal/lakefile.toml` не содержит URL:** нет `http://`, `https://`, `git@`. Контролируется автоматически через `REQUIRE_OFFLINE_LAKEFILE = True` в `tests/test_formal_spec.py`.
- [ ] **Предсобрать артефакты (при необходимости переноса кэша):** на сборочной машине выполнить `lake build && lake pack formal-build.tgz`, в закрытом контуре — `lake unpack formal-build.tgz`.
- [ ] **Скопировать скилл целиком в репозиторий:**
  ```bash
  cp -r ~/project_startup_python/skills/lean4-offline <repo>/.agents/skills/lean4-offline
  ```
- [ ] **Проверить гейт на целевой машине:** `.venv/bin/pytest tests/test_formal_spec.py -v` должен пройти без `skipped` и без сетевых обращений.

---

## 4. Карта модульных справочников скилла `lean4-offline`

Единый источник истины по офлайн-документации живёт внутри самого скилла `skills/lean4-offline/`, чтобы после копирования в `.agents/skills/lean4-offline/` все относительные ссылки оставались рабочими:

| Файл | Когда открывать слабой модели |
|---|---|
| [SKILL.md](../skills/lean4-offline/SKILL.md) | Точка входа: запреты, 7 микро-шагов, 8 замен Lean 3/Mathlib |
| [00_index.md](../skills/lean4-offline/references/00_index.md) | Выбор нужного справочника и preflight-чек-лист команд |
| [01_syntax_and_traps.md](../skills/lean4-offline/references/01_syntax_and_traps.md) | Ошибки синтаксиса Lean 3 или соблазн написать тактики Mathlib |
| [02_tactics_pure_lean4.md](../skills/lean4-offline/references/02_tactics_pure_lean4.md) | Нужно выбрать тактику, побороть `omega` на структуре или `Nat` |
| [03_domain_patterns.md](../skills/lean4-offline/references/03_domain_patterns.md) | Нужен готовый шаблон (`ValidConfig`, FSM, Ledger, RBAC, Mealy) |
| [04_error_decoder.md](../skills/lean4-offline/references/04_error_decoder.md) | Компилятор выдал ошибку — нужен точный фикс за 1–2 строки |
| [05_python_bridge_and_airgap.md](../skills/lean4-offline/references/05_python_bridge_and_airgap.md) | Экспорт в Python (`Export.lean`), Differential Oracle, `lake pack` |

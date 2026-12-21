# Индекс справочников `lean4-offline` и preflight-чек-лист

Открывай **только один** справочник под текущую задачу, чтобы не переполнять контекст.

## 1. Маршрутизатор по симптомам и задачам

| Симптом / задача | Какой файл открыть |
|---|---|
| Пишешь `begin/end`, `fun x,`, `rw h`, `linarith`, `ring`, `use` | [01_syntax_and_traps.md](01_syntax_and_traps.md) |
| Не знаешь, какую тактику выбрать; `Nat`-вычитание; `Bool`-отражение; `decide` | [02_tactics_pure_lean4.md](02_tactics_pure_lean4.md) |
| Нужен готовый компилируемый пример `ValidConfig`, FSM, Ledger, RBAC, Mealy | [03_domain_patterns.md](03_domain_patterns.md) |
| Упал `lake env lean` или `lake build` — есть текст ошибки | [04_error_decoder.md](04_error_decoder.md) |
| Нужно сгенерировать Python-файл из Lean, написать Oracle-тест или перенести кэш | [05_python_bridge_and_airgap.md](05_python_bridge_and_airgap.md) |

## 2. Preflight-чек-лист закрытого контура

Перед редактированием `.lean`-файлов выполни проверки по порядку:

1. **Найди бинарник `lake` и `lean`:**
   ```bash
   which lake || ls -la "$HOME/.elan/bin/lake"
   export PATH="$HOME/.elan/bin:$PATH"
   ```
2. **Сверь версию тулчейна с `formal/lean-toolchain`:**
   ```bash
   elan toolchain list
   cat formal/lean-toolchain
   ```
   Строка в `formal/lean-toolchain` обязана точно совпадать с одной из установленных версий.
3. **Убедись, что `formal/lakefile.toml` офлайновый:**
   В файле не должно быть строк с `http://`, `https://` или `git@`.
4. **Не трогай `Spec/` и `spec.lock.json`:**
   Редактируй только `formal/<Pkg>/Models/`, `VerifyAxioms.lean` и `Export.lean` (если задача требует именно этого).

## 3. Четыре базовые команды (выполнять из `formal/`)

```bash
# 1. Быстрая проверка одного файла (главный цикл отладки)
lake env lean AppSpec/Models/CoreModel.lean

# 2. Полная сборка пакета
lake build

# 3. Проверка аксиом (только propext, Classical.choice, Quot.sound)
lake env lean VerifyAxioms.lean

# 4. Экспорт констант в Python (записывает _spec_generated.py)
lake exe export-spec ../src/<pkg>/core/_spec_generated.py
```

Затем вернись в корень репозитория и запусти `.venv/bin/pytest -v`.

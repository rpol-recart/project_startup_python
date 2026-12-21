---
name: lean4-offline
description: >-
  Guide weak or local LLMs to write, prove, debug, and export pure Lean 4 specifications
  and models in air-gapped Python projects (no internet, no Mathlib), using micro-lemmas,
  compiler-driven iteration, and strict anti-cheating guards.
---

# Lean 4 в закрытом контуре (`lean4-offline`)

Этот скилл предназначен для **слабых локальных моделей** в Python-проектах **без интернета и без Mathlib**. Используй **только чистый Lean 4 (`Init` + `Std`)**.

## Жёсткие запреты (нарушать нельзя)
1. **Нет интернету:** запрещено запускать `lake update` и добавлять `http://`, `https://`, `git@` в `formal/lakefile.toml` или `lakefile.lean`.
2. **Нет Mathlib-галлюцинациям:** не пиши `import Mathlib`, `import tactic`, `linarith`, `ring`, `use`, `by_contra`, `norm_num`, `push_neg`, `tauto`.
3. **Анти-читинг:** запрещены `sorry`, `admit`, `unsafe`, `native_decide`, `partial` в `Spec/`, пользовательский `axiom`, `implemented_by` и `extern` в `Models/`.
4. **Не трогай канон:** запрещено менять `formal/<Pkg>/Spec/` и `formal/spec.lock.json` без нового ADR и одобрения человека.

## Маршрутизатор (читай ровно 1 файл за шаг!)

| Задача или симптом | Открой файл |
|---|---|
| Не знаешь, какой справочник открыть / preflight | [references/00_index.md](references/00_index.md) |
| Ошибка синтаксиса Lean 3 или привычка писать Mathlib | [references/01_syntax_and_traps.md](references/01_syntax_and_traps.md) |
| Нужно выбрать тактику, побороть `omega` или `Nat` | [references/02_tactics_pure_lean4.md](references/02_tactics_pure_lean4.md) |
| Нужен готовый шаблон (`ValidConfig`, FSM, Ledger, RBAC, Mealy) | [references/03_domain_patterns.md](references/03_domain_patterns.md) |
| Компилятор выдал ошибку — нужен точный фикс | [references/04_error_decoder.md](references/04_error_decoder.md) |
| Экспорт в Python (`Export.lean`), Oracle, air-gap перенос | [references/05_python_bridge_and_airgap.md](references/05_python_bridge_and_airgap.md) |

## Алгоритм из 7 микро-шагов
1. **Проверь тулчейн:** `lake --version || ~/.elan/bin/lake --version` и сверь `formal/lean-toolchain` с `elan toolchain list`.
2. **Прочитай только нужный файл `Spec/`** (`formal/<Pkg>/Spec/<Block>.lean`). Не загружай весь проект.
3. **Выбери простое представление:** `Int` (фиксированная точка вместо `Float` и `Nat`-вычитания), плюс пара `Prop` + `Bool` + теорема `iff` (Bool-отражение).
4. **Разбей задачу на микро-леммы:** каждая `private theorem` — **5–15 строк**. Не пиши монолитные доказательства.
5. **Проверяй один файл:** из `formal/` запускай `lake env lean <Pkg>/Models/<File>.lean`.
6. **Чини ТОЛЬКО первую ошибку:** найди её текст в `references/04_error_decoder.md`. Помни правило: **перед `omega` на полях `structure` ставь `dsimp only`**.
7. **Финальный гейт (обязательно):** из `formal/` запусти `lake build` и `lake env lean VerifyAxioms.lean`, затем из корня проекта `.venv/bin/pytest -v` (`0 failed`).

## Мини-шпаргалка: 8 замен Lean 3 / Mathlib → чистый Lean 4

| Нельзя (ошибка) | Пиши так (чистый Lean 4) |
|---|---|
| `begin ... end` | `by` + отступы и `·` |
| `fun x, e` | `fun x => e` |
| `rw h` | `rw [h]` (обратно: `rw [← h]`) |
| `linarith` | `dsimp only; omega` |
| `norm_num` | `decide`, `rfl` или `omega` |
| `use x` | `exists x` (или `exact ⟨x, ...⟩`) |
| `by_contra h` | `apply Classical.byContradiction; intro h` |
| `ring` | линейное: `omega`; нелинейное `Int`: `simp` или `grind` (4.22+) |

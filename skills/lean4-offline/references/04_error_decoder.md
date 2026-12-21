# Декодер топ-15 ошибок компилятора Lean 4

Чини **только первую** ошибку сверху вниз. После каждого фикса снова запускай `lake env lean <файл>`.

---

## 1. Таблица ошибок и точных исправлений

| № | Фрагмент сообщения компилятора | Причина | Фикс (1–2 строки) |
|---|---|---|---|
| 1 | `omega could not prove the goal` + `{ field := ... }.field` | `omega` не редуцирует проекцию литерала структуры | Вставь `dsimp only` прямо перед `omega` |
| 2 | `omega could not prove the goal` / `No usable constraints found` | Определения не раскрыты | `unfold myDef at *` → `dsimp only` → `omega` |
| 3 | `omega could not prove the goal` (вычитание `Nat` или `a * b`) | Усечённое вычитание `Nat` или нелинейная арифметика | Добавь гипотезу `b ≤ a` или перейди на `Int`; для нелинейного `Int` — `grind` (4.22+) или ручные леммы `Int.mul_add` |
| 4 | `unknown tactic 'linarith' / 'ring' / 'use' / 'by_contra' / 'norm_num'` | В закрытом контуре нет Mathlib | Замени по таблице в [01_syntax_and_traps.md](01_syntax_and_traps.md) (`omega`, `exists`, `Classical.byContradiction`, `decide`, `grind`) |
| 5 | `type mismatch` / `has type Nat ... expected Int` | Смешение `Nat` и `Int` | Приведи явно `(x : Int)` или храни поле как `Int` |
| 6 | `failed to synthesize` / `Decidable` | Невычислимый `Prop` в `if` или `decide` | Добавь `deriving DecidableEq` или паттерн `Bool`-отражения |
| 7 | `unsolved goals` | Осталась незакрытая ветка после `split`/`cases`/`constructor` | Раздели подцели буллетами `·`, закрой хвост (`cases h`, `contradiction`, `omega`) |
| 8 | `tactic 'rewrite' failed, did not find instance` | Выражение скрыто за `def` или направление равенства обратное | Сначала `unfold ...; dsimp only`, либо `rw [← h]` |
| 9 | `unknown identifier` / `unknown constant` | Забыт `import`/`open` или имя в стиле Lean 3 (`list.length`) | Добавь `open <Pkg>.Spec`, используй PascalCase (`List.length`) |
| 10 | `function expected at ...` | Пропущены скобки вокруг аргумента или отрицательного числа | Напиши `f (-1)` и `f (g x)` вместо `f -1` и `f g x` |
| 11 | `failed to show termination` | Рекурсия не структурная (`partial` в `Spec/` запрещён!) | Перепиши через структурный `match` по `Nat`/`List` или добавь `termination_by` |
| 12 | `declaration uses 'sorry'` или `sorryAx` в `#print axioms` | Недоказанная ветка или оставленный `sorry` | Вынеси подцель в `private theorem` (5–15 строк) и закрой полностью |
| 13 | `failed to compile definition` / `noncomputable` в `Export.lean` | Попытка исполнить `Prop` или `noncomputable` определение | Отдели `Prop`-спецификацию от вычислимых `Bool`/`Int`/`String` функций |
| 14 | `invalid field notation` | Lean не знает тип при вызове `x.foo` | Укажи тип `(x : MyType).foo` или помести функцию в `namespace MyType` |
| 15 | `lake: command not found` или сетевая ошибка скачивания | `~/.elan/bin` не в `PATH`, несовпадение `lean-toolchain` или URL в `lakefile.toml` | `export PATH="$HOME/.elan/bin:$PATH"`, сверь `elan toolchain list` с `formal/lean-toolchain`, убери URL из `lakefile.toml` |

---

## 2. Пример разбора реальной ошибки `omega` (запомни!)

Сообщение компилятора:
```text
error: omega could not prove the goal:
a possible counterexample may satisfy the constraints
  a + b - c - d ≥ 1
where
  c := { alice := l.alice - amt, bob := l.bob + amt }.alice
  d := { alice := l.alice - amt, bob := l.bob + amt }.bob
```

Что произошло: `omega` трактует `.alice` и `.bob` как независимые переменные `c` и `d`.
Фикс: добавить **одну строку** `dsimp only` перед `omega` (см. Паттерн C в [03_domain_patterns.md](03_domain_patterns.md)).

---

## 3. Безопасный микро-цикл отладки без `sorry`

1. Проверяй ровно один файл:
   ```bash
   lake env lean AppSpec/Models/CoreModel.lean
   ```
2. Если цель стала длинной — раздели её внутри доказательства на 2–3 шага:
   `have h1 : <промежуточный факт> := by ...`
3. Для временной инспекции типа/контекста используй `#check foo` или `trace_state` — **удали их перед коммитом**.
4. Не переходи ко второй ошибке, пока не исправлена первая.
5. После зелёного файла выполни `lake build`, `lake env lean VerifyAxioms.lean` и `.venv/bin/pytest -v` из корня проекта.

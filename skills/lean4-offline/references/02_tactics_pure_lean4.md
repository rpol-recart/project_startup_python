# Тактики чистого Lean 4 и 6 ключевых приёмов

Используй это дерево решений, когда нужно закрыть конкретную цель без Mathlib.

---

## 1. Дерево выбора тактики («Вижу → Пишу»)

| Что видишь в цели или гипотезе | Какую тактику применить |
|---|---|
| Левая и правая части совпадают по определению (`2 + 2 = 4`, `step .a = ...`) | `rfl` |
| Конкретный замкнутый `Bool`/численный предикат | `decide` (**никогда** не `native_decide`!) |
| Линейное равенство/неравенство на `Nat`/`Int`/`Fin` | `unfold ...; dsimp only; omega` |
| Нужно раскрыть определение `def` | `unfold myDef` или `unfold myDef at h` |
| Нужно упростить проекцию `{ x := ... }.x` | `dsimp only` |
| Нужно упростить логику, `Bool`, `List`, `Option` | `simp` или `simp only [...]` |
| Нужно подставить равенство `h : a = b` | `rw [h]` (обратно: `rw [← h]`, в гипотезе: `rw [h] at h2`) |
| Цель `∀ x, ...` или `P → Q` | `intro x` или `intro h` |
| Есть точное доказательство цели | `exact h` |
| Цель соответствует заключению теоремы `h` | `apply h` |
| Цель `P ∧ Q` или `P ↔ Q` | `constructor` (две подцели `·`) |
| Цель `P ∨ Q` | `left` или `right` |
| Цель `∃ x, P x` | `exists v` |
| В гипотезе или цели перечисление / `∧` / `∨` / `Option` | `cases h` (или `cases x <;> rfl`) |
| Нужно доказать свойство `Nat` или `List` | `induction xs with \| nil => ... \| cons hd tl ih => ...` |
| В цели или гипотезе `if ... then ... else ...` или `match` | `split` или `split at h` |
| Нужно разобрать случай `P ∨ ¬P` | `by_cases h : P` |
| Гипотеза вида `some a = some b` | `injection h with hEq; subst hEq` |
| Гипотеза противоречива (`false = true`, `none = some x`) | `cases h` или `contradiction` |
| Из `h : False` вывести любую цель | `exfalso; exact h` |
| Цель равенство функций `f = g` | `funext x` |
| Цепочка равенств/неравенств | `calc a = b := h1; _ = c := h2` |
| Нужна промежуточная микро-лемма внутри теоремы | `have hMid : ... := by ...` |
| Нужно подставить аргумент в гипотезу `∀ x, P x` | `specialize h 0` |
| Нелинейное тождество на `Int` (Lean 4.22+) | `grind` |

---

## 2. Шесть ключевых приёмов для слабых моделей

### Приём 1. Правило `dsimp only` перед `omega` на полях `structure`
`omega` не упрощает `{ x := a - d }.x` сам — **всегда ставь `dsimp only` перед `omega`**:

```lean
structure Pair where
  a : Int
  b : Int

def swapAdd (p : Pair) (d : Int) : Pair :=
  { a := p.a - d, b := p.b + d }

theorem swapAdd_sum (p : Pair) (d : Int) :
    (swapAdd p d).a + (swapAdd p d).b = p.a + p.b := by
  unfold swapAdd
  dsimp only
  omega
```

### Приём 2. Ловушка `Nat`-вычитания (`3 - 5 = 0`)
Для балансов, дельт и порогов используй `Int`. Если нужен `Nat`, явно добавляй `b ≤ a`:

```lean
theorem nat_sub_add_exact (a b : Nat) (h : b ≤ a) : (a - b) + b = a := by
  omega

theorem int_sub_add_always (a b : Int) : (a - b) + b = a := by
  omega
```

### Приём 3. `decide` (разрешён) против `native_decide` (ЗАПРЕЩЁН)
`decide` проверяется ядром Lean и не добавляет лишних аксиом. `native_decide` использует `Lean.ofReduceBool` и блокируется `tests/test_formal_spec.py`.

```lean
theorem check_arith_ok : (2 + 2 == 4) = true := by decide
```

### Приём 4. Разбор `if` и `Option` в гипотезе
Каноническая связка для функций вида `def f ... : Option T := if cond then some ... else none`:

```lean
def takeHalf (n : Int) : Option Int :=
  if 0 ≤ n then some (n / 2) else none

theorem takeHalf_nonneg (n res : Int) (h : takeHalf n = some res) : 0 ≤ res := by
  unfold takeHalf at h
  split at h
  · injection h with hEq
    subst hEq
    omega
  · cases h
```

### Приём 5. Паттерн Bool-отражения (`Prop` + `Bool` + `iff`)
`Prop` доказывает свойства, `Bool` исполняется в `Export.lean` и оракуле:

```lean
def InRange (x : Int) : Prop := 0 ≤ x ∧ x ≤ 100
def checkRange (x : Int) : Bool := (0 ≤ x) && (x ≤ 100)

theorem checkRange_iff (x : Int) : checkRange x = true ↔ InRange x := by
  unfold checkRange InRange
  simp [Bool.and_eq_true, decide_eq_true_eq]
```

### Приём 6. Индукция по `Nat` и `List`

```lean
def sumList (xs : List Int) : Int :=
  match xs with
  | []      => 0
  | x :: tl => x + sumList tl

theorem sumList_append (xs ys : List Int) :
    sumList (xs ++ ys) = sumList xs + sumList ys := by
  induction xs with
  | nil =>
      simp [sumList]
  | cons hd tl ih =>
      simp [sumList, ih]
      omega
```

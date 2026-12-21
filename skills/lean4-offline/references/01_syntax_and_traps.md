# Синтаксис чистого Lean 4 и ловушки слабых моделей

Все блоки `lean` ниже компилируются в чистом Lean 4 без Mathlib. Примеры ошибочного кода помечены как `text` — **не копируй их**.

---

## 1. Минимальный чистый синтаксис Lean 4

```lean
-- Структура с автогенерацией печати и сравнимости
structure LimitCfg where
  minVal : Int
  maxVal : Int
  deriving Repr, DecidableEq

-- Перечисление (конечный тип состояний)
inductive Mode where
  | idle
  | active
  | closed
  deriving Repr, DecidableEq

-- Чистая функция с match
def isOpen (m : Mode) : Bool :=
  match m with
  | .closed => false
  | _       => true

-- Локальная переменная let и ветвление if/then/else
def clampInt (x lo hi : Int) : Int :=
  let lowClamped := if x < lo then lo else x
  if lowClamped > hi then hi else lowClamped

-- Option для безопасного результата вместо исключений
def safeSubNonNeg (a b : Int) : Option Int :=
  if b ≤ a then some (a - b) else none

-- Простая теорема с by, отступами и буллетами
theorem isOpen_closed_false : isOpen .closed = false := by
  rfl

theorem clamp_ge_lo (x lo hi : Int) (h : lo ≤ hi) : lo ≤ clampInt x lo hi := by
  unfold clampInt
  dsimp only
  split <;> split <;> omega
```

Ключевые правила записи:
- Точка с префиксом (`.closed`) подставляет имя конструктора, если тип известен.
- Отрицательные числа в аргументах пиши в скобках: `f (-5)`, не `f -5`.
- Вложенные вызовы пиши в скобках: `f (g x)`, не `f g x`.
- Для словарей/расширений стандартной библиотеки доступен `import Std` (например, `Std.HashMap`). Для базовых типов `Nat`, `Int`, `Bool`, `Option`, `List` импорт не нужен — они в `Init`.

---

## 2. Таблица ловушек: Lean 3 и Mathlib → чистый Lean 4

| № | Нельзя писать (Lean 3 / Mathlib) | Что писать в чистом Lean 4 |
|---|---|---|
| 1 | `begin ... end` | `by` + отступы (и `·` для подцелей) |
| 2 | `fun x, x + 1` | `fun x => x + 1` |
| 3 | `match x with \| a := b` | `match x with \| a => b` |
| 4 | `rw h` | `rw [h]`, обратная перестановка: `rw [← h]` |
| 5 | `import tactic` / `import data.nat.basic` | удалить строку (всё базовое в `Init`) |
| 6 | `linarith` | `dsimp only; omega` (на `Nat`/`Int`/`Fin`) |
| 7 | `ring` | линейное: `omega`; нелинейное `Int`: `simp only [Int.mul_add, Int.add_mul, Int.mul_comm, Int.add_assoc]` или `grind` (Lean 4.22+) |
| 8 | `norm_num` | `decide`, `rfl` или `omega` |
| 9 | `use 1` | `exists 1` или `exact ⟨1, ...⟩` |
| 10 | `by_contra h` | `apply Classical.byContradiction; intro h` (или `by_cases h : P`) |
| 11 | `push_neg` | `simp only [not_and, not_or, not_lt, not_le, not_forall, not_exists]` (или `omega` на числах) |
| 12 | `tauto` | `by_cases` + `cases` + `constructor` (или `grind` в Lean 4.22+) |
| 13 | `rcases h with ⟨a, b⟩` / `obtain` | универсально для всех 4.x: `cases h with \| intro a b => ...`, `let ⟨a, b⟩ := h`, либо `h.1` / `h.2` *(в новых ядрах Lean 4.x `rcases`/`obtain` встроены, но `cases` работает везде)* |

### Пример антипаттерна (НЕ копировать!)

```text
-- ОШИБКА: синтаксис Lean 3 + отсутствующие тактики Mathlib
import tactic

theorem bad_example (a b : Int) (h : a ≤ b) : a ≤ b + 1 :=
begin
  linarith
end
```

### Правильный эквивалент на чистом Lean 4

```lean
theorem good_linarith_replacement (a b : Int) (h : a ≤ b) : a ≤ b + 1 := by
  omega

theorem good_exists_replacement : ∃ x : Nat, x + 1 = 2 := by
  exists 1

theorem good_by_contra_replacement (P : Prop) (h : ¬¬P) : P := by
  apply Classical.byContradiction
  intro hn
  exact h hn

theorem good_cases_replacement (P Q : Prop) (h : P ∧ Q) : Q ∧ P := by
  cases h with
  | intro hp hq => exact ⟨hq, hp⟩

theorem good_ring_replacement (a b : Int) :
    (a + b) * (a + b) = a * a + 2 * a * b + b * b := by
  grind
```

> Примечание: тактика `grind` доступна в свежих версиях Lean 4 (проверено в Lean 4.37.1). Если в закрытом контуре стоит более ранняя версия без `grind`, используй явные леммы `Int.mul_add`, `Int.add_mul`, `Int.mul_comm`, `Int.add_assoc`, `omega`.

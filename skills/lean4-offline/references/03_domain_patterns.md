# Пять готовых доменных шаблонов (чистый Lean 4)

Каждый шаблон ниже компилируется в чистом Lean 4 без Mathlib, без `sorry` и использует только стандартные аксиомы `{propext, Classical.choice, Quot.sound}`.

---

## Паттерн A. `ValidConfig` / `ValidParams` (валидация конфига Python)

В Python отражается в `@dataclass(frozen=True, slots=True)` `*Params` в `src/<pkg>/core/contracts.py` и константы `_spec_generated.py`.

```lean
namespace PatternA_ValidConfig

structure RetryConfig where
  maxRetries  : Nat
  baseDelayMs : Nat
  maxDelayMs  : Nat
  deriving Repr, DecidableEq

def ValidConfig (c : RetryConfig) : Prop :=
  1 ≤ c.maxRetries ∧ c.maxRetries ≤ 10 ∧
  10 ≤ c.baseDelayMs ∧ c.baseDelayMs ≤ c.maxDelayMs

def checkConfig (c : RetryConfig) : Bool :=
  (1 ≤ c.maxRetries) && (c.maxRetries ≤ 10) &&
  (10 ≤ c.baseDelayMs) && (c.baseDelayMs ≤ c.maxDelayMs)

theorem checkConfig_iff_valid (c : RetryConfig) :
    checkConfig c = true ↔ ValidConfig c := by
  unfold checkConfig ValidConfig
  simp [Bool.and_eq_true, decide_eq_true_eq, and_assoc]

def defaultConfig : RetryConfig :=
  { maxRetries := 3, baseDelayMs := 100, maxDelayMs := 5000 }

theorem defaultConfig_valid : ValidConfig defaultConfig := by
  unfold ValidConfig defaultConfig
  dsimp only
  omega

end PatternA_ValidConfig
```

---

## Паттерн B. Конечный автомат (FSM статусов)

В Python отражается в чистую функцию `step(state, event)` без побочных эффектов. Невозможные переходы запрещены явным `none`.

```lean
namespace PatternB_FSM

inductive OrderState where
  | draft
  | submitted
  | paid
  | shipped
  | cancelled
  deriving Repr, DecidableEq

inductive OrderEvent where
  | submit
  | pay
  | ship
  | cancel
  deriving Repr, DecidableEq

def step (s : OrderState) (e : OrderEvent) : Option OrderState :=
  match s, e with
  | .draft,     .submit => some .submitted
  | .draft,     .cancel => some .cancelled
  | .submitted, .pay    => some .paid
  | .submitted, .cancel => some .cancelled
  | .paid,      .ship   => some .shipped
  | _,          _       => none

theorem cancelled_is_terminal (e : OrderEvent) :
    step .cancelled e = none := by
  cases e <;> rfl

theorem shipped_is_terminal (e : OrderEvent) :
    step .shipped e = none := by
  cases e <;> rfl

theorem cannot_ship_without_pay (s : OrderState) (h : step s .ship = some .shipped) :
    s = .paid := by
  cases s <;> simp [step] at h ⊢

end PatternB_FSM
```

---

## Паттерн C. Бухгалтерия / Ledger на `Int`

Денежные суммы хранятся в минимальных неделимых единицах (копейках/центах) в типе `Int`, не в `Float` и не в `Nat`.

```lean
namespace PatternC_Ledger

structure Ledger where
  alice : Int
  bob   : Int
  deriving Repr, DecidableEq

def NonNeg (l : Ledger) : Prop :=
  0 ≤ l.alice ∧ 0 ≤ l.bob

def totalBalance (l : Ledger) : Int :=
  l.alice + l.bob

def transferAliceToBob (l : Ledger) (amount : Int) : Option Ledger :=
  if 0 < amount && amount ≤ l.alice then
    some { alice := l.alice - amount, bob := l.bob + amount }
  else
    none

theorem transfer_conserves_total (l l' : Ledger) (amt : Int)
    (h : transferAliceToBob l amt = some l') :
    totalBalance l' = totalBalance l := by
  unfold transferAliceToBob at h
  split at h
  · injection h with hEq
    subst hEq
    unfold totalBalance
    dsimp only
    omega
  · cases h

theorem transfer_preserves_nonneg (l l' : Ledger) (amt : Int)
    (hInv : NonNeg l) (h : transferAliceToBob l amt = some l') :
    NonNeg l' := by
  unfold transferAliceToBob at h
  split at h
  · rename_i hCond
    simp [Bool.and_eq_true, decide_eq_true_eq] at hCond
    injection h with hEq
    subst hEq
    unfold NonNeg at hInv ⊢
    dsimp only
    omega
  · cases h

end PatternC_Ledger
```

---

## Паттерн D. Политика доступа (RBAC)

В Python отражается в чистую проверку прав до выполнения SQL/HTTP-запроса.

```lean
namespace PatternD_RBAC

inductive Role where
  | guest
  | viewer
  | editor
  | admin
  deriving Repr, DecidableEq

inductive Action where
  | read
  | write
  | delete
  deriving Repr, DecidableEq

def allowed (r : Role) (a : Action) : Bool :=
  match r, a with
  | .guest,  _       => false
  | .viewer, .read   => true
  | .editor, .read   => true
  | .editor, .write  => true
  | .admin,  _       => true
  | _,       _       => false

theorem guest_denied_all (a : Action) : allowed .guest a = false := by
  cases a <;> rfl

theorem delete_requires_admin (r : Role) (h : allowed r .delete = true) :
    r = .admin := by
  cases r <;> simp [allowed] at h ⊢

end PatternD_RBAC
```

---

## Паттерн E. Причинный Mealy-шаг потокового фильтра (`Int` фиксированной точки)

В Python соответствует паттерну `prepare → step → run → pack`: выход шага `k` зависит только от `state` и `obs_k`, но не от будущих наблюдений.

```lean
namespace PatternE_Mealy

structure FilterState where
  emaScaled : Int   -- фиксированная точка: значение * 1000
  count     : Nat
  deriving Repr, DecidableEq

def stepMealy (st : FilterState) (obsScaled : Int) : FilterState × Int :=
  let nextVal := (st.emaScaled + obsScaled) / 2
  ({ emaScaled := nextVal, count := st.count + 1 }, nextVal)

theorem step_increments_count (st : FilterState) (obs : Int) :
    (stepMealy st obs).1.count = st.count + 1 := by
  rfl

theorem step_bounded (st : FilterState) (obs lo hi : Int)
    (hSt : lo ≤ st.emaScaled ∧ st.emaScaled ≤ hi)
    (hObs : lo ≤ obs ∧ obs ≤ hi) :
    lo ≤ (stepMealy st obs).2 ∧ (stepMealy st obs).2 ≤ hi := by
  unfold stepMealy
  dsimp only
  omega

end PatternE_Mealy
```

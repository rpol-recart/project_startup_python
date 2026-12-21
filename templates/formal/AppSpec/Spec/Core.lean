namespace AppSpec.Spec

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

end AppSpec.Spec

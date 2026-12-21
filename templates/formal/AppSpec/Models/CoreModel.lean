import AppSpec.Spec.Core

namespace AppSpec.Models

open AppSpec.Spec

def defaultConfig : RetryConfig :=
  { maxRetries := 3, baseDelayMs := 100, maxDelayMs := 5000 }

theorem checkConfig_iff_valid (c : RetryConfig) :
    checkConfig c = true ↔ ValidConfig c := by
  unfold checkConfig ValidConfig
  simp [Bool.and_eq_true, decide_eq_true_eq, and_assoc]

theorem defaultConfig_valid : ValidConfig defaultConfig := by
  unfold ValidConfig defaultConfig
  dsimp only
  omega

theorem cancelled_is_terminal (e : OrderEvent) :
    step .cancelled e = none := by
  cases e <;> rfl

theorem cannot_ship_without_pay (s : OrderState) (h : step s .ship = some .shipped) :
    s = .paid := by
  cases s <;> simp [step] at h ⊢

end AppSpec.Models

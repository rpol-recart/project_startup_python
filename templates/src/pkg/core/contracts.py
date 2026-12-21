"""Межблочные контракты и датаклассы параметров (*Params) уровня L0."""

from dataclasses import dataclass

SCHEMA_VERSION: str = "1.0.0"


@dataclass(frozen=True, slots=True)
class RetryParams:
    """Параметры политики повторов (соответствуют ValidConfig в Lean 4)."""

    max_retries: int = 3  # [КОНТРАКТ] число попыток в диапазоне политики
    base_delay_ms: int = 100  # [ДОМЕН] базовая задержка между попытками, мс
    max_delay_ms: int = 5000  # [КОНТРАКТ] верхняя граница задержки, мс


@dataclass(frozen=True, slots=True)
class ExecutionResult:
    """Базовый выходной контракт шага выполнения."""

    ok: bool
    code: str
    message: str
    schema_version: str = SCHEMA_VERSION

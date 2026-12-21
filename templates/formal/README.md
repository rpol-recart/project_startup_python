# Формальное ядро Python-проекта на чистом Lean 4 (`formal/`)

Этот каталог полностью **изолирован** от `.venv/` и `pyproject.toml` и рассчитан на **закрытый контур** (без интернета и без Mathlib). Его проверяет `tests/test_formal_spec.py`. В закрытом контуре тулчейн можно установить через корпоративный Sonatype Nexus — поддерживаются как `~/.elan/bin`, так и standalone-путь `/opt/lean4/bin`.

> Скилл для работы слабых локальных моделей копируется в `<repo>/.agents/skills/lean4-offline/`.

## Состав каркаса

```text
formal/
├── lakefile.toml          # только локальные цели (без http://, https://, git@)
├── lean-toolchain         # замените на точную строку из `elan toolchain list`!
├── spec.lock.json         # SHA-256 отпечатки всех файлов Spec/ (менять только по ADR)
├── AppSpec.lean           # корневой импорт библиотеки
├── VerifyAxioms.lean      # проверка #print axioms (обязан проверять >= 1 теорему)
├── Export.lean            # генератор src/<pkg>/core/_spec_generated.py
└── AppSpec/
    ├── Spec/Core.lean     # ЗАМОРОЖЕНО: типы, ValidConfig, checkConfig, FSM step
    └── Models/CoreModel.lean  # РАБОЧАЯ ЗОНА АГЕНТА: пресеты и доказательства
```

При переименовании `AppSpec` под ваш проект обновите имя в `lakefile.toml`, `AppSpec.lean`, `VerifyAxioms.lean`, `Export.lean`, каталоге `AppSpec/` и `PKG_LEAN_NAME` в `tests/test_formal_spec.py`.

## Основные команды (из каталога `formal/`)

```bash
export PATH="$HOME/.elan/bin:$PATH"
elan toolchain list                 # проверьте совпадение с formal/lean-toolchain
lake env lean AppSpec/Models/CoreModel.lean
lake build
lake env lean VerifyAxioms.lean
lake exe export-spec ../src/<pkg>/core/_spec_generated.py
```

## Пересчёт `spec.lock.json` (ТОЛЬКО после утверждённого ADR!)

```bash
python3 -c '
import hashlib, json, pathlib
spec_dir = pathlib.Path("formal/AppSpec/Spec")
lock = {
    p.relative_to(spec_dir).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
    for p in sorted(spec_dir.rglob("*.lean"))
}
pathlib.Path("formal/spec.lock.json").write_text(json.dumps(lock, indent=2) + "\n", encoding="utf-8")
'
```

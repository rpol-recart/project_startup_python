# Мост Lean 4 ↔ Python и работа в закрытом контуре (air-gap)

## 1. Уровень 1 (по умолчанию): Codegen + Differential Oracle

### 1.1. Генерация Python-констант (`Export.lean` → `_spec_generated.py`)
В шаблоне `templates/formal/Export.lean` определена команда `lake exe export-spec`, которая записывает Python-модуль прямо в `src/<pkg>/core/_spec_generated.py`. Все числовые константы обязаны сопровождаться тегом `# [КОНТРАКТ]`, чтобы проходить `tests/test_architecture.py`.

Запуск из `formal/`:
```bash
lake exe export-spec ../src/<pkg>/core/_spec_generated.py
```

Проверка синхронности в `pytest` (пример теста `tests/core/test_spec_sync.py`):
```python
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
FORMAL = ROOT / "formal"
GENERATED = ROOT / "src" / "<pkg>" / "core" / "_spec_generated.py"


def test_generated_spec_matches_lean() -> None:
    res = subprocess.run(
        ["lake", "exe", "export-spec"],
        cwd=FORMAL,
        check=True,
        capture_output=True,
        text=True,
    )
    assert GENERATED.read_text(encoding="utf-8") == res.stdout
```

### 1.2. Differential Oracle (сверка логики Python и Lean)
Для проверки шаговых функций (FSM, `Ledger`, `checkConfig`) добавьте в `formal/` компактный CLI-исполняемый файл (например, `Oracle.lean`), читающий аргументы из `args` или `stdin` и печатающий результат. Тест в `tests/<block>/test_oracle.py` вызывает `subprocess.run(["lake", "exe", "oracle", ...])` на граничных и псевдослучайных входах (с фиксированным `random.Random(seed)`) и сравнивает ответ с Python-реализацией.

---

## 2. Уровень 2: Action Gateway и нативный `ctypes`

- **Verified Action Gateway:** если в проекте есть runtime-агент, его JSON-предложение проверяется отдельным исполняемым файлом `lake exe verify_proposal`. Встроенный в тулчейн модуль `import Lean.Data.Json` доступен **без интернета и без Mathlib** — импортируйте его только в CLI-обёртках (`VerifyProposal.lean`), никогда в `Spec/` и `Models/`.
- **Single Verified Core (`ctypes`):** при необходимости исключить дублирование формул вообще, чистое ядро Lean собирается в `.so` и вызывается из Python через стандартный модуль `ctypes` (без сторонних зависимостей).

---

## 3. Настройка закрытого контура (air-gap)

### 3.1. Строго офлайновый `formal/lakefile.toml`
Никаких GitHub/HTTPS зависимостей! Базовый формат:
```toml
name = "formal"
version = "0.1.0"
defaultTargets = ["AppSpec"]

[[lean_lib]]
name = "AppSpec"

[[lean_exe]]
name = "export-spec"
root = "Export"
```
Если в организации есть локальное вендоринг-зеркало библиотеки, подключайте его только относительным путём:
```toml
[[require]]
name = "local_lib"
path = "../vendor/local_lib"
```
Наличие `http://`, `https://`, `git@` в `lakefile.toml` / `lakefile.lean` автоматически блокирует `test_lakefile_is_offline_safe()` в `tests/test_formal_spec.py`.

### 3.2. Фиксация версии и поиск `lake`
```bash
export PATH="$HOME/.elan/bin:$PATH"
elan toolchain list
cat formal/lean-toolchain
```
Содержимое `formal/lean-toolchain` обязано совпадать с установленным тулчейном (например, `leanprover/lean4:v4.37.1`). В `tests/test_formal_spec.py` встроен автопоиск: `PATH` → `$ELAN_HOME/bin/lake` → `~/.elan/bin/lake`.

### 3.3. Перенос тулчейна и кэша сборки между машинами
1. На машине сборки:
   - скопировать каталог `~/.elan/toolchains/<version>` и `~/.elan/bin/`;
   - собрать и упаковать артефакты пакета: `cd formal && lake build && lake pack formal-build.tgz`.
2. В закрытом контуре:
   - положить тулчейн в `~/.elan/toolchains/<version>` и добавить `~/.elan/bin` в `PATH`;
   - распаковать сборку: `cd formal && lake unpack formal-build.tgz`;
   - проверить: `.venv/bin/pytest tests/test_formal_spec.py -v`.

### 3.4. Установка Lean 4 через корпоративный Sonatype Nexus
`elan` не поддерживает `ELAN_DIST_SERVER` для тулчейнов — архив скачивается `curl` из Nexus Raw Hosted (`lean4-raw/lean/v<VER>/lean-<VER>-linux.tar.zst` + `.sha256`) или Raw Proxy (`lean4-github-proxy/leanprover/lean4/releases/download/v<VER>/...`) с проверкой `sha256sum` и корпоративным CA (`--cacert`, без `curl -k` и паролей в git):

- **Способ А (с `elan`, рабочая станция):**
  1. Инициализация без сети: `elan-init -y --default-toolchain none --no-modify-path`.
  2. Распаковка в канонический каталог (`/` → `--`, `:` → `---`):
     ```bash
     mkdir -p "$HOME/.elan/toolchains/leanprover--lean4---v4.37.1"
     tar --zstd -xf lean-4.37.1-linux.tar.zst --strip-components=1 \
       -C "$HOME/.elan/toolchains/leanprover--lean4---v4.37.1"
     ```
  3. В `~/.elan/settings.toml` задать `default_toolchain = "leanprover/lean4:v4.37.1"`, `telemetry = false`, `github_token_source = "none"`; добавить `~/.elan/bin` в `PATH` и `ELAN_GITHUB_TOKEN_SOURCE=none`.
- **Способ Б (standalone, Docker / CI без `elan`):**
  распаковать `lean-<VER>-linux.tar.zst` в `/opt/lean4` (`--strip-components=1`) и добавить `/opt/lean4/bin` в `PATH` (`tests/test_formal_spec.py` автоматически находит `/opt/lean4/bin/lake`).

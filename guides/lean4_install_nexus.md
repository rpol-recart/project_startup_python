# Установка Lean 4 через Sonatype Nexus в закрытом контуре

Пошаговая инструкция по публикации и установке **Lean 4** (с `elan` или в standalone-режиме для Docker/CI) через корпоративный **Sonatype Nexus Repository** без доступа к интернету и без Mathlib.

> **Важный факт об `elan` (проверено на `elan 4.5.0`):** `elan` скачивает тулчейны напрямую с GitHub (`github.com` / `api.github.com`) и **не поддерживает** переменную вида `ELAN_DIST_SERVER` для зеркалирования тулчейнов (`ELAN_UPDATE_ROOT` относится только к самообновлению самого `elan`). Поэтому в закрытом контуре архив Lean 4 забирается из Nexus обычным `curl` с проверкой `sha256sum` и распаковывается напрямую в канонический каталог `$ELAN_HOME/toolchains/...` (или в `/opt/lean4` без `elan`).

---

## 1. Схема репозитория в Sonatype Nexus

| Режим Nexus | Пример имени | Когда использовать |
|---|---|---|
| **`raw (hosted)`** | `lean4-raw` | **Рекомендуется** для строгого закрытого контура: проверенные архивы загружаются через регламент переноса артефактов |
| **`raw (proxy)`** на `https://github.com` | `lean4-github-proxy` | Если Nexus работает в DMZ с контролируемым исходящим доступом к GitHub |

Рекомендуемая структура путей в `raw (hosted)` (`lean4-raw`):

```text
lean4-raw/
├── lean/
│   └── v<VER>/
│       ├── lean-<VER>-linux.tar.zst            # x86_64 (или lean-<VER>-linux_aarch64.tar.zst)
│       └── lean-<VER>-linux.tar.zst.sha256
├── elan/
│   └── v<ELAN_VER>/
│       ├── elan-x86_64-unknown-linux-gnu.tar.gz
│       └── elan-x86_64-unknown-linux-gnu.tar.gz.sha256
├── lake-cache/
│   └── <project>/
│       └── formal-build.tgz                    # опционально: архив от `lake pack`
└── vendor/
    └── <pkg>.tar.gz                            # опционально: локальные Lake-пакеты
```

*(Распакованный официальный архив `lean-<VER>-linux.tar.zst` самодостаточен: его `bin/` уже содержит `lean`, `lake`, `leanc`, `clang`, `ld.lld`, `llvm-ar`, `leanchecker`, `leanmake` — системный C-компилятор для `lake exe` не требуется.)*

---

## 2. Публикация артефактов в Nexus Raw Hosted (для администратора)

1. На машине переноса получите официальные архивы релизов `leanprover/lean4` (`v<VER>`) и `leanprover/elan` (`v<ELAN_VER>`), затем сформируйте контрольные суммы:
   ```bash
   sha256sum lean-4.37.1-linux.tar.zst > lean-4.37.1-linux.tar.zst.sha256
   sha256sum elan-x86_64-unknown-linux-gnu.tar.gz > elan-x86_64-unknown-linux-gnu.tar.gz.sha256
   ```
2. Настройте учётные данные в `~/.netrc` (строго права `600`; **запрещено** хранить пароли/токены в git и использовать `curl -k`):
   ```bash
   cat << 'EOF' > ~/.netrc
   machine nexus.corp.local
     login <nexus_user>
     password <nexus_token_or_password>
   EOF
   chmod 600 ~/.netrc
   ```
3. Загрузите файлы и `.sha256` в `lean4-raw` с корпоративным корневым сертификатом:
   ```bash
   NEXUS_BASE="https://nexus.corp.local/repository/lean4-raw"
   CA="/etc/ssl/certs/corp-root-ca.pem"

   curl --fail --cacert "$CA" --netrc --upload-file lean-4.37.1-linux.tar.zst \
     "$NEXUS_BASE/lean/v4.37.1/lean-4.37.1-linux.tar.zst"
   curl --fail --cacert "$CA" --netrc --upload-file lean-4.37.1-linux.tar.zst.sha256 \
     "$NEXUS_BASE/lean/v4.37.1/lean-4.37.1-linux.tar.zst.sha256"

   curl --fail --cacert "$CA" --netrc --upload-file elan-x86_64-unknown-linux-gnu.tar.gz \
     "$NEXUS_BASE/elan/v4.5.0/elan-x86_64-unknown-linux-gnu.tar.gz"
   curl --fail --cacert "$CA" --netrc --upload-file elan-x86_64-unknown-linux-gnu.tar.gz.sha256 \
     "$NEXUS_BASE/elan/v4.5.0/elan-x86_64-unknown-linux-gnu.tar.gz.sha256"
   ```
   *(Для `raw (proxy)` на `https://github.com` публикация не нужна — архивы забираются по URL вида `https://nexus.corp.local/repository/lean4-github-proxy/leanprover/lean4/releases/download/v4.37.1/lean-4.37.1-linux.tar.zst`.)*

---

## 3. Способ А — Рабочие станции с `elan` из Nexus (мультиверсионный)

Подходит разработчикам, которым нужно переключать несколько версий Lean 4 по файлу `formal/lean-toolchain`.

1. **Задайте переменные:**
   ```bash
   LEAN_VER="4.37.1"
   ELAN_VER="4.5.0"
   NEXUS_BASE="https://nexus.corp.local/repository/lean4-raw"
   CA="/etc/ssl/certs/corp-root-ca.pem"
   TMP_DIR="$(mktemp -d)"
   ```
2. **Скачайте, проверьте и инициализируйте `elan` без обращения в сеть:**
   ```bash
   curl --fail --cacert "$CA" --netrc -o "$TMP_DIR/elan.tar.gz" \
     "$NEXUS_BASE/elan/v${ELAN_VER}/elan-x86_64-unknown-linux-gnu.tar.gz"
   curl --fail --cacert "$CA" --netrc -o "$TMP_DIR/elan.tar.gz.sha256" \
     "$NEXUS_BASE/elan/v${ELAN_VER}/elan-x86_64-unknown-linux-gnu.tar.gz.sha256"

   (cd "$TMP_DIR" && sha256sum -c elan.tar.gz.sha256)
   tar -xzf "$TMP_DIR/elan.tar.gz" -C "$TMP_DIR"
   "$TMP_DIR/elan-init" -y --default-toolchain none --no-modify-path
   ```
   *(Флаг `--default-toolchain none` обязателен, иначе `elan-init` попытается скачать `stable` с GitHub. Если в `.sha256` записано исходное имя файла, перед проверкой сохраните архив под оригинальным именем.)*
3. **Скачайте, проверьте и распакуйте тулчейн в канонический каталог `elan`:**
   ```bash
   ARCHIVE="lean-${LEAN_VER}-linux.tar.zst"
   curl --fail --cacert "$CA" --netrc -o "$TMP_DIR/$ARCHIVE" \
     "$NEXUS_BASE/lean/v${LEAN_VER}/$ARCHIVE"
   curl --fail --cacert "$CA" --netrc -o "$TMP_DIR/${ARCHIVE}.sha256" \
     "$NEXUS_BASE/lean/v${LEAN_VER}/${ARCHIVE}.sha256"

   (cd "$TMP_DIR" && sha256sum -c "${ARCHIVE}.sha256")

   TC_DIR="$HOME/.elan/toolchains/leanprover--lean4---v${LEAN_VER}"
   mkdir -p "$TC_DIR"
   tar --zstd -xf "$TMP_DIR/$ARCHIVE" --strip-components=1 -C "$TC_DIR"
   # Запасной вариант, если tar не поддерживает --zstd:
   # zstd -dc "$TMP_DIR/$ARCHIVE" | tar -xf - --strip-components=1 -C "$TC_DIR"
   rm -rf "$TMP_DIR"
   ```
   **Правило именования каталога:** в `elan` символ `/` заменяется на `--`, а `:` — на `---`. Поэтому имя `leanprover--lean4---v4.37.1` точно соответствует стандартной записи `leanprover/lean4:v4.37.1` в `formal/lean-toolchain` — `elan` найдёт тулчейн локально и не пойдёт в сеть.
4. **Настройте `~/.elan/settings.toml` и окружение:**
   ```toml
   default_toolchain = "leanprover/lean4:v4.37.1"
   telemetry = false
   github_token_source = "none"
   version = "12"

   [overrides]
   ```
   ```bash
   export PATH="$HOME/.elan/bin:$PATH"
   export ELAN_GITHUB_TOKEN_SOURCE=none
   ```
   *(Добавьте эти две строки `export` в `~/.bashrc` или `~/.profile`.)*
5. **Альтернатива с общим каталогом `/opt/lean4/v<VER>`:**
   Если тулчейн распакован системно в `/opt/lean4/v4.37.1`, подключите его симлинком:
   ```bash
   elan toolchain link lean-4.37.1 /opt/lean4/v4.37.1
   ```
   В этом случае в `formal/lean-toolchain` указывайте именно выбранный алиас `lean-4.37.1`.

---

## 4. Способ Б — Docker и CI-раннеры (standalone из Nexus без `elan`)

Для воспроизводимых сборок и закрытых CI-раннеров `elan` не нужен: распакованный архив даёт нулевой риск случайных попыток обращения в GitHub.

```dockerfile
ARG LEAN_VER=4.37.1
ARG NEXUS_BASE=https://nexus.corp.local/repository/lean4-raw

COPY corp-root-ca.pem /usr/local/share/ca-certificates/corp-root-ca.crt
RUN update-ca-certificates

RUN --mount=type=secret,id=nexus_netrc,target=/root/.netrc \
    set -eux; \
    ARCHIVE="lean-${LEAN_VER}-linux.tar.zst"; \
    curl --fail --netrc -o "/tmp/${ARCHIVE}" "${NEXUS_BASE}/lean/v${LEAN_VER}/${ARCHIVE}"; \
    curl --fail --netrc -o "/tmp/${ARCHIVE}.sha256" "${NEXUS_BASE}/lean/v${LEAN_VER}/${ARCHIVE}.sha256"; \
    (cd /tmp && sha256sum -c "${ARCHIVE}.sha256"); \
    mkdir -p /opt/lean4; \
    tar --zstd -xf "/tmp/${ARCHIVE}" --strip-components=1 -C /opt/lean4; \
    rm -f "/tmp/${ARCHIVE}" "/tmp/${ARCHIVE}.sha256"

ENV PATH="/opt/lean4/bin:${PATH}"
```

*(Секрет `nexus_netrc` монтируется только на время шага `RUN` и не остаётся в слоях образа. Автопоиск `_find_lake()` в `tests/test_formal_spec.py` автоматически находит `/opt/lean4/bin/lake`.)*

---

## 5. Совместная работа с Python PyPI в том же Nexus и кэшем `lake`

```bash
# Python-зависимости из корпоративного PyPI group-репозитория в Nexus
export PIP_INDEX_URL="https://nexus.corp.local/repository/pypi-group/simple"
export PIP_CERT="/etc/ssl/certs/corp-root-ca.pem"
pip install --no-build-isolation --no-deps -e .

# Опциональная загрузка предсобранного кэша Lake (если используется `lake pack`)
curl --fail --cacert /etc/ssl/certs/corp-root-ca.pem --netrc -o formal/formal-build.tgz \
  "https://nexus.corp.local/repository/lean4-raw/lake-cache/<project>/formal-build.tgz"
(cd formal && lake unpack formal-build.tgz && rm -f formal-build.tgz)
```

---

## 6. Проверка установки и диагностика проблем

```bash
# Для Способа А (с elan):
elan toolchain list

# Для обоих способов (А и Б):
lean --version
lake --version
.venv/bin/pytest tests/test_formal_spec.py -v
```

| Симптом | Причина | Решение |
|---|---|---|
| `curl: (22) ... 401` / `403` | Нет `~/.netrc`, неверные права или нет роли чтения/записи в Nexus | Проверьте `~/.netrc` (`chmod 600`), логин/токен и права на `lean4-raw` |
| `SSL certificate problem` | Не доверяет корпоративному CA | Передайте `--cacert /etc/ssl/certs/corp-root-ca.pem` или выполните `update-ca-certificates` |
| `tar: zstd: Cannot exec` | Не установлен пакет `zstd` | Установите `zstd` из локального ОС-репозитория в Nexus или распакуйте архив на сборочной машине и перепакуйте в `.tar.gz` |
| `elan` пытается скачать с GitHub | Имя папки в `~/.elan/toolchains/` не совпадает с `formal/lean-toolchain` | Сверьте замену `/` → `--`, `:` → `---` (`leanprover/lean4:v4.37.1` ↔ `leanprover--lean4---v4.37.1`) |
| `lake: command not found` | Каталог бинарников не в `PATH` | Добавьте `~/.elan/bin` (Способ А) или `/opt/lean4/bin` (Способ Б) в `PATH` |
| `test_lakefile_is_offline_safe` упал | В `formal/lakefile.toml` указан `http://`, `https://` или `git@` | Удалите сетевые URL; используйте только чистый Lean 4 или локальный `path = "../vendor/..."` |

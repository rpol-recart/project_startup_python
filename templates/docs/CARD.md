# Блок: `<block>`

**Назначение:** `<2–3 строки: какую одну задачу решает блок>`
**Владелец данных:** `<outputs/<block>/ | таблица БД | нет>`

## Что читать (L1/L2)
- Спецификация Lean 4 (если есть): `formal/<Pkg>/Spec/<Block>.lean`
- Скилл Lean 4 (офлайн): `.agents/skills/lean4-offline/SKILL.md`
- Код и тесты: `src/<pkg>/<block>/`, `tests/<block>/`
- Контракты: `docs/contracts/contracts.md` (`<InContract>` → `<OutContract>`)
- **НЕ читать без нужды:** другие L1-блоки, `experiments/`, `reports/`

## Публичный API и инварианты
- Вход / Выход: `<InContract>` → `<OutContract>`
- Функции верхнего уровня: `<prepare / step / run / pack>`
- Зависимости: `core` (см. `ALLOWED_BLOCK_DEPS` в `tests/test_architecture.py`)
1. `<доменные инварианты, идемпотентность, причинность, границы>`
2. `<запрет БД/сетевого I/O и subprocess в PURE_BLOCKS>`
3. `<источники параметров: core/constants.py или *Params с тегами>`

## Проверка
```bash
.venv/bin/pytest tests/<block> tests/test_architecture.py tests/test_docs.py -q
.venv/bin/pytest -v
```

## Критерии приёмки
- `<контрактные / числовые / формальные критерии>`

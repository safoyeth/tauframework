# Журнал разработки `tau-framework` (DEVLOG)

Здесь последовательно фиксируется каждый шаг создания фреймворка.

---

## Шаг 1 — Инициализация проекта, 7 слоёв и Уровень 0 (Фундамент + Tau Studio)
**Дата:** 2026-12-18

### Что сделано
1. Создан независимый Python-пакет `tau-framework` (`pyproject.toml`, `src/tau/`, `tests/`) и подключён GitHub-репозиторий `https://github.com/safoyeth/tauframework.git` (ветка `main`).
2. Заложена **7-слойная архитектура Tau**:
   - **Слой 1 — `TauDecorator`** (`src/tau/decorator/`): `TauThemeEngine` (единый компилятор QSS + покомпонентные переопределения + `custom.qss`/`custom.css` + сохранение/загрузка JSON/YAML) и `TauDecorator` (динамические свойства Qt без конфликтов PyQt6/SIP).
   - **Слой 2 — `TauAnimator`** (`src/tau/animator/`): декларативные пресеты `TauAnimationPreset` с множителем `intensity` и подключаемый `eventFilter`-контроллер.
   - **Слой 3 — `TauCompositor`** (`src/tau/compositor/`): `TauSoundEngine` (синтез PCM/WAV через `numpy` или чистый Python + пул `QAudioSink`) и миксин `TauCompositor`.
   - **Слой 4 — `TauOrchestrator`** (`src/tau/orchestrator/`): чистый `object`-миксин для стейт-машин и подписок на состояния.
   - **Слой 5 — `TauCombinator`** (`src/tau/combinator/`): базовый контейнер для сборки составных виджетов из именованных слотов.
   - **Слой 6 — `TauDataMediator`** (`src/tau/data_mediator/`): реактивный посредник между `FluxMonad`, `pandas`, списками и виджетами/бейджами (`TauBadgeBinding`).
   - **Слой 7 — `TauInspector`** (`src/tau/inspector/`):
     - `validator`: проверка контрастности тем (WCAG AA) и regex-валидация полей;
     - `generator`: генерация чистых Python-модулей и спецификаций `.taucomp.json`;
     - `xray`: живой рентген дерева виджетов и их `tau`-свойств (`Ctrl+Shift+I`).
3. Реализован **Уровень 0 (Фундамент)**:
   - `TauFontRegistry`, `TauTypographyRole`, `TauTypographyScale` (шкала `display..mono`, загрузка `.ttf/.otf`);
   - 5 изолированных гайдлайнов дизайн-систем: **Material 3**, **Glass**, **Fluent 2**, **Cupertino**, **Enterprise Compact** (светлая и тёмная темы);
   - `TauIconEngine` (кэш иконок `qtawesome`);
   - первые фундамент-виджеты: `TauSurface`, `TauLabel`, `TauDivider`.
4. Создана первая версия **`Tau Studio`** (`tau-studio` / `python -m tau.studio`):
   - вкладка «Типографика и шрифты»;
   - вкладка «Конструктор тем & Custom QSS» с живым WCAG-отчётом;
   - вкладка «Sound Lab» (синтез и сохранение WAV);
   - вкладка «Генератор (New → Atom)» на базе `TauInspector.generator`;
   - вкладка «X-Ray Инспектор».
5. Написаны и пройдены автотесты `tests/test_level0_foundation.py`.

### Следующий шаг (Шаг 2)
- Уровень 1 (Базовые атомы): `TauBadge`, `TauChip`, `TauButton`, `TauIconButton`, `TauSwitch`, `TauSlider` + добавление интерактивной витрины (Gallery) в `Tau Studio`.

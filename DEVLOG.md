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

---

## Шаг 1.5 — Локальный ReadTheDocs (Sphinx Alabaster) и стандарт документирования
**Дата:** 2026-12-18

### Что сделано
1. Настроен Sphinx с классической темой **Alabaster** (в стиле документации Python `requests` / `Flask`) и поддержкой `autodoc`, `napoleon`, `viewcode` и `myst-parser`:
   - добавлены файлы `docs/conf.py`, `docs/index.rst`, `docs/architecture.rst`, `docs/studio.rst`, `docs/api.rst`, `docs/devlog.rst` и `.readthedocs.yaml`;
   - добавлены optional-зависимости `[docs]` в `pyproject.toml`.
2. Добавлен скрипт `scripts/serve_docs.sh` для пересборки HTML и локального запуска сервера документации (`http://127.0.0.1:8088/`).
3. Расширены Google-style docstrings в модулях ядра (`typography`, `theme_engine`, `decorator`, `data_mediator`).
4. Закреплены правила проекта: подробное комментирование кода и полное отсутствие эмодзи в коде, документации и журнале.
5. Документация собрана в `docs/_build/html`, все автотесты (`pytest`) пройдены.

---

## Шаг 2 — Уровень 1 (Базовые атомы), первый комбинатор, 5 отличимых дизайн-систем и пакеты `.tautheme`
**Дата:** 2026-12-18

### Что сделано
1. Усилены гайдлайны 5 дизайн-систем (`src/tau/foundation/tokens.py`, `src/tau/decorator/theme_engine.py`):
   - добавлены официальные ссылки на документацию (`guideline_url`) и рекомендуемые шрифты (`recommended_fonts`) для Material 3, Glass, Fluent 2, Cupertino и Enterprise Compact;
   - каждой дизайн-системе заданы собственные фирменные цвета, геометрия и отличительные QSS-правила (кнопки-капсулы Material 3, градиент и полупрозрачные карточки Glass, нижний акцентный бордер Fluent 2, сегментированные табы Cupertino, плотная сетка Enterprise);
   - реализован экспорт/импорт переносимых пакетов тем `.tautheme` (ZIP: `theme.json`, `compiled.qss`, `custom.qss`, `custom.css` и зарегистрированные пользовательские файлы шрифтов из `fonts/`).
2. Реализованы базовые атомы Уровня 1 (`src/tau/widgets/atoms.py`):
   - `TauBadge` (с реактивной привязкой к `TauDataMediator`);
   - `TauChip` (выбор, удаление, иконка, озвучка);
   - `TauButton` (варианты, формы, размеры, иконки, режим `icon_only`, `TauAnimator`, `TauCompositor`);
   - `TauIconButton` (переключение иконок по состоянию `active`);
   - `TauSwitch` (плавная анимация бегунка через `QPropertyAnimation`);
   - `TauSlider` (базовый кастомный слайдер — будущий предок `EggSlider`).
3. Реализован первый комбинатор (`src/tau/widgets/combinators.py`):
   - `TauButtonPanel` (набор кнопок + правая кнопка сворачивания в квадраты с иконками и звуками `collapse`/`expand`).
4. Расширена `Tau Studio` (8 вкладок): добавлены **Gallery (Атомы)**, **Animation Lab**, **Combinator & Data Sandbox**, кнопка перехода к официальному гайдлайну дизайн-системы и кнопка экспорта `.tautheme`.
5. Обновлена документация Sphinx Alabaster, скопирован актуальный план рефакторинга в `docs/REFACTORING_PLAN.md`, добавлены автотесты `tests/test_level1_atoms_and_combinators.py`.

### Следующий шаг (Шаг 3)
- Уровень 2 (Составные поля ввода в стиле MUI): `TauTextField` (`outlined` с плавающим заголовком / `filled` / `standard`, слоты иконок, helper/error текст), `TauSearchField`, `TauPasswordField`, `TauSelectField` и `TauTabsWithBadges`.

---

## Шаг 3 — Уровень 2 (MUI-поля ввода, `TauTabsWithBadges`), исправление тёмной темы, круглые кнопки и переключатель звука
**Дата:** 2026-12-18

### Что сделано
1. Исправлены замечания по UI и темам (`src/tau/decorator/theme_engine.py`, `src/tau/widgets/atoms.py`):
   - в `TauThemeEngine.compile_qss()` добавлены стили для `QScrollArea`, внутренних контейнеров прокрутки, `QTabWidget::pane`, `QComboBox QAbstractItemView` и `QCheckBox` — при переключении на тёмную тему больше не остаётся светлых областей;
   - `TauChip` автоматически перекрашивает иконку при смене темы;
   - `TauButton(shape="round")` автоматически выставляет квадратные габариты (`h x h`) для идеального круга; в генераторе `TauInspector.generator` добавлены параметры `default_variant` и `default_shape`.
2. Реализованы составные поля ввода Уровня 2 (`src/tau/widgets/inputs.py`):
   - `TauTextField` (`outlined`, `filled`, `standard`, слоты иконок слева/справа, helper/error текст и встроенная regex-валидация через `TauInspector.validator`);
   - `TauSearchField` (иконка поиска, очистка, сигнал `searchSubmitted`);
   - `TauPasswordField` (переключатель видимости пароля);
   - `TauSelectField` (выпадающий список с заголовком и подсказкой).
3. Реализован виджет навигации с данными (`src/tau/widgets/navigation.py`):
   - `TauTabsWithBadges` — вкладки с настраиваемым горизонтальным/вертикальным стеком `TauBadge` и прямой реактивной привязкой `attach_mediator_badges(...)` к `TauDataMediator`.
4. Обновлена `Tau Studio`: добавлен глобальный переключатель звука в шапке, секции Уровня 2 и круглая кнопка в Gallery, а также выбор `variant`/`shape` в Генераторе.
5. Добавлены тесты `tests/test_level2_inputs_and_tabs.py` и обновлена документация Sphinx Alabaster.

### Следующий шаг (Шаг 4)
- Уровень 3 (Обратная связь и контейнеры): `TauCard`, `TauAlert`, `TauToast`, `TauDialog` (`Confirm / Prompt`), `TauDrawer` (выезжающая шторка) и `TauTableView` с `TauDataMediator` / делегатами.

---

## Шаг 4 — Интерактивный `TauWorkbench` (Конструктор виджетов по 7 слоям + Моя библиотека Tau)
**Дата:** 2026-12-18

### Что сделано
1. Расширен `TauComponentBlueprint` и `TauGenerator` (`src/tau/inspector/generator.py`):
   - добавлены полные параметры всех слоёв (текст, иконки `icon_name`/`active_icon_name`, `icon_only`, размеры `width_px`/`height_px`, `border_radius`, кастомные цвета, QSS, эффекты клика, звуки `TauCompositor`, `checkable`, пользовательские сигналы `pyqtSignal`);
   - добавлены `list_library()` и `load_component_class()` для динамической подгрузки (hot-reload) сохранённых виджетов.
2. Создан интерактивный станок **`TauWorkbench`** (`src/tau/studio/workbench.py`) и установлен главной вкладкой №1 в `Tau Studio`:
   - слева: выбор сырого базового Qt-виджета (`QPushButton`, `QLineEdit`, `QLabel`, `QSlider`, `QCheckBox`, `QFrame`) и список **«Моя библиотека Tau»** (все сохранённые вами компоненты);
   - в центре: **Живая сцена (Live Stage)** для мгновенного тестирования кликов, звуков и анимаций + поле имени класса (например, `TauRoundButton`) + кнопка сохранения в библиотеку + живой Python-код и лог событий;
   - справа: панель 7 слоёв (**1. Decorator**, **2. Animator**, **3. Compositor**, **4. Orchestrator & Data**) с мгновенным обновлением виджета на сцене.
3. Добавлен сквозной автотест `tests/test_step4_workbench.py` (создание `TauRoundButton` 48x48 из `QPushButton`, сохранение в библиотеку, динамический импорт и инстанцирование).

---

## Шаг 5 — Метафреймворк-возможности `TauWorkbench`: градиенты, QSS по состояниям, триггерные анимации, пикер иконок и Qt Signals/Slots/Wiring
**Дата:** 2026-12-18

### Что сделано
1. Апгрейд слоя `TauAnimator` (`src/tau/animator/animator.py`):
   - добавлены раздельные пресеты на триггеры `hover_preset`, `click_preset`, `show_preset`;
   - реализованы эффекты `fade`, `pulse`, `glow` (`QGraphicsDropShadowEffect`), `lift` и `shake` с автоматической обработкой `Enter`/`Leave`/`MouseButtonPress`/`Show` через `eventFilter`.
2. Апгрейд `TauComponentBlueprint` и `TauGenerator` (`src/tau/inspector/generator.py`):
   - добавлены `TauGradientSpec` (`qlineargradient` / `qradialgradient`), `TauStateQssSpec` (`:normal`, `:hover`, `:pressed`, `:checked`, `:disabled`, `:focus`), `TauSlotSpec` (`@pyqtSlot`) и `TauWiringRule` (`сигнал -> слот / sound:... / anim:...`);
   - добавлена поддержка универсальных иконок: `qtawesome`, стандартных иконок Qt (`qt:SP_*`) и локальных `.svg`/`.png`.
3. Создан визуальный пикер иконок `TauIconPickerDialog` (`src/tau/studio/icon_picker.py`) с поиском по `QtAwesome`, `QStyle.StandardPixmap` и выбором файла.
4. Расширен `TauWorkbench` (`src/tau/studio/workbench.py`): конструктор градиентов, редактор QSS по псевдосостояниям, раздельный редактор анимаций `hover/click/show`, автоматическая интроспекция нативных Qt-сигналов через `QMetaObject`, редакторы пользовательских слотов и связей (`Wiring`), а также отдельная вкладка предпросмотра скомпилированного QSS.
5. Добавлен сквозной тест `tests/test_step5_metaframework.py` и обновлена документация Sphinx Alabaster.






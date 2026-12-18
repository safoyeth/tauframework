# План модульного рефакторинга Huevo v3 (`tau-framework` + `Tau Studio` + `huevo-core` + Независимые плагины)

> [!IMPORTANT]
> Этот документ — **проектный план (пункт №52)** без внесения изменений в код.
> Стартовая точка рефакторинга — создание независимого пакета **`tau-framework`** (библиотека переиспользуемых компонентов уровня MUI для PyQt6 + QtAwesome, объединяющая наработки `Huevo` и `../fcmk`) вместе с приложением-песочницей **`Tau Studio`** для обкатки компонентов, тем, анимаций и звуков.

---

## 1. Общая карта экосистемы

```mermaid
flowchart TB
    subgraph TAU["tau-framework (Отдельный пакет, переиспользуемый в Huevo, FCMK и др.)"]
        T_CORE["5 слоёв Tau:<br/>Decorator · Animator · Compositor · Orchestrator · Combinator"]
        T_THEME["Theme Engine<br/>Токены JSON/YAML + QSS компилятор + Custom QSS/CSS"]
        T_LIB["MUI-каталог компонентов<br/>Inputs · Data Display · Feedback · Surfaces · Navigation"]
        T_STUDIO["Tau Studio (Песочница / Storybook)<br/>Gallery · Theme Builder · Animation/Shader Lab · Sound Lab · Combinator Sandbox"]
    end

    subgraph CORE["huevo-core (Лёгкое ядро браузера)"]
        WM["Shell: Window / Tabs / Zen Dock / Omnibox"]
        WE["WebEngine Runtime + WebCompat Engine"]
        CONTRIB["Contribution Registry<br/>Меню / Хоткеи / Настройки / Команды"]
        DATA["Data Manager<br/>SQLite WAL + Квоты + Бэкап + Инспектор"]
        BUS["Core IPC & EventBus (Local Socket / JSON-RPC)"]
        REG["Plugin Registry & Watchdog"]
    end

    subgraph SDK["huevo-sdk (Общий контракт)"]
        API["BrowserAPI / TabAPI / UIAPI / SettingsAPI / StorageAPI / BusAPI"]
    end

    subgraph PLUGINS["Независимые плагины-утилиты"]
        P_FCMK["fcmk-suite (#42)<br/>ТМК + ФТМС + 1С + СИС + ВСОД + Больницы + График + Writer/КЛАДР"]
        P_MAX["huemax-service<br/>Очередь, аккаунты Max, планировщик"]
        P_AI["ai-suite<br/>local-llm-chat + browser-agent + ocria"]
        P_DOC["office-viewer<br/>Univer + OOXML + PDF"]
        P_NET["heavensocks-daemon<br/>SOCKS5 Bridge + PAC"]
        P_PIM["pim-tools<br/>ContactBook + Snippets + CloudNotify"]
    end

    TAU --> CORE
    TAU --> PLUGINS
    CORE <--> SDK
    SDK <--> P_FCMK
    SDK <--> P_MAX
    SDK <--> P_AI
    SDK <--> P_DOC
    SDK <--> P_NET
    SDK <--> P_PIM
```

---

## 2. `tau-framework`: архитектура и MUI-каталог компонентов

### 2.1. Семь слоёв Tau (без конфликтов PyQt6/SIP)
Чтобы избежать конфликтов множественного наследования `QObject` в PyQt6 и «взрыва классов» (`5 цветов x 3 формы x 3 контента`), в `tau-framework` используется модель **«тонкие базовые виджеты + динамические свойства Qt + подключаемые поведенческие модули (композиция)»**:

1. **`tau.decorator` (`TauDecorator`, `TauThemeEngine`)** — визуальные варианты (`variant`, `shape`, `size`, `density`) через `setProperty(...)`, единый компилятор QSS, 5 изолированных гайдлайнов дизайн-систем (`Material 3`, `Glass`, `Fluent 2`, `Cupertino`, `Enterprise Compact`) и экспорт/импорт пакетов `.tautheme` со шрифтами, `custom.qss` и `custom.css`.
2. **`tau.animator` (`TauAnimator`)** — подключаемые `QObject`-фильтры событий (`Ripple`, `HoverLift`, `Fade`, `Slide`, `Glitch`, GLSL-шейдеры `Burn`/`Poof`/`Dissolve` на `QOpenGLWidget` с авто-фоллбэком на `QPropertyAnimation` в `safe_gpu`). Пресеты хранятся декларативно в JSON/YAML с множителем `intensity`.
3. **`tau.compositor` (`TauCompositor`, `TauSoundEngine`)** — синглтон `TauSoundEngine` (генерация PCM/WAV через `numpy` + `wave`, кэш и пул `QAudioSink`/`QSoundEffect`, глобальная громкость и mute).
4. **`tau.orchestrator` (`TauOrchestrator`)** — миксины/контроллеры (наследники строго `object`), управляющие стейт-машинами и кастомными сигналами, вызывая контрактные методы декоратора/аниматора/композитора.
5. **`tau.combinator` (`TauCombinator`)** — составные панели и виджеты, где поведение одних дочерних атомов декларативно управляется другими.
6. **`tau.data_mediator` (`TauDataMediator`, `TauBadgeBinding`)** — реактивный посредник между `FluxMonad`, `pandas.DataFrame`, `QAbstractItemModel` / SQLite и UI-компонентами (бейдж-счётчики, таблицы, делегаты).
7. **`tau.inspector` (`TauInspector`)** — единый фасад контроля качества и мета-инструментов:
   - `TauInspector.validator` — проверка контрастности тем (WCAG AA) и валидация форм;
   - `TauInspector.generator` — генерация чистых Python-модулей, `.taucomp.json` и тестов;
   - `TauInspector.xray` — живой DevTools-инспектор дерева виджетов (`Ctrl+Shift+I`).

Документация ведётся в формате **Sphinx Alabaster** (локальный ReadTheDocs в стиле `requests`) с подробными docstrings и журналом `DEVLOG.md`, без эмодзи.

### 2.2. Каталог компонентов (MUI-стиль + инвентаризация `Huevo` и `../fcmk`)

| Группа (как в MUI) | Компоненты `tau-framework` | Откуда мигрируют (`Huevo` / `../fcmk`) и примеры потомков |
|---|---|---|
| **Inputs** | `TauButton`, `TauIconButton`, `TauButtonGroup`, `TauSwitch`, `TauCheckbox`, `TauRadio`, `TauSlider`, **`TauTextField`** (MUI `outlined`/`filled`/`standard` с анимированным floating label, start/end слотами, helper/error текстом), **`TauSearchField`**, **`TauPasswordField`**, **`TauSelectField`**, **`TauAutocompleteField`** (с чипами-тегами), **`TauMultilineField`**, `TauSegmentedControl`, `TauDatePicker` | `Huevo`: `switch.py`, `switcher_widget.py`, `line_edit_context_menu.py`, `egg_loading_overlay` (`EggSlider` → потомок `TauSlider`); `fcmk`: `switch.py`, `view_mode_switcher.py`, `search_mode_switcher.py` |
| **Data Display** | `TauBadge`, `TauChip`/`TauPill`, `TauAvatar`, `TauTooltip`, `TauDivider`, `TauTableView` (с делегатами пилюль, фильтрацией и `PandasModel`), `TauTreeView`, `TauList`, `TauCard`, `TauNotificationCard`, `TauRichTextView` | `Huevo`: `custom_table_view.py`, бейджи/делегаты ТМК; `fcmk`: `table_view.py`, `pandas_model.py`, `notification_card.py`, `custom_text_browser.py` |
| **Feedback** | `TauToast`/`TauSnackbar`, `TauAlert`, `TauDialog` (`Confirm`, `Prompt`, `Auth`, `Help`), `TauBackdrop`, `TauProgress` (`Linear`, `Circular`), `TauSplashScreen`, `TauSkeleton` | `Huevo`: `message_dialog.py`, `themed_confirm_dialog.py`, `backdrop_overlay.py`, `service_help_dialog.py`, `egg_splash.py` (`EggSplash` → потомок `TauSplashScreen`); `fcmk`: `auth_dialogs.py`, `splash_screen.py`, `service_help_dialog.py` |
| **Surfaces & Layout** | `TauSurface`/`TauPaper`, `TauAccordion`, `TauAppBar`, `TauActionBar`, `TauCollapsibleBar`, `TauDrawer` (боковая/нижняя шторка), `TauFloatingDock`, `TauWorkspaceArea` (вкладки / мозаика / MDI) | `Huevo`: `action_bar.py`, `collapsible_tool_bar.py`, `macos_dock.py` (на базе `TauFloatingDock`); `fcmk`: `action_bar.py`, `collapsible_tool_bar.py`, `notification_drawer.py`, `hybrid_area.py`, `hybrid_window.py`, `dock_manager_dialog.py` |
| **Navigation** | `TauTabs`, `TauMenu`, `TauBreadcrumbs`, `TauPagination`, `TauStepper`, `TauFlyingLineWithControls` (плавающая командная/адресная строка), `TauSpeedDial` (веерный стек действий), `TauWindowSwitcher`, `TauNotificationBell` | `Huevo`: `themed_menu.py`, `zen_omnibox.py` (потомок `TauFlyingLineWithControls`), `bookmarks_bar.py` (веер на базе `TauSpeedDial`), `tab_switcher_overlay.py`; `fcmk`: `window_switcher.py`, `notification_bell_widget.py` |
| **Effects & Shaders** | `TauRippleEffect`, `TauGlitchEffect`, `TauPoofEffect`, `TauBurnShaderEffect`, `TauTabTransition` | `Huevo`: `shader_animations.py`, `poof_animation.py`, `tab_animations.py` |

> [!TIP]
> **Принцип наследования**: специфичные виджеты приложений становятся тонкими потомками или конфигурациями `tau`:
> - `EggSlider(TauSlider)` / `EggSplash(TauSplashScreen)`
> - `ZenOmnibox(TauFlyingLineWithControls)`
> - `BookmarksFanStack(TauSpeedDial)`
> - `NotificationDrawer(TauDrawer)`
> - `MacOsDock(TauFloatingDock)`

---

## 3. `Tau Studio` — саморазвивающаяся студия-генератор (Bootstrapped IDE для `tau-framework`)

Отдельное десктопное приложение (`python -m tau.studio`), **построенное на компонентах самого `tau-framework` (bootstrapping / dogfooding)**. Любое улучшение атома, темы или анимации сразу проверяется на самой студии, а сложные виджеты и окна собираются пошагово из уже существующих элементов.

### Мастер создания (`New → ...`) и генерация кода
Через меню **`File → New`** можно создавать и **горячо подгружать в песочницу (`hot-reload`)** новые сущности:
- **`New → Atom (TauWidget)`** — выбор базового Qt-виджета (`QPushButton`, `QLineEdit`, `QSlider`, ...), имени (`Tau...`), пропсов (`variant`, `shape`, `size`), подключаемых слоёв (`Decorator / Animator / Compositor / Orchestrator`), кастомных **сигналов и слотов**.
- **`New → Combinator / Window / Dialog`** — визуальная сборка составного виджета или сложного окна (Header / Sidebar / Workspace / Drawer / Dock / StatusBar) из существующих `Tau`-компонентов + **редактор связей (Signals & Slots Wiring)**: настройка правил вида *«сигнал `toggle_btn.clicked` → оркестратор `toggle_expand()` → анимация `collapse` + звук `click`»*.
- **`New → Design System / Theme`** — клонирование и кастомизация дизайн-системы.
- **`New → Animation / Shader / Sound`** — создание новых пресетов эффектов и звуков.

Каждый сгенерированный компонент сохраняется как **чистый, читаемый Python-модуль + декларативная спецификация (`.taucomp.json`) + карточка в Gallery + заготовка pytest-теста**, без «мусорного» кода.

| Раздел `Tau Studio` | Возможности |
|---|---|
| **1. Component Gallery (Storybook)** | Дерево всех компонентов (`Inputs / Data Display / Feedback / Surfaces / Navigation / Windows`), живой стенд с панелью свойств, инспектор сигналов/слотов в реальном времени и генерация Python-сниппета. |
| **2. Widget & Window Builder (Generator)** | Мастер `New → Atom / Combinator / Window`, визуальная сборка дерева виджетов, объявление `pyqtSignal`/`pyqtSlot`, граф/таблица связей (Wiring), генерация Python-кода и мгновенный `hot-reload` в песочнице. |
| **3. Design System & Theme Builder** | Выбор и кастомизация дизайн-системы (**Material 3 / Fluent 2 / Cupertino macOS / JetBrains Enterprise / Glass / Cyberpunk / 1C-Style** и др.), редактор токенов, покомпонентные переопределения, live-редактор `custom.qss` / `custom.css` и экспорт `.tautheme`. |
| **4. Animation & Shader Lab** | Настройка `duration`, `intensity`, кривых `QEasingCurve`, редактор ключевых кадров (fade/ripple/glitch) и GLSL-шейдеров (`burn`, `poof`, `dissolve`) с живым проигрыванием на тестовом окне/кнопке. |
| **5. Sound Lab (Compositor)** | Синтезатор интерфейсных звуков на `numpy` (частота, длительность, форма волны, огибающая ADSR/Хэннинга, гармоники), осциллограмма, прослушивание и экспорт в WAV-библиотеку. |
| **6. Stress & Benchmark Sandbox** | Стресс-тест переключения тем и дизайн-систем на 100+ виджетах с замером времени перерисовки (мс) и проверкой отсутствия фризов. |

---

## 4. Движок тем и встроенный Конструктор тем (`tau.theme` + `TauThemeDesigner`)

Движок тем **и сам визуальный редактор тем (`TauThemeDesigner`)** встроены прямо в `tau-framework`: их можно открывать как в `Tau Studio`, так и напрямую из любого приложения на `tau` (например, из `huevo://settings → Внешний вид → Конструктор тем`).

### 3 уровня кастомизации темы + Мульти-стилевая система (Design Systems)
Тема в `tau-framework` разделена на **Design System (геометрия + физика анимаций + стиль контролов)** × **Color Scheme (палитра)**, что позволяет одной кнопкой переключать не только светлую/тёмную палитру, но и всю дизайн-систему (**Material 3 / Fluent 2 / Cupertino / Enterprise Compact / Glass / Custom**):

1. **Глобальные дизайн-токены (`theme.json`)**: палитра (`bg`, `surface`, `surface_elevated`, `text`, `text_muted`, `border`, `accent`, `success`, `warning`, `error`, `info`), типографика (шрифт, размеры, жирность), геометрия (радиусы `xs..full`, плотность `compact/comfortable/spacious`, тени/рамки), выбранная дизайн-система.
2. **Покомпонентные переопределения (`components` в `theme.json`)**: индивидуальная настройка любого компонента (`TauButton`, `TauTextField`, `TauSwitch`, `TauTableView`, `TauFlyingLineWithControls` и др.) — цвета состояний (`normal/hover/pressed/focus/disabled`), радиус, высота, шрифт, привязанная анимация (тип, длительность, кривая, интенсивность) и звук (на hover/click/toggle/error).
3. **Сырой код поверх всего**: `custom.qss` (для Qt-оболочки) и `custom.css` (для веб-страниц и `huevo://`).

Пакет темы (`themes/<id>/` или архив `.tautheme`):
- `theme.json` — токены + покомпонентные переопределения;
- `base.qss.tmpl` — базовый QSS-шаблон с переменными;
- `custom.qss` — пользовательский QSS;
- `custom.css` — пользовательский CSS для веба;
- `animations.json` — пресеты `TauAnimator`;
- `sounds/` — WAV-пресеты `TauCompositor`.

**Устранение фризов при смене темы**: один скомпилированный `qApp.setStyleSheet(...)` + кэш иконок `(name, color, size)` + ленивое обновление неактивных вкладок (`_theme_dirty = True`).

---

## 5. `huevo-core`: расширяемость плагинов, Data Manager и WebCompat

1. **`ContributionRegistry` (из `plugin.toml` в общие настройки)**:
   - Плагины декларативно регистрируют пункты меню (`main_menu`, `tab_context`, `page_context`, `dock`, `toolbar`), горячие клавиши (`keybindings` с проверкой конфликтов в `huevo://shortcuts`), команды палитры (`Ctrl+K`) и JSON-Schema разделы настроек (авторендер в едином `huevo://settings` с глобальным поиском).
2. **`StorageService` и `Data Manager` (`huevo://settings → Данные`)**:
   - Единая структура `data/core.db`, `data/profiles/<name>/`, `data/themes/`, `data/plugins/<id>/<id>.db` (SQLite WAL).
   - Дашборд объёмов по ядру/профилям/плагинам, точечная очистка кэша/кук/БД, встроенный read-only инспектор SQLite + `VACUUM`, единый экспорт/импорт снапшота `.huevobackup`.
3. **`WebCompat Engine` (`huevo_core/web_compat/`)**:
   - Честный UA + Client Hints = реальная версия Chromium (`qWebEngineChromiumVersion()`), HTTP/3 (QUIC), WebGL/WebGPU/WASM/ServiceWorker.
   - Декларативный `compat_rules.json` (современные SPA/облачные офисы, ведомственные порталы 1С/ФТМС/СИС, legacy windows-1251) вместо хардкода в `browser_window.py`.
4. **Независимые плагины-утилиты и ФЦМК (#42)**:
   - Тяжёлые сервисы (`heavensocks-daemon`, `ai-runtime`, `fcmk-worker`, `huemax-worker`, `office-converter`) вынесены в отдельные процессы (JSON-RPC по локальному сокету).
   - Консолидация `tmk`, `ftms`, `1c`, `sis/vsod`, `work_schedule`, `kladr`, `writer` в единый пакет `plugins/fcmk` с общей `fcmk.db`.

---

## 6. Поэтапный план реализации (начинаем с `tau-framework` + `Tau Studio`)

1. **Фаза 1 — Каркас `tau-framework` + `Tau Studio` (MVP, 2 недели)**
   - Создать отдельный репозиторий/пакет `../tau-framework` (устанавливается как editable-пакет в `Huevo` и `fcmk`).
   - Реализовать 5 слоёв (`decorator`, `animator`, `compositor`, `orchestrator`, `combinator`) и `ThemeEngine` (JSON-токены + компилятор QSS + `custom.qss`/`custom.css`).
   - Запустить `Tau Studio` с 5 вкладками (Gallery, Theme Builder, Animation/Shader Lab, Sound Lab, Combinator Sandbox).
2. **Фаза 2 — Наполнение MUI-библиотеки `tau-framework` (2–3 недели)**
   - Перенести и обобщить виджеты из `Huevo` и `../fcmk` (`TauButton`, `TauSwitch`, `TauSlider`, `TauTextField`, `TauSelect`, `TauTableView`, `TauBadge`, `TauChip`, `TauDialog`, `TauToast`, `TauDrawer`, `TauFloatingDock`, `TauFlyingLineWithControls`, `TauSpeedDial`, `TauWorkspaceArea` и др.).
   - Обкатать каждый компонент, тему, анимацию и звук в `Tau Studio` + покрыть тестами.
3. **Фаза 3 — Переход `huevo-core` на `tau-framework` + `huevo-sdk` + `ContributionRegistry` + `WebCompat` (2–3 недели)**
   - Перевести оболочку Huevo на `tau-framework` (убрать фризы смены тем, подключить Custom QSS/CSS).
   - Ввести `CoreContext`, `EventBus`, `ContributionRegistry` и `WebCompat Engine`.
4. **Фаза 4 — `Data Manager` и вынос тяжёлых сервисов в процессы (2–3 недели)**
   - Вынести `heavensocks` и `ai-runtime` в отдельные процессы (JSON-RPC).
   - Реализовать `StorageService` и `huevo://settings → Данные` (объёмы, очистка, `.huevobackup`).
5. **Фаза 5 — Слияние ФЦМК (#42), перевод остальных плагинов и чистка ядра (2–3 недели)**
   - Собрать `plugins/fcmk` с `fcmk.db`, перевести `huemax`/`pim`/`office` на `plugin.toml`, удалить старые прямые зависимости из `browser_window.py`.

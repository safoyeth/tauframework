# Tau Framework (`tau-framework`)

Модульный 7-слойный UI-фреймворк поверх **PyQt6 + QtAwesome** с изолированными дизайн-системами (*Material 3, Glass, Fluent 2, Cupertino, Enterprise*), поддержкой **Custom QSS/CSS**, реактивной привязкой данных (`FluxMonad` / `pandas`) и встроенной песочницей-генератором **Tau Studio**.

## Архитектура: 7 слоёв Tau

1. **`TauDecorator`** (`tau.decorator`) — внешний вид, типографика, дизайн-системы, токены, глобальный компилятор QSS + `custom.qss`/`custom.css`.
2. **`TauAnimator`** (`tau.animator`) — плавные переходы (`QPropertyAnimation`), JSON-пресеты с множителем `intensity` и GLSL-шейдеры.
3. **`TauCompositor`** (`tau.compositor`) — интерфейсные звуки (синтез на `numpy` + `wave`, кэш и пул `QAudioSink`).
4. **`TauOrchestrator`** (`tau.orchestrator`) — поведение, стейт-машины, сигналы и слоты (`object`-миксины без конфликтов PyQt6/SIP).
5. **`TauCombinator`** (`tau.combinator`) — сборка составных виджетов и сложных окон из атомов.
6. **`TauDataMediator`** (`tau.data_mediator`) — реактивная связь виджетов/бейджей/таблиц с `FluxMonad`, `pandas`, `QAbstractItemModel` и коллекциями.
7. **`TauInspector`** (`tau.inspector`) — контроль качества и мета-инструменты:
   - `tau.inspector.validator` — валидация полей/форм, схем тем и контрастности WCAG;
   - `tau.inspector.generator` — генерация чистых Python-модулей, `.taucomp.json`, карточек Gallery и pytest-заготовок;
   - `tau.inspector.xray` — живой DevTools-инспектор виджетов (`Ctrl+Shift+I`).

## Быстрый старт

```bash
uv venv && source .venv/bin/activate
uv pip install -e ".[all]"
tau-studio   # или python -m tau.studio
```

История всех шагов разработки ведётся в [DEVLOG.md](DEVLOG.md).

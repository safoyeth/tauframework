Архитектура: 7 слоёв Tau
========================

В основе ``tau-framework`` лежат Уровень 0 (фундамент: типографика, шрифты,
токены, дизайн-системы и иконки) и 7 независимых слоёв.

Семь слоёв
----------

1. **TauDecorator** (``tau.decorator``)
   Управляет внешним видом через Qt dynamic properties (``tauVariant``,
   ``tauShape``, ``tauSize``, ``tauComponent``) и единый глобальный компилятор
   QSS в ``TauThemeEngine``. Такой подход исключает синхронные фризы при
   переключении тем.

2. **TauAnimator** (``tau.animator``)
   Подключаемый ``QObject``-контроллер эффектов на базе ``eventFilter`` и
   ``QPropertyAnimation``. Параметры хранятся декларативно в
   ``TauAnimationPreset`` с множителем интенсивности ``intensity``.

3. **TauCompositor** (``tau.compositor``)
   Единый звуковой движок ``TauSoundEngine`` (синтез коротких PCM-сигналов
   через ``numpy`` с фоллбэком на стандартную библиотеку, экспорт в WAV,
   воспроизведение через ``QAudioSink``) и миксин ``TauCompositor``.

4. **TauOrchestrator** (``tau.orchestrator``)
   Миксин стейт-машины и подписок на внутренние состояния виджета. Наследуется
   строго от ``object``, что гарантирует отсутствие конфликтов MRO и SIP в PyQt6.

5. **TauCombinator** (``tau.combinator``)
   Контейнер-композитор (наследник ``TauOrchestrator``, ``TauCompositor`` и
   ``QFrame``), объединяющий атомы в сложные виджеты и окна через реестр
   именованных слотов.

6. **TauDataMediator** (``tau.data_mediator``)
   Реактивный посредник между источниками данных (``FluxMonad``,
   ``pandas.DataFrame``, коллекции Python) и UI-компонентами. Поддерживает
   декларативные правила вычисления бейджей ``TauBadgeBinding``.

7. **TauInspector** (``tau.inspector``)
   Объединяет три подсистемы контроля качества и разработки:

   - ``TauInspector.validator`` — проверка контрастности тем (WCAG AA) и
     валидация полей ввода;
   - ``TauInspector.generator`` — генерация чистого Python-кода компонентов и
     файлов спецификаций ``.taucomp.json``;
   - ``TauInspector.xray`` — диагностический рентген дерева виджетов и их
     свойств в реальном времени.

Изолированные дизайн-системы
----------------------------

Фреймворк поставляется с 5 базовыми гайдлайнами (``BUILTIN_DESIGN_SYSTEMS``):

- ``material3`` — Material 3 (MUI);
- ``glass`` — Glass (полупрозрачные поверхности);
- ``fluent2`` — Fluent 2 (Windows 11);
- ``cupertino`` — Cupertino (macOS HIG);
- ``enterprise`` — Enterprise Compact.

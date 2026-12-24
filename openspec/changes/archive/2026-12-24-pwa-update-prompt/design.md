## Context

Клиент собирается с `VitePWA` (`injectRegister: 'script-defer'`, режим по умолчанию `autoUpdate` не задан явно). Регистрацию делает сгенерированный `registerSW.js`, интерфейса обновления нет. Стили задают токены в `src/styles/themes.css`, кнопки — `ui/primitives/Button`. Корень приложения — `src/main.tsx`. Слои клиента описаны в frontend skill: UI в `src/ui`, без обращений к API.

## Goals / Non-Goals

**Goals:** уведомление и обновление по подтверждению, проверка новых версий, тесты.

**Non-Goals:** офлайн-баннер, Ant Design, нижняя панель, смена манифеста, `globPatterns`, `navigateFallbackDenylist`, кэширование API, backend.

## Decisions

1. **`registerType: 'prompt'` и `injectRegister: false`.** В режиме prompt плагин не добавляет `skipWaiting`/`clientsClaim`, новый worker остаётся в waiting. `injectRegister: false` убирает `registerSW.js`, чтобы не было двойной регистрации. Остальные опции VitePWA и `workbox` не меняются.
2. **Регистрация через `registerSW` из `virtual:pwa-register`** с `immediate: true`, `onNeedRefresh` и `onRegisteredSW`. Хук `useAppUpdate` в `src/ui/useAppUpdate.ts` хранит состояние `needRefresh`, `applying` и вызывает `updateServiceWorker(true)`: сообщение SKIP_WAITING и перезагрузка по `controllerchange`, которую выполняет сама библиотека. Хук не использует react-query и API. Регистрацию вызывать один раз на модуль, защита от повторного вызова StrictMode.
3. **Проверка обновлений.** В `onRegisteredSW` сохранить `registration`. `registration.update()` вызывается раз в час (`setInterval`) и по `visibilitychange` при `visible`. Если `navigator.onLine === false`, проверка пропускается. Ошибки `update()` проглатываются. Таймеры снимаются при размонтировании.
4. **Компонент `UpdatePrompt` в `src/ui/UpdatePrompt.tsx`**, монтируется в `main.tsx` рядом с `RouterProvider` (виден на всех экранах, включая вход). Контейнер `fixed` с `role="status"`, фон `bg-card`, `border`, тень, токены `foreground`/`muted-foreground`. Кнопки `Button`: «Обновить» (primary), «Позже» (ghost). На ширине до 768 px отступ снизу `calc(4rem + env(safe-area-inset-bottom) + 0.75rem)` над нижним меню, по бокам `max(0.75rem, env(safe-area-inset-*))`. От 768 px — правый нижний угол. Фокус не отбирается, чтобы не прерывать ввод. Новые цвета не добавляются.
5. **Типы.** В `tsconfig` добавить `vite-plugin-pwa/client` в `types`. В Vitest модуль `virtual:pwa-register` подменяется через `vi.mock`/alias на заглушку, реальный Service Worker в jsdom не запускается.
6. **Отложенное** хранится только в состоянии страницы, без localStorage: после перезагрузки уведомление появится снова, если worker ещё ждёт.

Проверка слоёв backend (сервисы, DTO, маршруты) неприменима: backend не меняется, новых API-типов и маршрутов нет.

## Risks / Trade-offs

- Новый worker ждёт активации в других вкладках: после подтверждения остальные вкладки перезагрузятся по `controllerchange`. Принято, зафиксировать в документации.
- Версия `vite-plugin-pwa` 2.0.0: сверить имена опций (`onNeedRefresh`, `onRegisteredSW`, `updateServiceWorker`) по типам пакета до реализации.
- Проверка в реальном браузере возможна только на production-сборке (`pnpm build`) и обновлённом контейнере; в dev worker не регистрируется.

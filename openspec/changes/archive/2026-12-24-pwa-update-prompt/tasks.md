## 1. Конфигурация PWA

- [x] 1.1 В `services/frontend/vite.config.ts` задать `registerType: 'prompt'` и `injectRegister: false`, не меняя manifest и workbox
- [x] 1.2 Добавить `vite-plugin-pwa/client` в `types` tsconfig, убедиться, что `pnpm build` проходит и `registerSW.js` больше не подключается

## 2. Клиент

- [x] 2.1 Реализовать `src/ui/useAppUpdate.ts`: регистрация через `virtual:pwa-register`, состояния needRefresh/applying, подтверждение и «Позже», проверка раз в час и при `visibilitychange`, пропуск оффлайн, подавление ошибок, очистка таймеров
- [x] 2.2 Реализовать `src/ui/UpdatePrompt.tsx` по design.md (токены PanLab, обе темы, адаптивное положение над нижним меню, `role="status"`, 44 px цели)
- [x] 2.3 Смонтировать `UpdatePrompt` в `src/main.tsx`; автоматической перезагрузки и `skipWaiting` без подтверждения нет

## 3. Тесты (Vitest)

- [x] 3.1 Нет уведомления без needRefresh; появляется после `onNeedRefresh`; текущее содержимое страницы не меняется
- [x] 3.2 «Обновить» вызывает `updateServiceWorker(true)` один раз, повторное нажатие заблокировано; «Позже» скрывает без вызова
- [x] 3.3 Проверка обновлений: `registration.update()` по таймеру и `visibilitychange`, пропуск при offline, отказ `update()` не ломает UI
- [x] 3.4 Доступность: роль status, названия кнопок

## 4. Документация и проверка

- [x] 4.1 Дополнить `docs/instructions/frontend.md` (поведение, проверка на production-сборке, две вкладки), корневой README при необходимости и `docs/CHANGELOG.md`
- [x] 4.2 `make format`, `make lint`, `make test`, `pnpm build`; `make be` и smoke на обновлённом контейнере, `/health`; результаты в brief
- [ ] 4.3 Ручная/e2e проверка на production-сборке: уведомление после выкладки новой сборки, обновление по кнопке, телефон и компьютер, обе темы

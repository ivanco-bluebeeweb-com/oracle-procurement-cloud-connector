# Oracle Procurement Cloud Connector — идеальный первый запуск

Источник: `ONBOARDING_FIRST_LAUNCH_STANDARD.md`. Целевой пользователь: закупочный
аналитик / категорийный менеджер, впервые открывающий приложение.

## 1. Credential type
Двойной режим (`auth_mode`): `oauth2` (IDCS/OCI IAM Client Credentials) ИЛИ `basic`
(Fusion REST Basic Auth) — тот же выбор, что в Oracle Fusion ERP Connector, для
консистентности всей семьи Oracle Fusion Cloud приложений.

## 2. Идеальный флоу (без ограничений SDK)
1. **Первое открытие** — явный выбор `auth_mode` ДО остальной формы, простыми
   словами: "OAuth2 — если у вас настроен IDCS-клиент, Basic — простой логин/пароль
   к Fusion REST API вашего пода".
2. **OAuth2 путь** — pod base URL + client_id/client_secret/token URL.
3. **Basic путь** — pod base URL + username/password.
4. **После успеха** — сразу показать, какие Procurement REST-ресурсы реально включены
   на этом тенанте (Requisitions/Purchase Orders/Suppliers/Sourcing) через пробный
   вызов каждого модуля, а не считать, что все офферинги активны.
5. **Живая сводка** — requisitions в ожидании согласования, открытые sourcing-события
   с приближающимся дедлайном подачи предложений, purchase agreements, истекающие в
   ближайшие 30/60/90 дней — сразу actionable для категорийного менеджера.
6. **Ошибка "offering not enabled"** — отдельное явное сообщение с указанием, какой
   именно Procurement offering недоступен и что администратору нужно активировать его
   в Functional Setup Manager.
7. **Multi-pod** — если у консультанта несколько клиентских Oracle Fusion тенантов,
   явный переключатель между сохранёнными подключениями.
8. **Разграничение с Oracle Fusion ERP Connector и Oracle HCM Connector** — при первом
   открытии явно напомнить, что это отдельное приложение (закупки/sourcing), не
   дублирующее финансовый функционал ERP-коннектора или HR-функционал HCM-коннектора.

## 3. Разница с реализацией сейчас
См. `UI_COMPONENT_PLAN.md` §0 — реализация ограничена тем, что фактически возвращает
tenant (нет предположений о наличии offering'ов, которые не подтверждены явным ответом).

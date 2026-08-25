# Oracle Procurement Cloud Connector — UI component plan

Источники: `Docs/session-notes/UI_COMPONENT_VOCABULARY.md`, `UI_INTERFACE_STANDARD.md`,
`concepts/panels.md`. Основано на функционале `oracle-procurement-cloud-connector`.

## 0. Разница с IDEAL_ONBOARDING.md
Идеал предполагает живую проверку каждого Procurement offering при подключении.
Текущая реализация показывает список доступности через `ui.Badge` в связке с
`ui.Stack` (зелёный/красный) — то же решение, что уже применено в Oracle Fusion ERP
Connector и SAP S/4HANA Connector, переиспользовано для консистентности портфеля.

## 1. Компоненты

| Экран | Примитивы | Почему именно эти |
|---|---|---|
| Sidebar (left, not connected) | `ui.Stack`(v, align="start") + `ui.Text`(app name) + `ui.Divider` + `ui.Form`(action="connect_oracle_procurement", submit_label="Connect") на всю ширину сайдбара + `ui.Select`(param_name="auth_mode", label="Authentication mode", placeholder="Choose how you sign in", options=[OAuth2, Basic]) + conditional `ui.Input`/`ui.Password` (все с `label=`, `placeholder=` по контексту поля) + `ui.Button`("How do I set this up?" → help dialog) | Форма растянута на весь сайдбар, инпуты внутри неё растянуты на всю ширину формы; один Select переключает поля, как в Oracle Fusion ERP/Workday. |
| Help dialog | `ui.Dialog` + `ui.Text`(steps) + `ui.Alert`(tenant-specific availability warning) | Единственное место с инструкциями по подключению — не дублируется в сайдбаре. |
| Sidebar (left, connected) | `ui.Stack`(v) + `ui.Text`(pod label) + `ui.Divider` + navigation `ui.Button`("Procurement overview") + `ui.Button`("App settings") | Без карточек, без дублирующихся инструкций. |
| Procurement Overview (center, `center_overlay=True`) | `ui.Text`(subtitle "Access audit") + per-resource `ui.Stack`(h) с `ui.Badge`(OK/BLOCKED) + `ui.Text`(resource name) + `ui.Divider` + `ui.Stats`(children=[`ui.Stat`(Pending Requisitions), `ui.Stat`(Open POs), `ui.Stat`(Active Negotiations), `ui.Stat`(Agreements Expiring 90d)]) + `ui.DataTable`(Requisitions/POs/Suppliers/Agreements, each with columns id/title/status) | Тот же паттерн audit+stats+list, что в Oracle Fusion ERP Connector — консистентность семьи Oracle. |
| Requisition Detail | Back-button + `ui.KeyValue`(requisition header fields) + `ui.DataTable`(line items) | Структурированные строки требования — табличный вид. |
| Purchase Order Detail | Back-button + `ui.KeyValue`(PO header fields) + `ui.DataTable`(line items) | Тот же паттерн, что PO Detail в Oracle Fusion ERP Connector. |
| Supplier Detail | Back-button + `ui.KeyValue`(supplier fields) + `ui.List`(linked agreements) | `KeyValue` для мастер-данных поставщика. |
| Sourcing Negotiation Detail | Back-button + `ui.KeyValue`(negotiation header: close date, status) + `ui.DataTable`(supplier responses: supplier/response status/total) | Табличное сравнение предложений поставщиков — основа работы категорийного менеджера. |
| Purchase Agreement Detail | Back-button + `ui.KeyValue`(agreement header: supplier/effective dates/amount limit) + `ui.DataTable`(price lines) | Тот же паттерн KeyValue+DataTable, что и остальные детальные экраны. |
| App settings (center, `center_overlay=True`) | `ui.Header` + per-connection `ui.Stack`(label + `ui.Button`("Disconnect", variant="danger")) | Единственное место с disconnect-действием — никаких инструкций по подключению (они только в help dialog). |

## 2. Ограничения SDK, учтённые в этом плане
- Нет отдельного примитива "service availability map" — заменён комбинацией
  `Badge` + `Stack`, как в Oracle Fusion ERP Connector / SAP S/4HANA Connector.
- `ui.Stats` принимает `children` (список `ui.Stat`), не `stats=`.
- `ui.Form` принимает `action` (имя функции строкой) и `submit_label`, НЕ `on_submit=ui.Call(...)` (известный баг, найденный при деплое Splunk Connector — Form.on_submit не валиден на сервере).
- `ui.Button` не принимает `type=` (например `type="submit"`) — submit-поведение только через `ui.Form.action`/`submit_label`.
- `ui.Input`/`ui.Select`/`ui.Password` не принимают `label=` напрямую в некоторых версиях рендерера — если валидатор деплоя это подтвердит, обернуть через локальный `_field(label, node)` хелпер (паттерн Okta Connector/Splunk Connector), чтобы лейбл всегда был виден, а placeholder — контекстным.
- Инпуты — всегда с явным `label`; `placeholder` — контекстная подсказка (пример значения), не дублирует label.

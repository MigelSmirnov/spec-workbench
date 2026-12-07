# Server request 2026-12-06 — the object's process graph in the kernel

Carried from the home server agent's queue
(`/srv/cabinet-agent/requests/20261206-kernel-process-graph.md`, with its
addendum of 2026-12-07) by the owner on 2026-12-07, beside
`TECH_DEBT_RUNTIME_20261201.md` and `FACTORY_REQUEST_20261103.md`. The text
below is the agent's, unchanged except the example object's ids, which the
design does not need. No design state of this case is changed by this note;
it enters State 0 as a question round when the owner opens it. Until then the
request stays open in the server queue.

What it asks of the kernel, in the case's terms:

- process steps as owner-maintained records, and a flow's binding to a step
  with a role (`main`, `check`, `read`);
- read tools on the same MCP entrance: `get_process_graph`,
  `list_step_flows(step)`, `next_steps(object_ref | document_ref)`, with a
  document's step derived from the runs the kernel already stores;
- narrow `list_records` filters: by `flow_id`, by step, active versions only,
  a projection without ports (today `list_records(flow_version)` answers
  ~236 thousand characters);
- addendum: `map_over` over several inputs of one node in step (a zip of
  equal-length lists, unequal lengths refused at proof), or over an object
  input whose fields spread over the operation's inputs.

Approvals and effect classes stay as they are: the graph tells the agent what
comes next and grants no write.

---

# Ядро: граф процесса объекта — сценарии привязаны к шагам, ядро само говорит, что дальше

Релиз: уточнить у владельца.

## Что мешает

В ядре 40+ сценариев и 75+ версий. Найти нужный агент может только через
`list_records` по всем версиям и чтение `purpose`. Полный ответ
`list_records(flow_version)` уже не помещается в ответ инструмента
(~236 тыс. символов), и фильтровать его приходится вручную. Порядок шагов
нигде в ядре не записан: он есть только в README, в `AGENTS.md` и в памяти
агента. С ростом числа сценариев агент будет ошибаться в выборе и в порядке.

## Просьба (по решению владельца)

Стандартный процесс объекта — это граф шагов. Пусть ядро хранит его и
отвечает по нему.

1. **Шаги процесса как записи ядра** (меняет владелец, не агент):
   `photo_intake` → `recognize` → `attach` (проект + этап) →
   `reconcile_estimate` → `revise_estimate` → `publish_portal`
   (+ `client_message`). У шага есть входной и выходной «документ»
   (например, `invoice@confirmed`, `invoice@allocated`,
   `estimate@revision`, `portal@expense`).
2. **Привязка сценария к шагу**: при `compose_flow_version` (или отдельным
   вызовом) указывать `step` и роль (`main`, `check`, `read`). Сценарий без
   шага допустим, но тогда он не попадает в граф.
3. **Инструменты чтения графа для агента** — новыми инструментами того же
   MCP-сервера `cabinet` (не отдельным сервером: состояние шагов выводится из
   запусков, которые видит только ядро, и дверь у агента должна остаться одна):
   - `get_process_graph()` — шаги, связи и включённые сценарии на каждом шаге
     (только `flow_id`, класс действия, роль; без полного описания портов);
   - `list_step_flows(step)` — включённые сценарии шага;
   - `next_steps(object_ref | document_ref)` — на каком шаге документ или объект
     сейчас и какие сценарии можно запустить дальше, с учётом прошедших
     запусков (например: «чек `actions-…` разнесён, в Portal не внесён →
     `cabinet_receipt_to_portal_expense`»).
4. **Состояние документа по шагам** выводить из запусков, которые ядро уже
   хранит, а не из отдельной записи агента.
5. **Узкие фильтры** в `list_records`: по `flow_id`, по шагу, только
   включённые версии, проекция без портов.

Подтверждение владельца и классы действия остаются как есть: граф говорит
агенту, что делать дальше, но разрешения на запись не даёт.

## Как сценарии ложатся на шаги сейчас (для начального наполнения)

| Шаг | Сценарии |
|---|---|
| photo_intake / recognize | `cabinet_receipt_capture`, `cabinet_receipt_save`, `cabinet_receipt_check`, `cabinet_receipt_revise`, `cabinet_receipt_confirm`, `cabinet_receipt_status`, `cabinet_inbox_*` |
| attach | `cabinet_receipt_link`, `cabinet_receipt_allocate` |
| reconcile_estimate | `cabinet_invoice_vs_estimate_summary`, `cabinet_invoice_vs_estimate`, `estimate_purchase_reconciliation` |
| revise_estimate | `presupro_estimate_changes_preview`, `presupro_estimate_apply_changes`, `presupro_estimate_summary`, `presupro_estimate_*` |
| publish_portal | `portal_budget_open_manual`, `portal_budget_put_section`, `portal_budget_activate`, `portal_set_progress`, `portal_register_payment`, `cabinet_receipt_to_portal_expense`, проверки `portal_project_overview_check`, `portal_expenses_check`, `portal_payments_check` |
| client_message | `portal_client_message` |

Новые функции (например, другой распознаватель или другая сверка) владелец
или агент прикрепляет к узлу; граф и порядок от этого не меняются.

## Дополнение (2026-12-07): пакетный проход по списку документов

Пробовал собрать пакетный сценарий `cabinet_receipts_to_portal_expenses`
(список чеков одного объекта → расходы Portal одним запуском). Функция
`receipt_item_fields` разбирает элемент списка на поля, дальше
`inbox.portal_stage.agent` (входы `request_id`, `expected_content_hash`,
`sections`) и `expense.from_recognition` (`publication`, `allocations`).
Доказательство отказало (версия `103737f4…`):

`phase=cardinality, edge a_split.expected_content_hash → b_stage.expected_content_hash:
many output must feed a many input or map-over input`

`map_over` разворачивает только один вход узла. Операции с несколькими
входами на элемент списка в пакет не собираются, и шаги графа нельзя
прогнать по всем документам объекта одним запуском.

Просьба: `map_over` по нескольким входам узла, идущим в ногу (zip списков
одной длины, длины разные — отказ доказательства), либо `map_over` по
входу-объекту с раскладкой полей объекта по входам операции. Повтор и
подтверждения остаются поштучными, как сейчас.

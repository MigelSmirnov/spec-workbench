# Research of State 2 — research-01

Asked: codex-cli:gpt-5.6-sol:medium. Evidence for the author; it decides nothing and closes nothing.

## contradicts — the state's text disagrees with a binding source

- **Accepted decision A17 — configuration and secrets are checked before Registry serves** (S2-02): A17 запрещает запуск с базой прежней версии и выносит переход за пределы запуска. Владелец, напротив, требует автоматический переход именно при первом запуске нового выпуска.
  - text: “and a store of another version, or one that does not open, fails the start — bringing a store to a new version is a step of the release, not of the start.”
  - source (owner_decisions_20261226.md): “База, созданная прежним выпуском, переходит на выпуск с полями OR-01 автоматически, при первом запуске этого выпуска.”

## missing — a binding source decides something this state must carry, and the state's text does not carry it

- **Accepted decision A17 — configuration and secrets are checked before Registry serves** (S2-04): В A17 нет явного перехода базы с версии прежнего выпуска на версию выпуска OR-01 при первом запуске. Должны быть названы исходное и конечное состояния и результат отказа.
  - source (owner_decisions_20261226.md): “База, созданная прежним выпуском, переходит на выпуск с полями OR-01 автоматически, при первом запуске этого выпуска.”
- **Accepted decision A17 — configuration and secrets are checked before Registry serves** (S2-06): Нет формального инварианта перехода: все прежние данные сохраняются, а пять новых полей каждого прежнего клиента остаются пустыми.
  - source (owner_decisions_20261226.md): “Прежние данные не меняются, пять новых полей у прежних клиентов пустые.”
- **Accepted decision A17 — configuration and secrets are checked before Registry serves** (S2-07): Нет обязательной проверки, которая показывает сохранность клиентов и объектов после перехода и пустоту всех пяти новых полей у прежних клиентов.
  - source (owner_decisions_20261226.md): “Прежние данные не меняются, пять новых полей у прежних клиентов пустые.”
- **Accepted decision A17 — configuration and secrets are checked before Registry serves** (S2-02): Правила перехода базы не говорят, что адрес объекта нельзя подставлять в фискальный адрес клиента. Владелец прямо исключил такое копирование из выпуска.
  - source (owner_decisions_20261226.md): “Копирование адреса объекта в фискальный адрес не входит в выпуск OR-03.”
- **Accepted decision A09 — each token names its service, its operations and its highest class** (S2-02): A09 разрешает PresuPro чтение реквизитов, но не закрепляет обязательный результат: в ответ должны входить все пять новых полей.
  - source (owner_decisions_20261226.md): “Чтение реквизитов для документа, которым пользуется PresuPro, отдаёт и эти пять полей.”
- **Accepted decision A09 — each token names its service, its operations and its highest class** (S2-07): Нет обязательной проверки, показывающей, что PresuPro получает пять новых полей, а агент их не получает.
  - source (owner_decisions_20261226.md): “Чтение реквизитов для документа, которым пользуется PresuPro, отдаёт и эти пять полей.”
- **Accepted decision A21 — security review of States 0–2** (S2-16): Обзор безопасности выполнен до появления новых персональных полей и не пересмотрен для их доступа, стирания, ограничения и недоступности агенту.
  - source (owner_decisions_20261226.md): “Новые поля — персональные данные. На них действуют те же доступ, стирание и ограничение, что на NIF. Агент их не видит.”
- **Accepted decision A21 — security review of States 0–2** (S2-16): Автоматическое изменение рабочей базы добавляет новый сценарий работы с файлами и прерыванием записи, но обзор безопасности после этого решения не выполнен.
  - source (owner_decisions_20261226.md): “База, созданная прежним выпуском, переходит на выпуск с полями OR-01 автоматически, при первом запуске этого выпуска.”
- **State 2 — Registry installation rules: import, configuration, backups, security review** (S2-17): Документ State 2 не отделяет правила ближайшего выпуска фискального адреса от первого и второго выпусков. Из-за этого не закреплено, что его изменение ограничено полями OR-01 и переходом OR-02.
  - source (owner_decisions_20261226.md): “Ближайший выпуск Registry содержит только поля OR-01 и переход базы OR-02. Это отдельный выпуск между первым и вторым. Второй выпуск R0-100 идёт после него, и его состав не меняется.”

## Agent work

- [design] Владелец решил автоматически перевести рабочую базу при первом запуске, но не задал наблюдаемое поведение при ошибке или прерывании перехода. От этого зависят доступность Registry, сохранность существующих клиентов и объектов и возможность безопасно повторить запуск.
  - Записать переход как единое действие до начала обслуживания запросов: либо база целиком получает новую версию с неизменными прежними данными и пустыми пятью полями, либо Registry ничего не обслуживает, исходная база остаётся без изменений, а следующий запуск повторяет переход. — Такое правило закрывает отказ и повтор запуска, даёт проверяемый результат и не требует от владельца выбирать технический механизм перехода.

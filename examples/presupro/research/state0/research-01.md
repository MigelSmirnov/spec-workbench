# Research of State 0 — research-01

Asked: codex-cli:gpt-5.6-sol:medium. Evidence for the author; it decides nothing and closes nothing.

## invented — the state's text states a fact, status, actor or meaning for which no binding source decides

- **Actors and trust boundaries — Owner** (S0-04): No binding source gives the owner this unlimited trust meaning. The phrase can be deleted without losing the source-decided list of the owner's actions. Removable.
  - text: “Trusted for everything PresuPro does.”
- **Actors and trust boundaries — Registry** (S0-11): No binding source decides what the owner sees or whether work continues when Registry is unavailable. State 0 must state the observable failure of work that depends on Registry.
  - text: “When Registry does not answer, the window shows the project number alone and the work on the estimate goes on.”
- **Boundaries — Files** (S0-11): The nearest passages are Proposal K1 and Check R4, neither of which binds. The catalogue action still needs a source-backed or owner-decided failure outcome.
  - text: “An interrupted or malformed load leaves the previous edition in use.”
- **create a draft estimate without an object** (S0-11): R0-21 repeats an unbinding invariant from the brief; no binding source decides what remains after this save fails. The action requires an observable failure and an unchanged result.
  - text: “a failed save is shown and nothing is lost silently”
- **link a draft to a Registry project** (S0-11): No binding source decides the outcome when the entered project is unknown. The action cannot omit its failure outcome.
  - text: “an unknown project is refused”

## later_state — the sentence is not this state's to decide: the map sends it to a later state

- **edit the working estimate** (S0-11): The source decides who may edit, but the enforceable check and refusal belong to State 2. State 0 should retain the actor and only the observable failure needed by its action frame. Belongs to State 2.
  - text: “a change from one who is not the current editor is refused”
  - source (PRODUCT_BRIEF.md): “Только текущий редактор может изменять рабочую смету.”
- **hand editing to the agent or take it back** (S0-11): Whether a delayed command is allowed or refused is a detailed permission and precedence rule assigned by map.md to State 2. Belongs to State 2.
  - text: “a command of the previous editor that arrives after the handover is refused”
- **propose a change without editing** (S0-11): Whether and when a proposal changes working data is a behaviour rule for State 2, not a State 0 failure description. Belongs to State 2.
  - text: “it changes nothing until the owner decides”
- **apply a price to a line** (S0-11): The source fixes the responsible actor, while enforcement and refusal belong to State 2. Belongs to State 2.
  - text: “a change from one who is not the current editor is refused”
  - source (PRODUCT_BRIEF.md): “Только текущий редактор может изменять рабочую смету.”
- **give the plan to a reconciliation of purchases and take its result** (S0-11): No binding source states this refusal, and precedence between an old result and a changed plan is assigned to State 2. Belongs to State 2.
  - text: “a result made on a plan that has since changed is refused”
- **fix a version** (S0-11): The cited repetition example is a nonbinding check. Map.md assigns recognition of a repeated command and its returned result to State 2. Belongs to State 2.
  - text: “a repeated command returns the one version”
- **hand a version snapshot to «Documents» for a PDF, an offer or a Holded document** (S0-11): The brief states this only in checks and an invariant, which do not bind. What happens after an external answer is lost is a cross-step flow for State 4. Belongs to State 4.
  - text: “a lost answer never leads to a second document”
- **record the client's decision on an offer** (S0-11): The owner decided the outcome, but map.md assigns repeated-delivery recognition and response semantics to State 2. Belongs to State 2.
  - text: “a repeated delivery creates no second decision”
  - source (PRODUCT_BRIEF.md): “Повтор того же ответа или переноса не создаёт второе решение; заменённая версия не принимает ответ за новую.”
- **R0-05 — PresuPro checks its caller itself** (S0-04): State 0 may name the authentication boundary and its callers. Enforcing detailed rights and refusals belongs to State 2. Belongs to State 2.
  - text: “It enforces the agent's rights (R0-23).”
- **R0-07 — An estimate has a permanent identity free of personal data** (S0-05): This is a binding design input, but map.md assigns a record's identifier and when it is minted to State 1. Belongs to State 1.
  - text: “An estimate gets its identity when the draft is created.”
  - source (PRODUCT_BRIEF.md): “Каждая смета получает постоянный обезличенный идентификатор уже при создании черновика.”
- **R0-08 — Working estimate, version, offer** (S0-05): The kinds of records, their numbering and lifecycle belong to State 1. State 0 only needs to name the persistent information and the fixing action. Belongs to State 1.
  - text: “A version is an immutable numbered snapshot made by an explicit action.”
  - source (PRODUCT_BRIEF.md): “Номер версии выдаётся в момент фиксации.”
- **R0-10 — The client's consent belongs to a fixed version** (S0-05): This is a lifecycle rule for the version and its relation to the working estimate, assigned to State 1. Belongs to State 1.
  - text: “A later change of the working estimate leaves the accepted version as it was.”
  - source (PRODUCT_BRIEF.md): “Пересчёт, изменение количества, состава или цены сохраняет принятую версию.”
- **R0-15 — PresuPro's own calculation core** (S0-06): The product may state that it calculates estimates, but the triggers and observable calculation rule belong to State 2. Belongs to State 2.
  - text: “It recalculates an estimate after any change of volume, composition or price and shows which line changed the total.”
  - source (PRODUCT_BRIEF.md): “Ядро пересчитывает смету после изменения объёма, состава или цены и позволяет увидеть, какая позиция изменила итог.”
- **R0-17 — A calculation is reproducible** (S0-06): The cited invariant is not a binding paragraph under the brief's authority note. In any event, reproducibility and calculation inputs are calculation rules for State 2. Belongs to State 2.
  - text: “With the same inputs, version of the algorithm and edition of the rules the core gives the same breakdown, rounding and total.”
- **R0-19 — One local store with backups** (S0-06): The constraint may be named in State 0, but map.md assigns a numerical tolerated-loss limit to State 2. Belongs to State 2.
  - text: “The tolerated loss on a disk failure is one hour of work.”
  - source (PRODUCT_BRIEF.md): “Допустимая потеря при отказе диска — до часа работы; при сбое питания подтверждённые изменения сохраняются (INV-03).”
- **R0-20 — Price catalogues are pluggable; applied values stay in the estimate** (S0-05): Which facts a selected price record carries belongs to State 1. State 0 only needs the persistent-data inventory at product level. Belongs to State 1.
  - text: “When a price is chosen the estimate keeps the applied values: price, unit, tax basis, source and edition.”
- **R0-21 — A confirmed action survives failure and repetition** (S0-11): The brief passage cited by this decision is an invariant rather than a binding Decision. Map.md expressly assigns command repetition and its returned result to State 2. Belongs to State 2.
  - text: “A repeated delivery of one command has one result.”
- **R0-21 — A confirmed action survives failure and repetition** (S0-11): This state between sending an external action and learning its outcome is a cross-step flow assigned to State 4. Belongs to State 4.
  - text: “An outside action whose answer was lost stays "needs reconciliation" until its outcome is confirmed.”
- **R0-22 — One editor per estimate** (S0-08): State 0 should name the actors of editing and proposing. The exclusive permission rule belongs to State 2. Belongs to State 2.
  - text: “Only the current editor changes the working estimate; both may read and calculate proposals.”
  - source (PRODUCT_BRIEF.md): “Только текущий редактор может изменять рабочую смету. Оба могут читать и рассчитывать предложения.”
- **R0-29 — The agent edits the working estimate without the owner's approval of each edit** (S0-08): The State 0 action may name the agent as an actor. The approval and permission rule belongs to State 2. Belongs to State 2.
  - text: “While the agent is the editor (R0-22) its edits of the working estimate are draft writes and need no approval.”
  - source (PRODUCT_BRIEF.md): “Правка рабочей сметы, ввод закупок, загрузка каталога и фиксация версии для сравнения — черновая запись.”

## missing — a binding source decides something this state must carry, and the state's text does not carry it

- **Primary actions** (S0-12) **(not verified: the source passage is not found verbatim in the sources)**: The frame combines PDF creation, publication and Holded creation in one handoff row. The binding source requires them to appear as separate primary actions.
  - source (PRODUCT_BRIEF.md): “Each of these is a separate action; there is no fixed chain.”
- **Primary actions** (S0-12): Adding and changing an item of the owner's price list is a source-decided action but has no action row.
  - source (owner_rules_20261223.md): “The owner and the agent add and change items of the owner's price list: it is working data that does not leave the workstation.”
- **Primary actions** (S0-12): Archiving and restoring a price-list item is a source-decided owner action absent from the frame.
  - source (owner_rules_20261223.md): “Only the owner archives an item and brings it back.”
- **Primary actions** (S0-12): Deleting an unlinked draft is a source-decided primary action but the table has no row for it.
  - source (owner_rules_20261223.md): “Only a draft without an object is deleted directly, and only by the owner.”
- **Primary actions** (S0-12): Archiving and restoring a linked estimate are source-decided actions absent from the table.
  - source (owner_rules_20261223.md): “A linked estimate is archived and can be restored; the archive also serves the analysis of estimates that did not go through.”
- **Primary actions** (S0-12): Clearing an estimate's free text is a source-decided owner action absent from the table.
  - source (owner_rules_20261223.md): “At the owner's wish the free text of an estimate is cleared (R0-31).”
- **Primary actions** (S0-12) **(not verified: the source passage is not found verbatim in the sources)**: The table carries publication, documents and recording a decision, but it omits choosing the tax mode and marking a difference as borne by the owner.
  - source (owner_rules_20261223.md): “Only the owner publishes an offer, puts a manual mark of the client's decision, issues the client's PDF, creates a Holded document, chooses the tax mode, marks a difference as borne by the owner and deletes a draft.”
- **Primary actions** (S0-12): Handing the public price-list edition to the separate estimator is a binding owner action omitted when R0-28 was shortened.
  - source (owner_rules_20261223.md): “The owner hands it the public edition of the price list as a file; PresuPro sends nothing to it.”
- **move the existing estimates into the new PresuPro** (S0-10): The row promises only moved estimates with earlier sums. It omits the binding observable result that the complete listed history moves too.
  - source (owner_rules_20261223.md): “Смета переезжает со всей историей: рабочая смета, её зафиксированные версии, решения клиента и ссылки на выпущенные документы.”
- **Persistent data** (S0-05): The persistent-data inventory does not carry the source-decided manual-price marker and the absence of a catalogue edition for it.
  - source (owner_rules_20261223.md): “Такая цена помечена «введено вручную»; каталога и редакции у неё нет.”
- **Persistent data** (S0-05): The frame does not say that PresuPro persistently keeps the owner's editable list of reason categories.
  - source (owner_rules_20261223.md): “Категория причины выбирается из списка, который владелец дополняет и переименовывает.”
- **Persistent data** (S0-05): The persistent-data inventory omits the retained history and revocation time of an erroneous manual client-decision mark.
  - source (owner_rules_20261223.md): “Отозванная отметка больше не считается, но в истории видно, что она была и когда её отозвали.”
- **Persistent data** (S0-05): The frame says an applied price keeps an edition, but it does not carry the later binding decision that an owner's-price item is remembered with its edit date instead.
  - source (owner_rules_20261223.md): “Смета, взявшая цену из своего прайса, помнит позицию и дату её правки, на которую цена была такой.”

## Questions for the owner

1. Вы открыли смету, но Registry временно не отвечает. Что должно быть видно и можно ли продолжать работу? (State 0)
   - Показать номер проекта и разрешить продолжить расчёт и правки — Вы видите номер вместо названия объекта и продолжаете работать со сметой.
   - Открыть смету только для просмотра — Вы видите номер проекта и данные сметы, но изменения недоступны до восстановления Registry.
   - Не открывать связанную смету — Вы видите сообщение о недоступности Registry и повторяете попытку позже.
2. Вы сохраняете правку сметы, но запись на диск не удалась. Что должно остаться перед вами? (State 0)
   - Оставить введённую правку в форме для повторного сохранения — Вы видите ошибку, а введённые значения остаются на экране и их можно сохранить снова.
   - Вернуть последнюю сохранённую смету — Вы видите ошибку и прежние сохранённые значения; неудачная правка исчезает.
3. Вы загружаете новую редакцию каталога, но файл повреждён или загрузка оборвалась. Что остаётся доступным для выбора цен? (State 0)
   - Оставить прежнюю редакцию каталога — Вы видите ошибку загрузки и продолжаете выбирать цены из прежней редакции.
   - Отключить этот каталог до успешной повторной загрузки — Вы видите ошибку, а цены этого каталога временно не предлагаются.
4. Вы привязываете черновик к номеру проекта, которого Registry не находит. Что должно произойти? (State 0)
   - Оставить черновик без объекта — Вы видите, что проект не найден, а черновик остаётся доступным без привязки.
   - Разрешить сохранить номер как неподтверждённый — Вы видите пометку, что проект ещё не подтверждён, и можете вернуться к проверке позже.
5. Cabinet вернул результат сверки покупок, но после начала сверки текущий план сметы уже изменился. Что вы должны увидеть? (State 0)
   - Показать результат только как устаревшее предложение — Вы видите рассчитанную разницу и предупреждение, что применить её без новой сверки нельзя.
   - Не показывать результат и потребовать новую сверку — Вы видите сообщение, что план изменился и сверку нужно запустить заново.
   - Показать результат и разрешить владельцу решить вручную — Вы видите старый и текущий план рядом и сами решаете, использовать ли результат.
6. Вы отправили версию в сервис «Документы», но ответ со ссылкой не пришёл. Что должно показать окно до выяснения результата? (State 0)
   - Показать «результат неизвестен» и предложить проверить уже созданный документ — Вы видите неопределённый результат и отдельное действие проверки без повторного выпуска.
   - Показать ошибку и разрешить повторить отправку — Вы видите ошибку и можете снова запустить выпуск, принимая риск второго документа.
   - Остановить действие до ручной проверки — Вы видите указание проверить сервис «Документы» и не можете повторить выпуск до своей отметки.

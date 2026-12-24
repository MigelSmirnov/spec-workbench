# Research of State 1 — research-02

Asked: codex-cli:gpt-5.6-sol:medium. Evidence for the author; it decides nothing and closes nothing.

## invented — the state's text states a fact, status, actor or meaning for which no binding source decides

- **Model M01 — Estimate** (S1-03): Источник решает, что у объекта может быть несколько смет, но не решает, что владелец присваивает каждой отдельную метку.
  - text: “its label, which tells it from the other estimates of the same object and holds no name, address or fiscal data of a client (R0-02);”
  - source (owner_rules_20261223.md): “Когда объект делают частями (сначала кухня, потом ванная), на каждую часть составляется своя смета со своим предложением клиенту.”
- **Model M01 — Estimate** (S1-14): Ни один обязательный источник не решает, нужно ли хранить и показывать автора и время создания сметы; этот ответ требуется пунктом S1-14.
  - text: “who created it and when;”
- **Model M01 — Estimate** (S1-14): Источник называет владельца для удаления черновика, но не решает, сохраняются ли автор и время архивирования сметы.
  - text: “for an archived one who archived it and when;”
  - source (owner_rules_20261223.md): “Only a draft without an object is deleted directly, and only by the owner.”
- **Model M02 — Estimate line** (S1-03): Обязательный источник не устанавливает закрытый перечень видов строк сметы. Эту неподтверждённую классификацию можно удалить из State 1. Removable.
  - text: “its kind, one of: material, work;”
- **Model M02 — Estimate line** (S1-03): Источник требует внутренний состав себестоимости, но не решает, что каждая строка обязательно хранит именно эти три процента. Перечень можно удалить до отдельного решения. Removable.
  - text: “its waste percentage, its markup percentage and its discount percentage (R0-15);”
  - source (owner_rules_20261223.md): “The internal side is the composition of cost.”
- **Model M02 — Estimate line** (S1-03): Источник решает прежнюю цену, внутреннюю фактическую цену, отметку и причину, но не хранение отдельной ссылки на версию, автора и времени отметки. Эти добавления можно удалить. Removable.
  - text: “the version whose difference the client refused, the client's earlier price, who set the mark, when, and its reason as text (OR-12).”
  - source (owner_rules_20261223.md): “When the client refuses a difference, the last accepted version stays agreed, the line keeps the client's earlier price and the internal actual one, and is marked as borne by the owner with its reason.”
- **Model M02 — Estimate line** (S1-02): Источники решают, кто редактирует рабочую смету, но не решают, может ли текущий редактор окончательно удалять строку.
  - text: “The current editor of the estimate adds, changes and removes it;”
- **Model M02 — Estimate line** (S1-02) **(not verified: the source passage is not found verbatim in the sources)**: Решение называет владельца для постановки отметки, но ни один обязательный источник не решает, что отметку можно снять. Слова о снятии можно удалить. Removable.
  - text: “only the owner sets and removes the mark "borne by the owner".”
  - source (00_product.md): “Only the owner publishes an offer, puts a manual mark of the client's decision, issues the client's PDF, creates a Holded document, chooses the tax mode, marks a difference as borne by the owner and deletes a draft.”
- **Model M04 — Version** (S1-14): Дата версии решена источником, а сохранение и показ того, кто её зафиксировал, — нет. S1-14 требует явного ответа о таком авторстве.
  - text: “who fixed it, the owner or the agent, and when;”
  - source (PRODUCT_BRIEF.md): “Для истории достаточно номера, даты, суммы и пометки.”
- **Model M06 — Client answer** (S1-14): Источник разрешает агенту перенос решения, но не решает хранить время копирования и автора переноса и не называет владельца вторым переносчиком.
  - text: “when PresuPro copied it, and who carried it over, the owner or the agent.”
  - source (owner_rules_20261223.md): “The agent may carry decisions over; it cannot create or change one.”
- **Model M07 — Document link** (S1-13) **(not verified: the source passage is not found verbatim in the sources)**: Источники решают состояния запроса с потерянным ответом и подтверждённого исхода, но отдельное состояние refused не решено. Его можно удалить из перечня. Removable.
  - text: “its status, one of: requested, confirmed, needs reconciliation, refused;”
  - source (owner_rules_20261223.md): “An outside action whose answer was lost stays "needs reconciliation" until its outcome is confirmed.”
- **Model M07 — Document link** (S1-14): Ни один обязательный источник не решает, сохраняется ли время ответа сервиса «Документы»; S1-14 требует явного ответа о времени создания и завершения такой записи.
  - text: “when «Documents» answered (R0-21).”
- **Model M09 — Calculation breakdown** (S1-03): Источники решают группировку строк по зонам, но не показ или хранение отдельного итога каждой зоны. Этот итог можно удалить. Removable.
  - text: “the subtotal of every zone;”
- **Model M10 — Supplier catalogue** (S1-14): Источники разрешают подключать каталоги, но не решают сохранять и показывать автора и время первого подключения.
  - text: “who first connected it and when;”
- **Model M11 — Catalogue edition** (S1-14): Источники называют участников загрузки, но не решают, что автор и время каждой загрузки должны сохраняться как факты редакции.
  - text: “who loaded it, the owner or the agent, and when;”
- **Model M12 — Own price item** (S1-03): Сам источник прямо помечает код и его роль при повторной загрузке как прочтение автора, а не решение владельца.
  - text: “the code the owner gave it, by which a row of a loaded file names it (OR-43);”
  - source (owner_rules_20261223.md): “Прочтение автора спецификации (не слова владельца): свой прайс пополняется и по одной позиции, и загрузкой файла; поэтому у позиции есть код владельца, по которому повторная загрузка узнаёт ту же позицию.”
- **Model M12 — Own price item** (S1-14): Ни один обязательный источник не решает, запрещено ли исправлять отнесение позиции собственного прайса к материалу или работе.
  - text: “its kind never changes;”
- **Model M12 — Own price item** (S1-14): Источники решают, кто может добавлять позицию, но не решают хранить автора и время добавления.
  - text: “who added it and when;”
- **Model M12 — Own price item** (S1-14): Источник решает право владельца архивировать, но не хранение автора и времени архивирования и не решает, нужна ли причина.
  - text: “for an archived one who archived it and when.”
  - source (owner_rules_20261223.md): “Only the owner archives an item and brings it back.”
- **Model M13 — Proposal** (S1-13) **(not verified: the source passage is not found verbatim in the sources)**: Обязательные источники решают, что предложение не применяется без решения владельца, но не решают, хранится ли отказ как rejected или предложение исчезает либо остаётся ожидающим.
  - text: “its status, one of: waiting, accepted, rejected.”
  - source (01_models.md): “A proposed change of the working estimate that changes nothing until the owner decides”
- **Model M14 — Comment** (S1-14): Источники решают, кто может писать комментарии, но не решают сохранять и показывать автора и время каждого комментария.
  - text: “who wrote it and when.”
- **Model M16 — Zone** (S1-03) **(not verified: the source passage is not found verbatim in the sources)**: Площади взяты из поведения старой системы, которое не является решением владельца. Решение о переносе старых смет само по себе не решает перенос этих двух измерений.
  - text: “its floor area and its wall area, when they were measured, as the running service keeps them (R0-25).”
  - source (00_product.md): “The code of the running service and the decisions of its earlier specification are not copied, including the changes made by hand in December 2026. They are evidence of what the owner uses today.”
- **Model M16 — Zone** (S1-02): Источник решает назначение зон, но не решает, кто может добавлять, переименовывать или удалять их.
  - text: “The current editor of the estimate adds, renames and removes it.”
  - source (owner_rules_20261223.md): “Зоны внутри сметы нужны только чтобы группировать строки.”
- **Model M17 — Manual mark** (S1-14): Источник решает хранить дату решения клиента, но не отдельное время, когда владелец внёс отметку в PresuPro.
  - text: “when the owner recorded the mark.”
  - source (owner_rules_20261223.md): “The owner's manual mark records either, with its channel and date.”
- **Model M20 — Proposed change** (S1-03): Ни один обязательный источник не ограничивает предложения только добавлением, удалением или изменением строки; предложение может затрагивать и другие изменяемые части рабочей сметы.
  - text: “one of three contents:”

## contradicts — the state's text disagrees with a binding source

- **Model M01 — Estimate** (S1-13): Текст разрешает архивировать черновик, тогда как решение владельца определяет архивирование и восстановление для привязанной сметы; непривязанный черновик удаляется.
  - text: “draft or linked → archived, and back from the archive to the status it had (OR-13).”
  - source (owner_rules_20261223.md): “A linked estimate is archived and can be restored; the archive also serves the analysis of estimates that did not go through.”

## later_state — the sentence is not this state's to decide: the map sends it to a later state

- **Model M08 — Applied price** (S1-02): Это правило преобразования конкретных старых данных при миграции, а не решение State 1 о смысле применённой цены. Сам документ State 1 относит сопоставление старых и новых записей к State 2. Belongs to State 2.
  - text: “A price of a line of the running service that names no catalogue here arrives as entered by hand (R0-25).”
- **Model M12 — Own price item** (S1-13): Это правило того, какие изменения создают новую редакцию и какую историю отбрасывают. Правила и переходы исполнения принадлежат State 2. Belongs to State 2.
  - text: “Its code and its name are corrected without a new revision, and the earlier code and name are not kept”
- **Model M13 — Proposal** (S1-02): Это исполнимое ограничение и отказ для содержимого предложения. Такие разрешения и отказы map.md направляет в State 2. Belongs to State 2.
  - text: “It proposes nothing about the facts of the estimate that only the owner writes.”

## missing — a binding source decides something this state must carry, and the state's text does not carry it

- **Model M01 — Estimate** (S1-13): Состояние хранит текущего редактора, но не переносит решённое начальное назначение редактора нового черновика.
  - source (PRODUCT_BRIEF.md): “Редактор нового черновика — тот, кто его создал.”
- **Model M01 — Estimate** (S1-03): У сметы назван налоговый режим, но отсутствуют две решённые владельцем отметки, сопровождающие режим 10 %.
  - source (PRODUCT_BRIEF.md): “Для 10 % владелец ставит две отметки: «частное лицо, жильё для себя» и «дому больше двух лет».”
- **Model M01 — Estimate** (S1-03): Для режима без IVA состояние не несёт две решённые отметки владельца.
  - source (PRODUCT_BRIEF.md): “Владелец включает его двумя отметками: «заказчик действует как предприниматель или профессионал» и «работы — урбанизация, строительство или реабилитация по прямому договору».”
- **Model M01 — Estimate** (S1-17): Смета несёт номер проекта, но не фиксирует решённую чувствительность этого номера до удаления записи Registry.
  - source (PRODUCT_BRIEF.md): “Пока запись о проекте существует в Registry, номер проекта не считается анонимным.”
- **Model M01 — Estimate** (S1-17): Описание идентификатора сметы не переносит решённое владельцем правило безопасности: знание идентификатора само по себе доступа не даёт.
  - source (PRODUCT_BRIEF.md): “Доступ проверяется отдельно от знания ID.”
- **Model M02 — Estimate line** (S1-03): Модель перечисляет применённую цену и проценты, но не несёт решённый владельцем состав себестоимости строки.
  - source (owner_rules_20261223.md): “The internal side is the composition of cost.”
- **Model M08 — Applied price** (S1-03): Применённая цена несёт цену и единицу, но не несёт решённые валюту и базовое количество.
  - source (PRODUCT_BRIEF.md): “При выборе предложения смета сохраняет применённые значения: цену и валюту, единицу и базовое количество, сведения об IVA, источник и редакцию.”
- **Model M08 — Applied price** (S1-03): Фраза «whether the price includes tax» не фиксирует решённое третье состояние, когда включение налога неизвестно.
  - source (PRODUCT_BRIEF.md): “Если источник не сообщает, включён ли налог, сохранить неопределённость для уточнения.”
- **Model M20 — Proposed change** (S1-17): Предлагаемое изменение несёт причину как свободный текст, но модель не переносит решённое ограничение на имена и адреса.
  - source (PRODUCT_BRIEF.md): “Комментарии и причины пишутся без имён и адресов; интерфейс подсказывает это при вводе.”
- **State 1 — PresuPro domain models** (S1-03): Вводная часть описывает миграцию записей и номеров, но не несёт решённый факт, что прежние предъявленные и выставленные суммы сохраняются без пересчёта.
  - source (owner_rules_20261223.md): “Sums already shown to a client or invoiced move as they were and are not recalculated, even where the new calculation would give another figure.”
- **State 1 — PresuPro domain models** (S1-16): State 1 не называет даже временного результата миграции — отчёта с успешными и неуспешными переносами и причинами.
  - source (owner_rules_20261223.md): “The move ends with a report of what moved and what did not, each with its reason.”

## Questions for the owner

1. Вы открыли в Registry один объект, для которого отдельно считаете кухню и ванную. Как в списке смет вы хотите понимать, какая смета к какой части работ относится? (State 1)
   - Я сам задаю короткое название части работ, например «Кухня». — В списке у каждой сметы будет введённое вами название части работ.
   - Отдельного названия не нужно; достаточно даты создания и суммы. — Сметы одного объекта будут различаться по дате и сумме без нового текстового поля.
   - При создании я выбираю часть из заранее установленного списка. — В списке будет выбранная категория части работ, а не произвольное название.
2. Через несколько месяцев вы разбираете историю сметы и хотите понять, откуда появилась запись или почему она была убрана в архив. Какие сведения должны быть видны? (State 1)
   - Для всех таких записей показывать, кто и когда создал или архивировал их, а при архивировании — причину. — У смет, версий, комментариев, предложений, каталогов и позиций прайса будет полная служебная история.
   - Показывать только дату и причину архивирования, без имени автора остальных действий. — История будет короче: автор создания и загрузки не показывается.
   - Не хранить дополнительных сведений, кроме уже решённых дат версии и решения клиента. — Вы увидите только даты, прямо нужные для версии и ответа клиента, без общей истории авторов действий.
3. В рабочей смете строка или пустая зона добавлена по ошибке. Что вы хотите делать с ней до фиксации следующей версии? (State 1)
   - Текущий редактор может удалить её из рабочей сметы. — Ошибочная строка или пустая зона исчезнет из текущего плана, а старые версии сохранят прежний вид.
   - Удалять может только владелец. — Агент сможет предложить удаление, но запись исчезнет только после вашего действия.
   - Не удалять, а помечать как больше не используемую. — Запись останется видна в истории рабочей сметы с отметкой, что она не участвует в текущем плане.
4. Вы загружаете новый файл своего прайса, в котором есть уже знакомые позиции и новые строки. Какой результат вы хотите увидеть после загрузки? (State 1)
   - Знакомые позиции обновляются, новые добавляются, перед сохранением показывается список изменений. — Вы увидите предварительный перечень обновлений и добавлений и подтвердите его целиком.
   - Файл только добавляет новые позиции, а совпадения выводятся отдельным списком для ручного решения. — Существующие цены сами не изменятся; спорные строки будут показаны отдельно.
   - Каждая загрузка создаёт отдельную редакцию всего собственного прайса. — Вы сможете открыть прежнюю и новую редакции целиком, не смешивая их строки.
5. В собственном прайсе позицию ошибочно внесли как работу, хотя это материал. Что должно быть доступно владельцу? (State 1)
   - Исправить вид у той же позиции. — Позиция останется на месте, но после исправления будет показана как материал.
   - Архивировать ошибочную позицию и создать новую правильную. — Старые сметы сохранят ссылку на ошибочную запись, а для новых будет отдельная правильная позиция.
   - Разрешить исправление только пока позиция ещё не применялась в сметах. — Неиспользованную ошибку можно будет поправить, а использованную — только архивировать.
6. Агент подготовил предложение по изменению рабочей сметы. Какие изменения вы хотите получать одним таким предложением? (State 1)
   - Только добавление, удаление и изменение строк. — Зоны и процент организации агент предложением менять не сможет.
   - Любые части рабочего плана, которые обычно может менять текущий редактор. — Одно предложение сможет содержать строки, зоны и процент организации, но не ваши личные решения вроде налогового режима.
   - Отдельное предложение для каждого вида изменения. — Строки, зоны и процент организации будут приходить раздельными предложениями.
7. Вы не хотите применять предложение агента к рабочей смете. Что должно произойти с этим предложением? (State 1)
   - Оставить его в истории с отметкой «Отклонено». — Позже будет видно само предложение, дату решения и то, что вы его отклонили.
   - Удалить предложение после отказа. — В истории останутся только применённые и ещё ожидающие предложения.
   - Оставить ожидающим, пока вы явно не удалите или не примените его. — Предложение продолжит показываться в очереди без отдельного исхода «Отклонено».
8. При переносе старой сметы в ней есть сохранённые площадь пола и площадь стен зоны. Что должно произойти с этими измерениями? (State 1)
   - Перенести обе площади и продолжать показывать их в новой смете. — В каждой перенесённой зоне останутся прежние площади пола и стен.
   - Не переносить площади; достаточно готовых количеств в строках. — Суммы и строки сохранятся, но отдельные измерения зон в новой смете не появятся.
   - Показать площади в отчёте переноса и дать выбрать для каждой сметы. — До завершения переноса вы увидите найденные измерения и решите, какие сохранить.

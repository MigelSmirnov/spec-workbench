# PresuPro: решения владельца о правилах — источник для этапов 1, 2 и 4

Записано 23 декабря 2026. Это не документ этапа: раунды вопросов этапа 0 его
не читают.

Здесь лежат решения владельца, которые говорят не о составе продукта, а о том,
как он себя ведёт. До 23 декабря они стояли в границе продукта
(`../00_product.md`) и вызывали там вопросы об устройстве. Владелец решил
оставить в границе состав продукта, а правила вынести сюда. Решения остаются в
силе. Перенесённые целиком получили приставку OR вместо R0 при том же
номере (R0-09 стало OR-09): номера R0 принадлежат решениям, которые стоят в
границе; этапы 1 (модели), 2 (правила) и 4 (сквозные ходы)
берут их как вход и записывают в своей форме.

Тексты решений приведены дословно, как они стояли в границе.

## Перенесены целиком

### OR-09 — A line has a client side and an internal side (brief §3)

The client side is the name, material, quantity, price and total the client
sees. The internal side is the composition of cost. A change of the client
side is a departure from the accepted offer; a change of the internal side
alone is not presented to the client. A replaced material is recorded as
"was, became".

### OR-12 — Reasons, and a refusal as an ordinary outcome (brief §4)

A change may carry a reason and a comment; one comment may explain several
lines. When the client refuses a difference, the last accepted version stays
agreed, the line keeps the client's earlier price and the internal actual
one, and is marked as borne by the owner with its reason. The object shows
the sum borne by the owner.

### OR-13 — A linked estimate is archived, never deleted (brief §4)

A linked estimate is archived and can be restored; the archive also serves
the analysis of estimates that did not go through. Only a draft without an
object is deleted directly, and only by the owner.

### OR-14 — Erasing a project is the owner's review (brief §4)

PresuPro keeps no retention terms of its own. The owner erases a project in
Registry and in «Documents»; the estimate, free of personal data, stays for
analysis. At the owner's wish the free text of an estimate is cleared
(R0-31).

### OR-16 — The organisation fee is a line the client sees (brief §5)

The core has a calculated line "organisation, a percentage of the base" that
keeps the percentage and the lines it is taken from. It is distinct from a
markup included in a line's price. The percentage and its base are client
conditions.

### OR-18 — The tax mode is a property of the estimate, set by the owner (brief §5)

The mode is 21 %, 10 % or "no IVA, inversión del sujeto pasivo"; the default
is 21 %. The owner sets the mode; the core does not verify the facts that
allow it. When a version would carry the share of materials
over the threshold, the core shows the new rate and the difference before the
version is fixed. A fixed version keeps its mode.

### OR-30 — The owner's manual mark records acceptance or refusal (owner, 2026-12-23)

A client may accept or refuse outside the portal, by telephone for one. The
owner's manual mark records either, with its channel and date. This repairs
R0-11 and R0-23 as first written, which named consent only.

### OR-31 — Clearing free text reaches fixed versions (owner, 2026-12-23)

Clearing removes comments and reasons from the working estimate and from its
fixed versions: protection of data comes before the keeping of text. It is the
one change a fixed version admits; its lines, prices and sums stay (R0-08).

### OR-35 — How existing estimates move (owner, 2026-12-23)

The owner starts the move, once. Sums already shown to a client or invoiced
move as they were and are not recalculated, even where the new calculation
would give another figure. A moved estimate gets a new identity (R0-07) and
keeps its earlier number as a reference to be found by. The short names the
agent gave to estimates are not moved (R0-34). The move ends with a report of
what moved and what did not, each with its reason.

### OR-36 — The owner's price list: items are archived, never deleted (owner, 2026-12-23)

The owner and the agent add and change items of the owner's price list: it is
working data that does not leave the workstation. An item that is no longer
needed is archived, not deleted: it is no longer offered for new lines and
stays in the history. Estimates that applied it keep their applied values
(R0-20). Only the owner archives an item and brings it back.

### OR-40 — Что переезжает вместе со сметой (владелец, 24 декабря 2026)

Смета переезжает со всей историей: рабочая смета, её зафиксированные версии,
решения клиента и ссылки на выпущенные документы. Старые комментарии не
переезжают: в них могут быть имена и адреса. Дополняет OR-35; записано в
модели M01 этапа 1.

Уточнение владельца от 24 декабря 2026: переезд — это миграция, написанная
под данные, какие будут на момент внедрения. Если у сметы к этому моменту
есть переходное состояние (например, предложение, которое ждёт решения), оно
переезжает вместе с ней.

### OR-41 — На каждую часть работ своя смета (владелец, 24 декабря 2026)

Когда объект делают частями (сначала кухня, потом ванная), на каждую часть
составляется своя смета со своим предложением клиенту. У одного объекта может
быть несколько смет. Клиент соглашается на смету целиком; согласия по частям
одной сметы нет. Зоны внутри сметы нужны только чтобы группировать строки.

### OR-42 — Замена материала не создаёт новую строку (владелец, 24 декабря 2026)

Если клиент выбрал другой материал, строка сметы остаётся той же: в ней
меняются материал и цена, комментарии к ней сохраняются, сравнение версий
показывает «было, стало» (OR-09). Вариант брифа §3 «новая строка со ссылкой
на заменённую» не принят.

### OR-43 — Свой прайс можно загружать целиком (владелец, 24 декабря 2026)

Вопрос был: вести свой прайс по одной позиции или ещё и загружать файлом.
Ответ владельца дословно: «Не, ну конечно надо уметь добавлять каталог».
Прочтение автора спецификации (не слова владельца): свой прайс пополняется и
по одной позиции, и загрузкой файла; поэтому у позиции есть код владельца, по
которому повторная загрузка узнаёт ту же позицию.

### OR-44 — Порядок расчёта меняет только обновление программы (владелец, 24 декабря 2026)

Владелец меняет числа: проценты, ставку налога, цены. Порядок расчёта
(отходы, скидка, организация, округление, налог) зашит в программу и меняется
с её новой версией. Зафиксированная версия сметы помнит, какой редакцией
правил она посчитана; отдельных данных «набор правил» с историей изменений
в продукте нет.

### OR-45 — Позицию своего прайса при повторной загрузке узнают по коду владельца (владелец, 25 декабря 2026)

Вопрос был: как при повторной загрузке файла понять, что строка — уже
известная позиция прайса. Ответ владельца: по коду владельца. У каждой
позиции есть код, который дал владелец. Строка файла с тем же кодом — та же
позиция и обновляет её; строка без кода или с кодом, которого в прайсе нет,
добавляется как новая. Сметы, где цена уже применена, не меняются (R0-20).
Этим подтверждено прочтение автора в OR-43.

### OR-46 — Цена строки: готовая цена и скидка (владелец, 25 декабря 2026)

Владелец вводит в строку готовую цену для клиента. Скидку можно указать
отдельно, клиент её видит. Отходы и наценка отдельно в строке не ведутся:
они уже внутри готовой цены.

### OR-47 — Цену можно вписать от руки, с пометкой (владелец, 25 декабря 2026)

В строку можно вписать разовую цену, которой нет ни в своём прайсе, ни в
каталоге поставщика. Такая цена помечена «введено вручную»; каталога и
редакции у неё нет.

### OR-48 — Непринятое предложение удаляется (владелец, 25 декабря 2026)

Предложение правки, которое владелец не принял, удаляется и в истории не
остаётся.

### OR-49 — Категории причин — список, который правит владелец (владелец, 25 декабря 2026)

Категория причины выбирается из списка, который владелец дополняет и
переименовывает. Начальный список: «забытая работа или доставка», «ошибка
количества», «материал недоступен или заменён», «другое».

### OR-50 — Ошибочную ручную отметку можно отозвать, след остаётся (владелец, 25 декабря 2026)

Ручную отметку о решении клиента, поставленную по ошибке, владелец отзывает.
Отозванная отметка больше не считается, но в истории видно, что она была и
когда её отозвали.

### OR-51 — Редакция своего прайса — дата правки позиции (владелец, 25 декабря 2026)

У собственного прайса нет общих редакций. Смета, взявшая цену из своего
прайса, помнит позицию и дату её правки, на которую цена была такой.

### OR-52 — Удалённая строка не восстанавливается (владелец, 25 декабря 2026)

Строка, удалённая из рабочей сметы, удаляется совсем и остаётся только в
уже зафиксированных версиях. Нужна снова — добавляется заново.

### OR-53 — В смете одна строка организации (владелец, 25 декабря 2026)

В одной смете не больше одной строки «организация, N % от базы»: один
процент и один список строк, от которых он считается.

### OR-54 — Себестоимость строки ведётся по частям (владелец, 25 декабря 2026)

Внутренняя себестоимость строки ведётся по частям: материал, работа,
доставка.

### OR-55 — Строка целиком материал либо работа (владелец, 25 декабря 2026)

Для доли материалов каждая строка целиком считается либо материалом, либо
работой. Работа с материалом пишется двумя строками.

## Решения по открытым вопросам этапа 2

Владелец ответил на вопросы черновика `../02_rules.md` 25 декабря 2026: принял
предложенный набор ответов целиком. Слова «Основание» ниже называют место
брифа, из которого следует ответ; где его нет, ответ принят как обычная
практика.

### OR-56 — В строке считается расход, а не пачка (владелец, 25 декабря 2026)

Сумма строки берётся по количеству, которое в ней написано. До целой упаковки
программа не округляет. Чтобы предъявить целую пачку, её пишут количеством.
Закрывает OQ-11 и вопрос T1 брифа.

### OR-57 — Скидка строки — процент (владелец, 25 декабря 2026)

Скидка строки задаётся процентом от количества, умноженного на цену. Пример:
3 единицы по 10,05 € со скидкой 10 % дают 27,14 €. Закрывает OQ-12.

### OR-58 — Куда попадает применённая цена (владелец, 25 декабря 2026)

Цена магазина или справочника становится частью внутренней себестоимости
строки и цену для клиента не меняет. Цена из своего прайса и цена, вписанная от
руки, становятся ценой для клиента. Пример K3 брифа уточняется: применённая
цена магазина и её обновление меняют себестоимость, а не сумму клиента.
Закрывает OQ-13. Основание: бриф §3 (две стороны строки), пример K2.

### OR-59 — Стоимость материалов для доли задаётся настройкой (владелец, 25 декабря 2026)

Подтверждено решение брифа §5: что считать стоимостью материалов, задаётся
настройкой; по умолчанию берётся цена материалов для клиента, второй вариант —
внутренняя себестоимость строк материала. Закрывает OQ-14.

### OR-60 — Версию, зафиксированную агентом, владелец может опубликовать (владелец, 25 декабря 2026)

Такая версия получает обычный номер. Публикует её только владелец. Закрывает
OQ-15. Основание: бриф §8.

### OR-61 — Ответ клиента главнее ручной отметки (владелец, 25 декабря 2026)

Если ответ клиента из сервиса решений и ручная отметка об одной версии
расходятся, действует ответ клиента, в каком бы порядке они ни пришли. Среди
записей одного вида действует записанная последней. Все записи хранятся,
расхождение видно владельцу, отозванная отметка не считается. Закрывает OQ-16.
Основание: бриф §3, первоисточник согласия.

### OR-62 — На какую версию можно поставить ручную отметку (владелец, 25 декабря 2026)

На любую зафиксированную версию, в том числе не опубликованную в портале,
кроме версии, чьё предложение уже заменено. Закрывает OQ-17. Основание: бриф
§3, проверка A2.

### OR-63 — «Согласовано» — принятая версия с наибольшим номером (владелец, 25 декабря 2026)

Закрывает OQ-18.

### OR-64 — Отметку «за свой счёт» можно снять (владелец, 25 декабря 2026)

Владелец может снять или исправить отметку в рабочей смете. После снятия цена
для клиента остаётся прежней, пока её не изменят. Зафиксированные версии
сохраняют отметку как была. Лишнее количество, за которое клиент не платит,
пишется отдельной строкой с прежней ценой ноль и отметкой «за свой счёт».
Закрывает OQ-19.

### OR-65 — Агент читает все сметы (владелец, 25 декабря 2026)

Агент читает любую смету, кто бы ни был её редактором, только через Kernel и
без персональных данных. Правит он только как текущий редактор. Закрывает
OQ-20. Основание: бриф §8.

### OR-66 — Окно владельца без платформы (владелец, 25 декабря 2026)

Без платформы владельцем считается одна настроенная учётная запись системы, в
хранилище ключей которой лежит токен окна. Другим учётным записям отказано.
Закрывает OQ-21.

### OR-67 — Привязку к объекту можно сменить, пока нет версий (владелец, 25 декабря 2026)

Владелец может сменить или убрать привязку сметы к проекту, пока у неё нет ни
одной зафиксированной версии. Идентификатор сметы сохраняется. Закрывает
OQ-22.

### OR-68 — Черновик без объекта не архивируется (владелец, 25 декабря 2026)

Черновик без объекта остаётся или удаляется; архив есть только у привязанной
сметы. Закрывает OQ-23. Основание: бриф §4.

### OR-69 — Архивную версию сначала восстанавливают (владелец, 25 декабря 2026)

Архивную версию можно читать и сравнивать. Чтобы опубликовать её или передать
в «Документы», владелец сначала её восстанавливает. Закрывает OQ-24.

### OR-70 — Пометка версии — свободный текст (владелец, 25 декабря 2026)

В пометке версии может оказаться имя. Очистка свободного текста убирает её
вместе с комментариями и причинами, в том числе у зафиксированных версий.
Пометки прежних версий не переезжают, как и старые комментарии (OR-40). Номер,
дата и сумма остаются. Дополняет OR-31, закрывает OQ-25.

### OR-71 — Где лежат резервные копии (владелец, 25 декабря 2026)

Ежечасные копии PresuPro пишет на второй диск или устройство, заданное при
установке. Раз в сутки отдельная программа установки шифрует копию и отправляет
её на VPS; сам PresuPro в интернет не ходит. Сбой любой из двух копий виден
владельцу. Закрывает OQ-26. Основание: бриф §5.

### OR-72 — Что входит в публичный прайс (владелец, 25 декабря 2026)

В публичную редакцию входят только неархивные позиции, которые владелец отметил
как публичные: название, единица, цена, налоговая база. Отметку ставит и
снимает только владелец. Закрывает OQ-27.

### OR-73 — Подтверждённые прочтения черновика (владелец, 25 декабря 2026)

1. Отрицательных строк нет: уменьшение работ оформляется правкой и новой
   версией, для скидки есть своё поле.
2. Смету, где у строки нет количества или цены, зафиксировать нельзя.
3. Чтобы сменить налоговый режим или применить предложение агента, владелец
   сначала берёт редактирование себе.

### OR-74 — Исходы сбоев, стоящие в границе продукта (владелец, 25 декабря 2026)

Сверка этапа 0 не нашла их среди записанных решений; владелец их подтвердил.

1. Registry не отвечает: виден номер проекта, работа со сметой продолжается.
2. Каталог загружен с ошибкой или не до конца: действует прежняя редакция.
3. Проект в Registry не найден: привязка отклоняется, черновик остаётся.
4. Ответ «Документов» потерян: действие помечено «требует сверки», второй
   документ не создаётся.

### OR-75 — Строка помнит две применённые цены (владелец, 25 декабря 2026)

Строка хранит отдельно, откуда взята цена для клиента и откуда взята
себестоимость; у каждой свой источник, редакция и остальные применённые
значения. Применение одной не стирает другую. Любой из них может не быть.
Уточняет OR-58 и R0-20.

### OR-76 — Цена магазина идёт в часть себестоимости по виду строки (владелец, 25 декабря 2026)

Применённая цена магазина или справочника становится частью «материал» у
строки материала и частью «работа» у строки работы (OR-54, OR-55). Доставка
вписывается вручную.

### OR-77 — Версия помнит, как считалась доля материалов (владелец, 25 декабря 2026)

Зафиксированная версия хранит, по какому из двух способов OR-59 посчитана
доля материалов: по цене для клиента или по себестоимости.

### OR-78 — Часть себестоимости, вписанная руками (владелец, 26 декабря 2026)

Материал и работа, вписанные руками, даны за единицу и умножаются на
количество строки. Доставка дана за всю строку и от количества не зависит.
Пример: на 10 м² «работа 5 €» даёт 50 €, «доставка 40 €» остаётся 40 €.
Закрывает OQ-28.

### OR-79 — Название части работ нужно, когда у объекта несколько смет (владелец, 26 декабря 2026)

Автоматического номера у сметы нет. Название части работ необязательно. Если у
объекта уже есть другая смета, его нужно указать.
Закрывает вопрос 1 исследования research-01 этапа 2.

### OR-80 — В истории видно, кто зафиксировал версию (владелец, 26 декабря 2026)

История версий показывает, кто зафиксировал версию: владелец или агент.
Закрывает вопрос 2 исследования research-01 этапа 2.

### OR-81 — Цена в другой валюте или единице не считается (владелец, 26 декабря 2026)

Цена в другой валюте или за другую единицу сохраняется и видна, но в расчёт не
входит. Версию с такой строкой зафиксировать нельзя, пока цена не пересчитана.
Закрывает вопрос 3 исследования research-01 этапа 2.

### OR-82 — Допустимые числа (владелец, 26 декабря 2026)

Количество, цена, части себестоимости и процент организации могут быть нулём и
не могут быть отрицательными. Скидка — от 0 до 100 %.
Закрывает вопрос 4 исследования research-01 этапа 2.

### OR-83 — Фиксацию при IVA 10 % сверх порога подтверждает владелец (владелец, 26 декабря 2026)

Если в режиме 10 % доля материалов выше порога или неизвестна, версия
фиксируется только после отдельного подтверждения владельца. Подтверждение
агента не принимается.
Закрывает вопрос 5 исследования research-01 этапа 2.

### OR-84 — Предложение применяется целиком (владелец, 26 декабря 2026)

Предложение агента применяется только целиком. Чтобы взять часть, владелец
делает обычную правку.
Закрывает вопрос 6 исследования research-01 этапа 2.

### OR-85 — Действие владельца агент готовит, владелец одобряет (владелец, 26 декабря 2026)

Смену налогового режима или отметку «за свой счёт» агент готовит как действие:
ядро показывает владельцу точные данные и ждёт одобрения. Отдельного вида
предложения для этого нет, в предложение правки такие действия не входят.
Основание: бриф §8.
Закрывает вопрос 7 исследования research-01 этапа 2.

### OR-86 — Сколько документов у одной версии (владелец, 26 декабря 2026)

У одной версии одна публикация и один документ Holded. PDF можно выпускать
сколько угодно раз.
Закрывает вопрос 8 исследования research-01 этапа 2.

### OR-87 — Что меняется в архивной смете (владелец, 26 декабря 2026)

Архивная смета принимает поздние ответы клиента и результаты уже отправленных
документов. Ручную отметку ставят и отзывают только после восстановления сметы.
Закрывает вопрос 9 исследования research-01 этапа 2.

### OR-88 — Сумма «за свой счёт» (владелец, 26 декабря 2026)

Сумма по строке — разница полных сумм строки без IVA: по фактической цене и по
прежней. По объекту складываются неархивные сметы; сумма архивных показывается
рядом отдельно.
Закрывает вопрос 10 исследования research-01 этапа 2.

### OR-89 — Категории причин не удаляются и не объединяются (владелец, 26 декабря 2026)

Категорию можно добавить и переименовать, как решено в OR-49. Удаления,
объединения и архива категорий нет. Название, которое уже есть, не принимается,
без учёта регистра и пробелов по краям.
Закрывает вопрос 11 исследования research-01 этапа 2.

### OR-90 — Архивация позиции прайса снимает публичную отметку (владелец, 26 декабря 2026)

Когда позиция уходит в архив, её публичная отметка снимается. После
восстановления владелец ставит отметку заново.
Закрывает вопрос 12 исследования research-01 этапа 2.

### OR-91 — Как читать прежние решения в этапе 2 (владелец, 26 декабря 2026)

Исследование нашло в тексте этапа 2 четыре отступления от решений владельца.
Решения остаются в силе и читаются так.

1. Числа, включая ставку налога и порог, владелец меняет сам, без новой версии
   программы (OR-44). С программой меняется только порядок расчёта.
2. Список категорий причин владелец правит сам, тоже без новой версии
   программы (OR-49).
3. Любое действие, оставленное владельцу, может прийти через ядро, если владелец
   одобрил именно это действие с точными данными (бриф §8, классы действий).
   Не только передача версии в «Документы».
4. Если при передаче редактирования есть несохранённый ввод, исходов два:
   сохранить его или остаться в редактировании (бриф §8).

### OR-92 — От чего считается час резервной копии (владелец, 26 декабря 2026)

Час идёт от первого изменения, которое ещё не попало в копию. Закрытие, при
котором делается копия, — обычное завершение PresuPro. Закрывает тему T9
раунда 1 этапа 2. Основание: бриф §5.

### OR-93 — О недоступном сервисе сообщается последним (владелец, 26 декабря 2026)

Если другой сервис недоступен и одновременно есть ошибка в самой команде,
сначала называется своя ошибка (смета в архиве, данные устарели, неверное
содержание), а недоступность сервиса — последней. Закрывает тему T8 раунда 1
этапа 2.

### OR-94 — Насколько подробно объясняется отказ (владелец, 26 декабря 2026)

При неверном токене или без права на действие ответ один — «нет доступа», без
сведений о смете. Все следующие отказы называют точную причину. Закрывает тему
T16 раунда 1 этапа 2.

### OR-95 — Две одинаковые отметки при переносе — одна отметка (владелец, 26 декабря 2026)

Если при переносе у одной версии найдены две записи о решении клиента с тем же
исходом, каналом и датой, это одна отметка. Отчёт переноса называет обе записи.
Решает противоречие T5 раунда 1 этапа 2.

## Полный текст решений, которые в границе сокращены

В границе от этих решений оставлена часть о составе продукта. Ниже прежний
полный текст: жизненный цикл предложения, каналы решения клиента, расписание
резервных копий, передача публичной редакции прайса.

### R0-08 — Working estimate, version, offer (owner, brief §3; narrowed by R0-26)

A working estimate covers one part of the work on an object and is edited
freely; an object may have several (OR-41). A version is an
immutable numbered snapshot made by an explicit action. An offer is a version
published to the client, with its own status. Not every version becomes an
offer. An offer waits for the client's decision and ends accepted, refused or
replaced; it is replaced when a newer offer of the same estimate is
published, whatever its state then. The lines, prices and sums of a fixed
version are never corrected: an error is repaired by a new version. Edits
between two fixings spend no version numbers. The brief's fourth entity, the journal of
purchases, is not PresuPro's (R0-26).

### R0-10 — The client's consent belongs to a fixed version (brief §3, INV-01)

Consent is tied to one fixed version. Recalculation and any change of the
working estimate leave the accepted version as it was. A change of the client
side (R0-09) reaches the client only as a new offer, which gets its own
decision. An answer covers the whole version. Until a new consent the last
accepted version stands. A snapshot for a Holded document is given only for
an accepted version, whether accepted by the client's answer or by the
owner's manual mark.

### R0-11 — The decisions service is the source of consent (brief §3)

The client only reads in the portal and answers in the decisions service,
which keeps the first record. PresuPro keeps a copy that names that record
and the exact version. The client's decision has two channels: the client's
answer, and the owner's manual mark with its channel and date, kept as a
separate kind of record (R0-30). Silence is not consent: "waiting" has no
time limit and is closed by an answer, a manual mark or a replacing offer. The agent may carry
decisions over; it cannot create or change one.

### R0-19 — One local store, saved whole, with backups (owner, brief §5)

All of PresuPro's data lives in one directory on the workstation, in a
SQLite store the owner chose. Related changes are saved together: after an
interruption either the earlier or the complete new revision opens. Backup
copies are taken hourly when there are changes and at closing; the tolerated
loss on a disk failure is one hour of work. A copy that could not be taken is
shown to the owner.

### R0-28 — The public estimator is a separate product (owner, 2026-12-22)

The public estimator has its own calculation by packages. The owner hands it
the public edition of the price list as a file; PresuPro sends nothing to it.
A copy of the working PresuPro on a public server is not part of this
product.

## Отменено

R0-32 отменено решением владельца от 23 декабря (R0-37 в границе): агент видит
и правит комментарии. Прежний текст:

### R0-32 — Free text is comments and reasons, nothing else (owner, 2026-12-23)

The free text the agent never receives is the comments and the reasons. The
names of lines and materials are calculation data, and the agent reads them:
without them it cannot calculate.

## Действия, убранные из таблицы границы

Строки таблицы «Primary actions», которые описывали правила, а не состав
продукта. Их место — этапы 2, 4 и 5.

| action | who | output | failure |
|---|---|---|---|
| add or change an item of the owner's price list | owner; agent (R0-36) | the item with its price, unit and tax basis, available for pricing | a failed save is shown and the previous item stays (R0-21) |
| archive an item of the owner's price list, or bring it back | owner only (R0-36) | an archived item is no longer offered for new lines and stays in the history; estimates that applied it are unchanged (R0-20) | — refused for anyone but the owner |
| mark a refused difference as borne by the owner | owner only | the line keeps the client's earlier price and the internal actual one; the object shows the sum borne by the owner (R0-12) | — refused for anyone but the owner |
| choose the tax mode of an estimate | owner only | the mode and its effect on the total; a fixed version keeps the mode it was fixed with (R0-18) | a command of the agent to change the mode is refused |
| hand the public edition of the price list to the public estimator | owner only (R0-28) | a file with the public edition, written where the owner chooses | a failed write is shown and leaves no partial file |
| move the estimates of the running service into the new PresuPro | owner only, once (R0-35) | the moved estimates with their earlier sums, and a report of which estimates moved and which did not, each with its reason | an estimate that cannot be moved is named in the report and stays in the running service untouched; a repeated run moves nothing twice |
| archive and restore an estimate; delete an unlinked draft | owner | an archived estimate keeps its history and can be restored; only a draft without an object is deleted | deleting a linked estimate is refused (R0-13) |
| clear the free text of an estimate | owner | comments and reasons are removed from the working estimate and from its fixed versions; lines, prices, versions and sums stay (R0-31) | — refused for anyone but the owner |
| restore from a backup copy | owner | the whole store as of the copy's date (R0-19) | a copy that cannot be read is refused and the current store stays; the outcome of an outside action newer than the copy is reconciled with its receiver before anything is sent again (R0-19) |

## Темы раундов вопросов, перенесённые вместе с правилами

Раунды 1 и 2 этапа 0 подняли темы об этих правилах. Их отметки с вопросом,
вариантами и гарантией лежат в `../questions/state0/round-01/dispositions.json`
и `../questions/state0/round-02/dispositions.json`.

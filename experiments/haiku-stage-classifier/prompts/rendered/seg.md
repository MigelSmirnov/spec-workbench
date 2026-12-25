You split text into minimal self-contained statements. Each passage below comes from design documents of a software product. Split each passage into independent statements: one decision, fact, rule or question per statement. Do not merge, add, drop, correct or explain anything. Keep the wording and language; restore an omitted subject only when a statement would otherwise be unclear.

OUTPUT
Return a JSON array, one object per passage, one per line:
{"passage_id": "P-01", "statements": ["...", "..."]}
No other text in the file.

PASSAGES
{"passage_id": "P-01", "text": "Сумма строки без IVA равна количеству, умноженному на цену, и округляется до цента."}
{"passage_id": "P-02", "text": "В одной короткой локальной транзакции сервис проверяет полномочие отправителя, номер назначения и ревизию, затем записывает изменение."}
{"passage_id": "P-03", "text": "With them the estimate opens and recalculates after the catalogue is disconnected. A new edition allows proposing a replacement; changing the working price is a separate action."}
{"passage_id": "P-04", "text": "An estimate gets its identity when the draft is created. Neither the client's name nor the address takes part in it. Linking, renaming the object, a new version and archiving keep it. Access is checked apart from knowing the identity."}
{"passage_id": "P-05", "text": "Only the current editor changes the working estimate; both may read and calculate proposals. After a handover is confirmed no command of the previous editor changes the estimate. Opening an object and a client's answer do not change the editor."}
{"passage_id": "P-06", "text": "An item that is no longer needed is archived, not deleted: it is no longer offered for new lines and stays in the history. Only the owner archives an item and brings it back."}
{"passage_id": "P-07", "text": "Налоговый режим — свойство сметы: 21 %, 10 % или «без IVA, inversión del sujeto pasivo». По умолчанию 21 %. Процент организации входит в базу. Материал, купленный клиентом, помечается и в базу не входит."}
{"passage_id": "P-08", "text": "It is recorded when the service «Documents» confirms the publication the owner ordered; until then only the document link of that request exists. Only the owner orders the publication. The owner and the agent read it."}
{"passage_id": "P-09", "text": "Один файл базы на рабочем компьютере. Связанные изменения записываются одной транзакцией: при прерывании открывается либо прежняя, либо полностью сохранённая новая ревизия."}
{"passage_id": "P-10", "text": "Which action creates, edits, replaces, imports, or publishes an edition of the owner's own price list, and what are its output and failure behavior?"}

"""Собирает dataset.jsonl и reference.jsonl. Каждая цитата проверяется на дословное
наличие в файле указанного коммита. Эталон записан здесь руками ДО запуска Haiku."""
import json, random, re, subprocess, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent.parent
C = {"P": "107b3f33677686aeb5ccfc3251b0e8983b9ae58d",   # agent/presupro
     "P0a": "57327f2", "P1a": "f964406",                # ранние ревизии той же ветки
     "K": "dad9949bca269f96bf4c26677c748cedd15e5db5",   # agent/presupro-state1-clean
     "I": "78028cf107f55bb394f5642ef3f6e899a2064c6c",   # experiment/presupro-state1-independent
     "X": "e3afad6d4818c8e7301338379847d32cc423bbc3"}   # experiment/presupro-state1-comparison
F0, F1 = "examples/presupro/00_product.md", "examples/presupro/01_models.md"
BR = "experiments/presupro/PRODUCT_BRIEF.md"
UI = "experiments/presupro/DESKTOP_UI_REQUIREMENTS.md"
BO = "examples/presupro/sources/boundary_review_20261222.md"
RQ = "examples/presupro/sources/requirements_20261201.md"
O = "outside_method"
# (commit, file, source_state, original, statement|None, ref, alternatives, basis)
T = [
("P",F0,0,"It holds no name, address or fiscal data of a client.","PresuPro's store holds no name, address or fiscal data of a client.",0,[],"DM S0-06 exclusions"),
("P",F0,0,"PresuPro does not call a shop.",None,0,[],"DM S0-06; S0-03"),
("P",F0,0,"PresuPro has no export of its own",None,0,[],"DM S0-06"),
("P",F0,0,"The public estimator has its own calculation by packages and is not part of this product.",None,0,[],"DM S0-06"),
("P",F0,0,"All of PresuPro's data lives in one store on the workstation and is backed up.",None,0,[],"DM S0-05, S0-06 where it runs"),
("P",F0,0,"The tolerated loss on a disk failure is one hour of work.",None,2,[0],"DM 0.must_not_contain limits -> 2; S0-06 constraint"),
("P",F0,0,"Kernel is its only way into PresuPro.","Kernel is the agent's only way into PresuPro.",0,[],"DM S0-04"),
("P",F0,0,"The agent may carry decisions over; it cannot create or change one.","The agent cannot create or change a client's decision.",2,[0],"DM boundary: enforceable permission -> 2"),
("P",F0,0,"An estimate gets its identity when the draft is created.",None,1,[],"DM S1-10"),
("P",F0,0,"Neither the client's name nor the address takes part in it.","Neither the client's name nor the address takes part in the identity of an estimate.",1,[],"DM S1-10 minted from what"),
("P",F0,0,"With the same inputs, version of the algorithm and edition of the rules the core gives the same breakdown, rounding and total.",None,2,[],"DM S2-06 invariant"),
("P",F0,0,"After a handover is confirmed no command of the previous editor changes the estimate.",None,2,[],"DM S2-02 refusal guarantee"),
("P",F0,0,"A repeated delivery of one command has one result.",None,2,[],"DM 0.must_not_contain retries -> 2"),
("P",F0,0,"a change from one who is not the current editor is refused","Editing the working estimate: a change from one who is not the current editor is refused.",0,[2],"DM S0-11 observable failure; S2-02"),
("P",F0,0,"What is presented to the client when a line consumes part of a pack: the consumed quantity or the full pack","What is presented to the client when a line consumes part of a pack: the consumed quantity or the full pack?",2,[],"DM S2-02 required result"),
("P",F0,0,"How does Cabinet name a line of the plan when it reconciles a purchase?",None,5,[1],"AS state5 meaning of inputs; S1-10"),
("P",F0,0,"In what order do price, waste, discount, markup and tax apply to a line, and is there one canonical total of a line?","In what order do price, waste, discount, markup and tax apply to a line?",2,[],"DM 0.must_not_contain rules of a calculation -> 2"),
("P",F0,0,"An offer is a version published to the client.",None,1,[0],"DM S1-01 meaning"),
("P",F0,0,"The calculating part runs as a background service independent of the window.",None,0,[3],"DM S0-06 where it runs; AS state3"),
("P",F0,0,"Only the owner publishes an offer",None,0,[2],"DM boundary: 0 names the actor of an action"),
("P0a",F0,0,"a result made on a stale revision is refused and must be made again","A reconciliation result made on a stale revision is refused and must be made again.",2,[0],"DM S2-02; S0-11"),
("P0a",F0,0,"a repeat starts the reconciliation, never a second document","A repeated document request after a lost answer starts the reconciliation, never a second document.",2,[4],"DM retries -> 2; AS state4 failure of a step"),
("P0a",F0,0,"a fixed version is never corrected, a new one replaces it","A fixed version is never corrected; a new one replaces it.",2,[1],"DM boundary: the prohibition is 2"),
("P0a",F0,0,"A snapshot for Holded is refused for a version that is neither accepted nor marked as agreed",None,2,[],"DM S2-02"),
("P0a",F0,0,"an interrupted or malformed load leaves the previous edition in use","An interrupted or malformed catalogue load leaves the previous edition in use.",0,[2],"DM S0-11 what stays unchanged"),
("P0a",F0,0,"no question round has been asked, and the owner has not accepted the frame as a whole","No question round has been asked, and the owner has not accepted the frame as a whole.",O,[],"process remark"),
("P",F1,1,"Two estimates with equal lines are still two estimates, of different objects or of two parts of one object.",None,1,[],"DM S1-07"),
("P",F1,1,"An identifier PresuPro mints when the line is added to the estimate","A line is identified by an identifier PresuPro mints when the line is added to the estimate.",1,[],"DM S1-10"),
("P",F1,1,"Statuses: draft, linked, archived.","Statuses of an estimate: draft, linked, archived.",1,[],"DM S1-13"),
("P",F1,1,"It belongs to one estimate (M01) and one zone (M16) and holds one applied price (M08).","A line belongs to one estimate and one zone and holds one applied price.",1,[],"DM S1-15"),
("P",F1,1,"Two applied prices with equal values mean the same; nothing distinguishes them.",None,1,[],"DM S1-07"),
("P",F1,1,"The identifier the decisions service gave to its record; PresuPro mints none","A client answer is identified by the identifier the decisions service gave to its record; PresuPro mints none.",1,[],"DM S1-10"),
("P",F1,1,"Written once: who first connected it and when.","Written once: who first connected the catalogue and when.",1,[],"DM S1-14"),
("P",F1,1,"The decisions service, which keeps the first record; PresuPro mirrors it.","The source of truth for a client answer is the decisions service, which keeps the first record; PresuPro mirrors it.",1,[],"DM S1-12"),
("P",F1,1,"The current editor of the estimate sets, changes and removes it.","The current editor of the estimate sets, changes and removes the organisation fee.",1,[],"DM S1-02"),
("P",F1,1,"Calculated on demand for the working estimate; durable as part of a version.","The calculation breakdown is calculated on demand for the working estimate and durable as part of a version.",1,[],"DM S1-16"),
("P",F1,1,"The line stays the same position while its quantity, material and price change",None,1,[],"DM S1-08"),
("P",F1,1,"a failed load leaves the previous edition in use","A failed load of a catalogue leaves the previous edition in use.",2,[0],"DM S2-02 guarantee; S0-11"),
("P",F1,1,"The internal side is not shown to the client","The internal side of a line is not shown to the client.",2,[1],"DM S2-02; S1-17 sensitive facts"),
("P",F1,1,"a linked or archived estimate is never deleted","A linked or archived estimate is never deleted.",2,[],"DM boundary: what is refused is 2"),
("P",F1,1,"Only the owner links it to a project, sets its tax mode and the marks of that mode, hands it over, archives it and restores it","Only the owner links an estimate to a project, sets its tax mode, hands it over, archives it and restores it.",1,[2,0],"DM S1-02; boundary permission"),
("P",F1,1,"a new estimate has 21 %","A new estimate has the tax mode 21 %.",2,[],"DM boundary: a value set by policy is 2"),
("P",F1,1,"the share of materials in the base, shown in the mode 10 % and not shown in the mode no IVA","The share of materials in the base is shown in the mode 10 % and not shown in the mode no IVA.",2,[],"DM S2-02"),
("P",F1,1,"the repeated request carries the same identifier","A repeated document request carries the same identifier.",2,[5,1],"DM retries -> 2; AS state5"),
("I",F1,1,"Every caller is checked by its token, apart from knowing an identity",None,2,[0],"DM S2-16; S0-04"),
("I",F1,1,"nothing is reachable from the internet","Nothing in PresuPro is reachable from the internet.",0,[],"DM S0-04 network boundary"),
("I",F1,1,"a project may hold several estimates","A project may hold several estimates.",1,[],"DM S1-15"),
("I",F1,1,"The tax mode is a closed vocabulary",None,1,[],"DM S1-06, S1-13"),
("K",F1,1,"Роль сверяется с проверенным вызывающим.","Роль редактора сверяется с проверенным вызывающим.",2,[],"DM S2-16 authorization"),
("K",F1,1,"Владелец может удалить черновик без объекта.",None,1,[2,0],"DM boundary: transitions implied by requirements"),
("K",F1,1,"У каждого подтверждённого назначения неизменны номер, смета и роль.","У каждого подтверждённого назначения редактора неизменны номер, смета и роль.",1,[],"DM S1-14"),
("K",F1,1,"Для каждой сметы действует одно назначение.","Для каждой сметы действует одно назначение редактора.",2,[1],"DM S2-06 invariant; S1-15"),
("K",F1,1,"Перенос сохраняет исторические суммы без пересчёта.",None,2,[],"DM S2-02 required result"),
("K",F1,1,"Равные процент и состав базы выражают одинаковые условия.","Равные процент и состав базы выражают одинаковые условия организации.",1,[],"DM S1-07"),
("P1a",F1,1,"a version is offered at most once","A version is offered at most once.",2,[1],"DM S2-06; S1-15"),
("P",BR,None,"Сумма строки без IVA равна количеству, умноженному на цену, и округляется до цента.",None,2,[],"DM S2-15"),
("P",BR,None,"Режим округления — «половина вверх», задаётся явно.","Режим округления — «половина вверх».",2,[],"DM S2-15"),
("P",BR,None,"Локальное хранилище — SQLite.",None,6,[0],"DM 2.must_not_contain tables and libraries -> 6; S0-06"),
("P",BR,None,"Деньги, цены и количества хранятся текстом и читаются в десятичный тип",None,6,[],"AS state6; SS 6 storage forms"),
("P",BR,None,"Связанные изменения записываются одной транзакцией","Связанные изменения записываются одной транзакцией.",6,[7],"DM mechanisms -> 6"),
("P",BR,None,"при прерывании открывается либо прежняя, либо полностью сохранённая новая ревизия","При прерывании записи открывается либо прежняя, либо полностью сохранённая новая ревизия.",2,[],"DM S2-02 guarantee"),
("P",BR,None,"В одной короткой локальной транзакции сервис проверяет полномочие отправителя, номер назначения и ревизию, затем записывает изменение.",None,4,[6,7],"DM steps of enforcement -> 4"),
("P",BR,None,"Долгий расчёт и ожидание внешнего ответа выполняются вне транзакции.",None,6,[4,7],"DM mechanisms -> 6"),
("P",BR,None,"Надпись «Редактируете вы» появляется после подтверждения передачи и загрузки состояния на момент перехода.",None,4,[2],"AS state4 order of steps"),
("P",BR,None,"Операция изменения адресует смету по обезличенному ID, строку по её ID и передаёт ожидаемую ревизию и номер назначения.",None,5,[6],"AS state5 meaning of inputs"),
("P",BR,None,"использование того же идентификатора с другим содержанием даёт явный конфликт","Повторное использование идентификатора команды с другим содержанием даёт явный конфликт.",2,[],"DM S2-02"),
("P",BR,None,"Хранятся почасовые снимки за сутки и дневные за 30 дней.","Хранятся почасовые резервные снимки за сутки и дневные за 30 дней.",2,[],"DM S2-10 policy constant"),
("P",BR,None,"Если в форме есть несохранённый ввод, перед передачей интерфейс предлагает сохранить его либо остаться в режиме редактирования.",None,4,[2],"AS state4"),
("P",BR,None,"Функция, которая считает 0 % отсутствием ставки, не получает допуск.",None,7,[2],"AS state7 forbidden shortcuts"),
("P",BR,None,"Регистрация PresuPro в `PROJECT_INDEX.json` при начале формальной работы.",None,O,[],"process remark"),
("P",BR,None,"Каталоги цен лежат в отдельных файлах, которые подключаются и отключаются","Каталоги цен лежат в отдельных файлах, которые подключаются и отключаются.",6,[0],"AS state6 storage"),
("P",BO,None,"Правка рабочей сметы с ожидаемой ревизией, номером назначения редактора и идентификатором команды","Операция правки рабочей сметы принимает ожидаемую ревизию, номер назначения редактора и идентификатор команды.",5,[6],"AS state5 meaning of inputs"),
("P",BO,None,"у новой операции один маршрут и ответ-объект, окно и ядро вызывают одно и то же","У операции один маршрут; окно и ядро вызывают одно и то же.",5,[6],"AS state5 callers"),
("P",RQ,None,"404 unknown estimate or Registry project","A refusal returns 404 for an unknown estimate or Registry project.",6,[5,2],"AS state6; later error mappings"),
("P",RQ,None,"| estimates | `estimate.delete` | `DELETE /estimates/{estimate_id}` | destructive |","estimate.delete: DELETE /estimates/{estimate_id}, effect class destructive.",6,[5],"SS 6.1 router"),
("P",RQ,None,"one `type`, no unions; a value that may be null has no `type`","A port's value_schema has one `type` and no unions; a value that may be null has no `type`.",6,[],"AS state6 types, optionality"),
("P",UI,None,"Приложение выполняется на Python с PySide6 (Qt Widgets) в графическом сеансе пользователя.",None,0,[6],"DM S0-06 where it runs; libraries -> 6"),
("P",UI,None,"Экран передаёт правку в PresuPro и показывает суммы из его ответа.",None,4,[],"AS state4 what crosses each boundary"),
("P",UI,None,"Оба интерфейса используют одну реализацию предметной логики PresuPro на Python.",None,3,[0],"AS state3 who owns knowledge"),
]
# Вопросы ревьюеров: (раунд, ревью, индекс, начало вопроса, statement|None, ref, alt, basis)
Q = [
((0,3),3,3,"Who becomes the current editor",None,2,[1],"DM boundary: initial value by policy -> 2"),
((0,3),3,5,"What happens when the owner hands editing",None,4,[2],"AS state4 failure of a step; S2-02"),
((0,3),2,24,"What exact rounding stages",None,2,[],"DM S2-15"),
((0,3),2,12,"What system or files supply",None,0,[],"DM S0-03, S0-04"),
((0,3),2,9,"May a decision be recorded",None,2,[],"DM S2-04"),
((0,3),1,5,"After a partial migration",None,2,[],"DM S2-02"),
((0,1),2,12,"Which action creates, edits",None,0,[],"DM S0-08, S0-10, S0-11"),
((0,1),2,4,"Is a direct agent tool surface","Is a direct agent tool surface forbidden, or is it still an undecided possibility?",0,[],"DM S0-06"),
((0,1),3,40,"Which declared action lets Cabinet",None,5,[0],"AS state5; S0-08"),
((0,1),1,0,"May later states treat",None,O,[],"process remark"),
((0,2),3,10,"When a newer offer is published",None,1,[2],"DM S1-13; S2-04"),
((1,1),1,0,"When an existing estimate is moved",None,1,[],"DM S1-10"),
((1,1),1,9,"Must M04 also carry","Must a version also carry the calculation algorithm version, or does the edition of the calculation rules intentionally identify both?",1,[],"DM S1-03"),
((1,1),2,8,"May one estimate contain several",None,1,[2],"DM S1-15"),
((1,1),2,12,"What state does an offer have",None,2,[],"DM boundary: conflicting records -> 2"),
((1,3),3,3,"Is a line identifier globally unique",None,1,[],"DM S1-10"),
((1,3),1,5,"When the file omits an existing",None,2,[],"DM S2-02"),
((1,3),3,4,"What happens on deletion",None,2,[],"DM boundary: dependent records -> 2"),
((1,4),1,10,"From what stable fact does PresuPro",None,2,[5,1],"DM retries -> 2; AS state5"),
((1,4),1,4,"Which actor may set and change",None,1,[2],"DM S1-02; boundary permission"),
((1,1),3,0,"Is State 0 accepted","Is the previous document accepted and normative, or is it still an unaccepted draft?",O,[],"process remark"),
]
cache = {}
def show(commit, path):
    if (commit, path) not in cache:
        cache[commit, path] = subprocess.run(["git","show",f"{commit}:{path}"],capture_output=True,text=True,check=True).stdout
    return cache[commit, path]
norm = lambda s: re.sub(r"\s+", " ", s).strip()
def scrub(s):
    """Убирает из контекста подсказки об этапе и номера решений."""
    s = norm(s)
    s = re.sub(r"\s*\((?:[^()]*\b(?:R0|OR|INV|OQ)-\d+[^()]*|decision:[^()]*|inference:[^()]*)\)", "", s)
    s = re.sub(r"\b(?:R0|OR|OQ)-\d+\b", "", s)
    s = re.sub(r"\b0\d_\w+\.(?:md|json):?", "", s)
    parts = re.split(r"(?<=[.?!:;])\s+", s)
    return " ".join(p for p in parts if not re.search(r"\bStates?\b|этап|State \d|S1-\d\d", p))
rows = []
for c, f, ss, orig, st, ref, alt, basis in T:
    text = norm(show(C[c], f)); i = text.find(norm(orig))
    if i < 0: sys.exit(f"НЕ НАЙДЕНО: {c} {f}: {orig}")
    a, b = max(0, i-420), i+len(orig)+320
    a = text.find(" ", a)+1 if a else 0; b = text.rfind(" ", 0, b) if b < len(text) else len(text)
    rows.append((f, C[c], ss, norm(orig), st or norm(orig), scrub(text[a:b]), ref, alt, basis, "document"))
for (s, r), k, idx, start, st, ref, alt, basis in Q:
    f = f"examples/presupro/questions/state{s}/round-{r:02}/review-{k}.json"
    p = json.loads(show(C["P"], f))["open_points"][idx]
    if not p["question"].startswith(start): sys.exit(f"НЕ ТОТ ВОПРОС: {f}#{idx}: {p['question'][:80]}")
    rows.append((f+f"#open_points[{idx}]", C["P"], s, norm(p["question"]), st or norm(p["question"]),
                 scrub(f"Topic: {p['subject']}. Passage: {p['text']}"), ref, alt, basis, "reviewer_question"))
random.Random(20261225).shuffle(rows)
with open(HERE/"dataset.jsonl","w") as d, open(HERE/"reference.jsonl","w") as g:
    for n, (f, c, ss, orig, st, ctx, ref, alt, basis, origin) in enumerate(rows, 1):
        i = f"S-{n:03}"
        d.write(json.dumps({"id":i,"origin":origin,"data":"real","source_document":f,"source_commit":c,"source_state":ss,
            "original_text":orig,"statement":st,"context":ctx},ensure_ascii=False)+"\n")
        g.write(json.dumps({"id":i,"reference_state":ref,"reference_status":"provisional","difficulty":"borderline" if alt else "clear",
            "acceptable_alternatives":alt,"reference_basis":basis,"labelled_by":"organising agent (LLM), before any Haiku run"},ensure_ascii=False)+"\n")
from collections import Counter
print(len(rows), Counter(str(r[6]) for r in rows), "borderline", sum(bool(r[7]) for r in rows), "source", Counter(str(r[2]) for r in rows))

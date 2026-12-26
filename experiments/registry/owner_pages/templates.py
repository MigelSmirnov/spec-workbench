"""Templates of the owner page (registry), the backend_ir of 70_html_pages_closure.json."""
import re

STYLE = """
*{box-sizing:border-box}
body{margin:0;background:#F6F6F3;font-family:Inter,system-ui,sans-serif;color:#1C1C1A;font-size:15px}
a{color:#1F4FB8}a:hover{color:#163A88}
header.top{background:#1C1C1A;color:#fff}
header.top nav{max-width:1200px;margin:0 auto;padding:0 24px;display:flex;flex-wrap:wrap;align-items:center;gap:4px 24px;min-height:60px}
header.top strong{font-size:17px;margin-right:16px}
header.top a{color:#D6D6D0;text-decoration:none;padding:18px 0}
header.top a:hover{color:#fff}
header.top form{margin:0}
header.top .push{margin-left:auto}
header.top button,header.top input[type=file]{font:inherit;font-size:14px;color:#fff}
header.top button{background:transparent;border:1px solid #6B6B65;border-radius:8px;padding:8px 14px;min-height:40px;cursor:pointer}
main{max-width:1200px;margin:0 auto;padding:32px 24px 64px;display:flex;flex-direction:column;gap:24px}
main.narrow{max-width:720px}
h1{margin:0;font-size:28px;font-weight:700}
h2{margin:0 0 16px;font-size:20px;font-weight:600}
h3{margin:0 0 12px;font-size:16px;font-weight:600}
.card{background:#fff;border:1px solid #E2E2DC;border-radius:12px;padding:28px}
.card.danger{border-color:#F0C9C5}
.cols{display:flex;flex-wrap:wrap;gap:24px;align-items:flex-start}
.cols>.main{flex:999 1 560px;min-width:0;display:flex;flex-direction:column;gap:24px}
.cols>aside{flex:1 1 300px;min-width:0;display:flex;flex-direction:column;gap:24px}
.meta{font-size:13px;color:#5C5C56}
.muted{color:#5C5C56}
.badge{display:inline-block;font-size:13px;font-weight:600;border-radius:999px;padding:3px 10px;color:#1E5B2E;background:#E3F1E6}
.badge.grey{color:#4A4A45;background:#ECECE7}
.badge.warn{color:#8A4B00;background:#FBEBD5}
.badge.bad{color:#8C1D16;background:#F9E1DE}
.ok{background:#E3F1E6;color:#1E5B2E;border-radius:10px;padding:12px 16px;font-weight:500}
.alert{background:#F9E1DE;color:#8C1D16;border-radius:10px;padding:16px}
.alert ul{margin:8px 0 0;padding-left:20px}
.scroll{overflow-x:auto}
table{width:100%;border-collapse:collapse;min-width:640px}
th{text-align:left;color:#5C5C56;font-size:13px;font-weight:600;padding:12px 16px;border-bottom:1px solid #E2E2DC}
td{padding:14px 16px;border-bottom:1px solid #EFEFEA;vertical-align:top}
form{margin:0}
form.stack{display:flex;flex-direction:column;gap:20px}
fieldset{border:0;padding:0;margin:0;display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:16px 20px}
fieldset.four{grid-template-columns:repeat(4,minmax(0,1fr))}
legend{font-size:14px;font-weight:600;margin-bottom:12px}
.field{display:flex;flex-direction:column;gap:6px}
.wide{grid-column:1/-1}
.span3{grid-column:span 3}
label{font-size:13px;font-weight:500;color:#4A4A45}
input[type=text],input[type=number],input[type=date],input[type=password],select{font:inherit;font-size:15px;padding:10px 12px;border:1px solid #C9C9C2;border-radius:8px;background:#fff;color:#1C1C1A;min-height:44px;width:100%}
button{font:inherit;font-size:15px;font-weight:600;border-radius:8px;padding:11px 18px;min-height:44px;cursor:pointer}
button.primary{color:#fff;background:#1F4FB8;border:0}
button.secondary{color:#1F4FB8;background:#fff;border:1px solid #1F4FB8}
button.plain{color:#4A4A45;background:#fff;border:1px solid #C9C9C2}
button.danger{color:#fff;background:#B3261E;border:0}
.row{display:flex;flex-wrap:wrap;gap:12px;align-items:flex-end}
.choice{display:flex;gap:12px;align-items:flex-start;border:1px solid #C9C9C2;border-radius:10px;padding:14px;font-size:15px;color:#1C1C1A}
ul.plain{list-style:none;margin:0;padding:0}
ul.plain li{padding:10px 0;border-bottom:1px solid #EFEFEA;display:flex;justify-content:space-between;gap:12px}
@media (max-width:640px){fieldset,fieldset.four{grid-template-columns:1fr}.span3{grid-column:auto}}
"""

STYLE = STYLE.replace("}}", "} }").replace("%}", "%;}")

LAYOUT = """<!doctype html><html lang="ru"><head><meta charset="utf-8">\
<meta name="viewport" content="width=device-width, initial-scale=1"><title>Registry</title>\
<style>""" + STYLE + """</style></head><body>
{% if answer is SignedOutAnswer %}{% include sign_in %}\
{% elif answer is RefusedAnswer %}{% if answer.refusal.code == RefusalCode.unauthenticated %}{% include sign_in %}\
{% else %}{% include nav %}<main>{% include refusal %}</main>{% endif %}\
{% else %}{% include nav %}{% include body %}{% endif %}
</body></html>"""

CSRF = """<input type="hidden" name="csrf" value="{{ csrf_value }}">"""

NAV = """<header class="top"><nav aria-label="Разделы"><strong>Registry</strong>
<a href="/?list_choice=">Проекты</a>
<a href="/list_customers">Клиенты</a>
<a href="/list_sessions">Сессии агента</a>
<a href="/read_audit">Журнал</a>
<a href="/newest_backup">Резервная копия</a>
<form method="post" action="/upload_import" enctype="multipart/form-data" class="row">""" + CSRF + """\
<input type="file" name="file" aria-label="Файл экспорта VPS"><button type="submit">Импорт</button></form>
<form method="post" action="/sign_out" class="push">""" + CSRF + """<button type="submit">Выйти</button></form>
</nav></header>"""

SIGN_IN = """<main class="narrow"><section class="card"><h1>Registry</h1>
<p class="muted">Войдите ключом владельца.</p>
{% if answer is RefusedAnswer %}{% for f in answer.refusal.failures %}\
<p class="alert">{{ f.kind | label:refusal_kind }}</p>{% endfor %}{% endif %}
<form method="post" action="/sign_in" class="stack">
<div class="field"><label for="credential">Ключ владельца</label>\
<input id="credential" type="password" name="presented_credential" value="" autocomplete="current-password"></div>
<div><button type="submit" class="primary">Войти</button></div></form></section></main>"""

REFUSAL = """<section class="alert" role="alert"><strong>{{ answer.refusal.code | label:refusal_code }}</strong>
<ul>{% for f in answer.refusal.failures %}<li>{{ f.kind | label:refusal_kind }}\
{% for e in f.path %}{% if e.name %} · {{ e.name }}{% else %} · №{{ e.position }}{% endif %}{% endfor %}</li>\
{% endfor %}</ul></section>
<p><a href="/?list_choice=">← К проектам</a></p>"""

OBJECT_KIND_OPTIONS = """<option value="">— не указан —</option>\
<option value="apartment"{% if kind == ObjectKind.apartment %} selected{% endif %}>{{ ObjectKind.apartment | label:object_kind }}</option>\
<option value="house"{% if kind == ObjectKind.house %} selected{% endif %}>{{ ObjectKind.house | label:object_kind }}</option>\
<option value="commercial"{% if kind == ObjectKind.commercial %} selected{% endif %}>{{ ObjectKind.commercial | label:object_kind }}</option>\
<option value="other"{% if kind == ObjectKind.other %} selected{% endif %}>{{ ObjectKind.other | label:object_kind }}</option>"""

CUSTOMER_KIND_OPTIONS = """\
<option value="person"{% if ckind == CustomerKind.person %} selected{% endif %}>{{ CustomerKind.person | label:customer_kind }}</option>\
<option value="company"{% if ckind == CustomerKind.company %} selected{% endif %}>{{ CustomerKind.company | label:customer_kind }}</option>"""

LANGUAGE_OPTIONS = """<option value="">— не указан —</option>\
<option value="es"{% if lang == CustomerLanguage.es %} selected{% endif %}>{{ CustomerLanguage.es | label:customer_language }}</option>\
<option value="ru"{% if lang == CustomerLanguage.ru %} selected{% endif %}>{{ CustomerLanguage.ru | label:customer_language }}</option>\
<option value="en"{% if lang == CustomerLanguage.en %} selected{% endif %}>{{ CustomerLanguage.en | label:customer_language }}</option>"""

BODY = """{% if answer is ProjectListAnswer %}{% include project_list %}\
{% elif answer is ProjectCardAnswer %}{% include project_card %}\
{% elif answer is ProjectErasedAnswer %}{% include project_erased %}\
{% elif answer is RoomAnswer %}{% include room_added %}\
{% elif answer is PointersAnswer %}{% include pointers %}\
{% elif answer is PointerAnswer %}{% include pointer %}\
{% elif answer is CustomerListAnswer %}{% include customer_list %}\
{% elif answer is CustomerAnswer %}{% include customer %}\
{% elif answer is SessionListAnswer %}{% include session_list %}\
{% elif answer is SessionAccessAnswer %}{% include session_access %}\
{% elif answer is SessionEndedAnswer %}<main><p class="ok">Сессия агента завершена.</p><p><a href="/list_sessions">← К сессиям</a></p></main>\
{% elif answer is AuditViewAnswer %}{% include audit %}\
{% elif answer is AuditErasedAnswer %}<main><p class="ok">Стёрто записей журнала: {{ answer.removed }}.</p><p><a href="/read_audit">← К журналу</a></p></main>\
{% elif answer is ImportUploadAnswer %}{% include import_upload %}\
{% elif answer is ImportMappingAnswer %}{% include import_mapping %}\
{% elif answer is ImportAcceptedAnswer %}{% include import_accepted %}\
{% elif answer is ConfirmationStepAnswer %}{% include confirmation %}\
{% elif answer is NewestBackupAnswer %}{% include backup %}\
{% elif answer is SignedInAnswer %}<main><p class="ok">Вы вошли.</p><p><a href="/?list_choice=">Перейти к проектам →</a></p></main>\
{% else %}<main><p class="muted">Нет страницы для этого ответа.</p></main>{% endif %}"""

PROJECT_LIST = """<main><h1>Проекты</h1>
<p>{% if request.values.list_choice == ProjectListChoice.with_archived %}<a href="/?list_choice=">Только активные</a>{% else %}<a href="/?list_choice=with_archived">Вместе с архивными</a>{% endif %}</p>
<section class="card scroll" aria-label="Список проектов"><table><thead><tr><th>Название</th><th>Короткое имя</th>\
<th>Клиент</th><th>Статус</th><th>Изменён</th></tr></thead><tbody>
{% for p in answer.items %}<tr><td><a href="/read_project?target={{ p.project_id | url }}"><strong>{{ p.display_name }}</strong></a></td>\
<td>{% if p.alias %}{{ p.alias }}{% else %}—{% endif %}</td>\
<td>{% if p.customer_ref %}<a href="/read_customer?target={{ p.customer_ref | url }}">открыть</a>{% else %}<span class="muted">не указан</span>{% endif %}</td>\
<td>{% if p.status == ProjectStatus.archived %}<span class="badge grey" title="{{ p.status | label:project_status }}">{{ p.status | label:project_status }}{% if p.archived_on %} с {{ p.archived_on | date }}{% endif %}</span>\
{% else %}<span class="badge" title="{{ p.status | label:project_status }}">{{ p.status | label:project_status }}</span>{% endif %}</td>\
<td class="muted">{{ p.last_changed_at | datetime }}</td></tr>
{% else %}<tr><td colspan="5" class="muted">Проектов пока нет.</td></tr>{% endfor %}
</tbody></table></section>
<section class="card" aria-labelledby="new-project"><h2 id="new-project">Новый проект</h2>
<p class="meta">Номер проекта выдаст Registry. Повторная отправка формы второй проект не создаст.</p>
{% let request_id = mint() %}<form method="post" action="/create_project" class="stack">""" + CSRF + """\
<input type="hidden" name="request_id" value="{{ request_id }}">
<fieldset><legend>Проект</legend>
<div class="field"><label for="np-name">Название *</label><input id="np-name" type="text" name="project.display_name" value=""></div>
<div class="field"><label for="np-alias">Короткое имя</label><input id="np-alias" type="text" name="project.alias" value="" maxlength="40"></div>
<div class="field wide"><label for="np-customer">Номер клиента</label>\
<input id="np-customer" type="text" name="project.customer_ref" value="{{ request.values.project.customer_ref }}">\
<span class="meta">Номер с карточки клиента; пусто — без клиента. <a href="/list_customers">Клиенты</a></span></div>
</fieldset>
<fieldset class="four"><legend>Объект</legend>
<div class="field span3"><label for="np-address">Адрес *</label><input id="np-address" type="text" name="project.address" value=""></div>
<div class="field"><label for="np-kind">Тип объекта</label><select id="np-kind" name="project.object_kind">""" \
    + OBJECT_KIND_OPTIONS.replace("kind ==", "request.values.project.object_kind ==") + """</select></div>
<div class="field"><label for="np-area">Площадь, м²</label><input id="np-area" type="text" name="project.floor_area" value="" inputmode="decimal"></div>
<div class="field"><label for="np-rooms">Комнат</label><input id="np-rooms" type="number" name="project.rooms_count" value="" min="1"></div>
<div class="field"><label for="np-floor">Этаж</label><input id="np-floor" type="number" name="project.floor" value=""></div>
</fieldset>
<div class="row"><button type="submit" class="primary">Создать проект</button><span class="meta">* обязательные поля</span></div>
</form></section></main>"""

PROJECT_CARD = """<main>{% if answer.changed %}<p class="ok" role="status">Изменения сохранены.</p>{% endif %}
{% if answer.card is ProjectCard %}
<div><a href="/?list_choice=">← Все проекты</a>
<div class="row"><h1>{{ card.display_name }}</h1>\
{% if card.status == ProjectStatus.archived %}<span class="badge grey" title="{{ card.status | label:project_status }}">{{ card.status | label:project_status }}{% if card.archived_on %} с {{ card.archived_on | date }}{% endif %}</span>\
{% else %}<span class="badge" title="{{ card.status | label:project_status }}">{{ card.status | label:project_status }}</span>{% endif %}</div>
<p class="meta">Номер {{ card.project_id }} · версия {{ card.revision }} · создан {{ card.created_at | datetime }} · изменён {{ card.last_changed_at | datetime }}</p></div>
<div class="cols"><div class="main">
<section class="card" aria-labelledby="edit-project"><h2 id="edit-project">Данные проекта</h2>
<form method="post" action="/correct_project?target={{ card.project_id | url }}" class="stack">""" + CSRF + """\
<input type="hidden" name="stated_version" value="{{ card.revision }}">
<fieldset><legend>Проект</legend>
<div class="field"><label for="p-name">Название *</label><input id="p-name" type="text" name="project.display_name" value="{{ card.display_name }}"></div>
<div class="field"><label for="p-alias">Короткое имя</label><input id="p-alias" type="text" name="project.alias" value="{{ card.alias }}" maxlength="40"></div>
<div class="field wide"><label for="p-customer">Номер клиента</label><input id="p-customer" type="text" name="project.customer_ref" value="{{ card.customer_ref }}"></div>
</fieldset>
<fieldset class="four"><legend>Объект</legend>
<div class="field span3"><label for="p-address">Адрес *</label><input id="p-address" type="text" name="project.address" value="{{ card.object_facts.address }}"></div>
<div class="field"><label for="p-kind">Тип объекта</label><select id="p-kind" name="project.object_kind">""" \
    + OBJECT_KIND_OPTIONS.replace("kind ==", "card.object_facts.object_kind ==") + """</select></div>
<div class="field"><label for="p-area">Площадь, м²</label><input id="p-area" type="text" name="project.floor_area" value="{{ card.object_facts.floor_area_m2 }}" inputmode="decimal"></div>
<div class="field"><label for="p-rooms">Комнат</label><input id="p-rooms" type="number" name="project.rooms_count" value="{{ card.object_facts.rooms_count }}" min="1"></div>
<div class="field"><label for="p-floor">Этаж</label><input id="p-floor" type="number" name="project.floor" value="{{ card.object_facts.floor }}"></div>
</fieldset>
<div><button type="submit" class="primary">Сохранить изменения</button></div></form></section>
<section class="card" aria-labelledby="rooms"><h2 id="rooms">Помещения</h2>
<ul class="plain">{% for r in card.rooms %}<li><span>{{ r.name }}</span><span class="meta">добавлено {{ r.added_at | datetime }}</span></li>\
{% else %}<li class="muted">Помещений пока нет.</li>{% endfor %}</ul>
{% let room_request = mint() %}<form method="post" action="/add_room?target={{ card.project_id | url }}" class="row">""" + CSRF + """\
<input type="hidden" name="request_id" value="{{ room_request }}">
<div class="field"><label for="room-name">Новое помещение</label><input id="room-name" type="text" name="room_name" value=""></div>
<button type="submit" class="secondary">Добавить</button></form></section>
</div><aside>
<section class="card"><h3>Клиент</h3>{% if card.customer_ref %}\
<a href="/read_customer?target={{ card.customer_ref | url }}">Открыть карточку клиента →</a>{% else %}<p class="muted">Не указан.</p>{% endif %}</section>
<section class="card"><h3>Ссылки на материалы</h3><p class="meta">Смета, фото, отчёты, опубликованные для проекта.</p>\
<a href="/list_pointers?target={{ card.project_id | url }}">Открыть список ссылок →</a></section>
{% if card.status == ProjectStatus.archived %}<section class="card danger"><h3>Удалить проект</h3>
<form method="post" action="/show_confirmation?target={{ card.project_id | url }}" class="stack">""" + CSRF + """\
<input type="hidden" name="confirm_action" value="erase_project">\
<input type="hidden" name="stated_version" value="{{ card.revision }}"><input type="hidden" name="confirmation_value" value="">
<label class="choice"><input type="radio" name="erasure" value="anonymise" checked> <span><strong>{{ ProjectErasure.anonymise | label:project_erasure }}</strong><br>\
<span class="meta">Название, адрес, клиент и помещения удаляются; остаётся номер проекта, чтобы сметы и фактуры не потеряли объект.</span></span></label>
<label class="choice"><input type="radio" name="erasure" value="delete_whole"> <span><strong>{{ ProjectErasure.delete_whole | label:project_erasure }}</strong><br>\
<span class="meta">Проект и его помещения удаляются вместе с номером.</span></span></label>
<div><button type="submit" class="danger">Удалить…</button></div></form></section>
{% else %}<section class="card"><h3>Архив</h3><p class="meta">Проект перестанет быть рабочим. Данные сохранятся; после архивации проект можно будет удалить.</p>
<form method="post" action="/show_confirmation?target={{ card.project_id | url }}">""" + CSRF + """\
<input type="hidden" name="confirm_action" value="archive_project">\
<input type="hidden" name="stated_version" value="{{ card.revision }}"><input type="hidden" name="confirmation_value" value="">\
<button type="submit" class="plain">Перенести в архив…</button></form></section>{% endif %}
</aside></div>
{% else %}<div><a href="/?list_choice=">← Все проекты</a><h1>Проект обезличен</h1>
<p class="meta">Номер {{ answer.card.project_id }} · {{ answer.card.status | label:project_status }}</p></div>
<p><a href="/list_pointers?target={{ answer.card.project_id | url }}">Ссылки на материалы →</a></p>{% endif %}</main>"""

PROJECT_ERASED = """<main><p class="ok">Проект {{ answer.project_id }}: {{ answer.erasure | label:project_erasure }} — готово.</p>
<p><a href="/?list_choice=">← К проектам</a></p></main>"""

ROOM_ADDED = """<main><p class="ok">Помещение «{{ answer.room.name }}» добавлено.</p>
<p><a href="/read_project?target={{ request.target | url }}">← К проекту</a></p></main>"""

POINTER_ROW = """<td>{{ x.artifact_type }} v{{ x.version }}</td><td><span class="badge{% if x.status != PointerStatus.published %} grey{% endif %}">{{ x.status | label:pointer_status }}</span></td>\
<td>{{ x.owner_service | label:service_name }}</td><td>{% if x.uri %}{{ x.uri }}{% else %}{{ x.payload_ref }}{% endif %}</td><td class="muted">{{ x.published_at | datetime }}</td>"""

POINTERS = """<main><div><a href="/read_project?target={{ request.target | url }}">← К проекту</a><h1>Ссылки на материалы</h1></div>
<section class="card scroll"><table><thead><tr><th>Тип и версия</th><th>Статус</th><th>Сервис</th><th>Адрес</th><th>Опубликована</th><th></th></tr></thead><tbody>
{% for x in answer.pointers %}<tr>""" + POINTER_ROW + """<td>{% if x.status == PointerStatus.published %}\
<form method="post" action="/withdraw_pointer?target={{ x.pointer_id | url }}">""" + CSRF + """<button type="submit" class="plain">Отозвать</button></form>{% endif %}</td></tr>
{% else %}<tr><td colspan="6" class="muted">Ссылок пока нет.</td></tr>{% endfor %}</tbody></table></section>
<section class="card"><h2>Опубликовать ссылку</h2>
{% let pointer_request = mint() %}<form method="post" action="/publish_pointer?target={{ request.target | url }}" class="stack">""" + CSRF + """\
<input type="hidden" name="request_id" value="{{ pointer_request }}">
<fieldset>
<div class="field"><label for="pt-type">Тип материала *</label><input id="pt-type" type="text" name="pointer.artifact_type" value=""></div>
<div class="field"><label for="pt-uri">Адрес (URI)</label><input id="pt-uri" type="text" name="pointer.uri" value=""></div>
<div class="field"><label for="pt-ref">Ссылка на данные</label><input id="pt-ref" type="text" name="pointer.payload_ref" value=""></div>
<div class="field"><label for="pt-digest">Дайджест содержимого</label><input id="pt-digest" type="text" name="pointer.content_digest" value=""></div>
</fieldset><div><button type="submit" class="primary">Опубликовать</button></div></form></section></main>"""

POINTER = """<main>{% if answer.changed %}<p class="ok">Готово.</p>{% endif %}
<section class="card scroll"><table><tbody><tr>""" + POINTER_ROW + """</tr></tbody></table></section>
<p><a href="/list_pointers?target={{ answer.pointer.project_id | url }}">← К ссылкам проекта</a></p></main>"""

CUSTOMER_LIST = """<main><h1>Клиенты</h1>
<section class="card"><ul class="plain">{% for c in answer.items %}<li>{% if c is ListedCustomer %}\
<a href="/read_customer?target={{ c.customer_ref | url }}"><strong>{{ c.name }}</strong></a><span>\
{% if c.restricted_at %}<span class="badge warn">Обработка ограничена</span>{% endif %}\
{% if c.relationship_ended_on %} <span class="badge grey">Отношения завершены</span>{% endif %}</span>\
{% else %}<span class="muted">Клиент {{ c.customer_ref }}: данные стёрты</span>{% endif %}</li>\
{% else %}<li class="muted">Клиентов пока нет.</li>{% endfor %}</ul></section>
<section class="card"><h2>Новый клиент</h2>
{% let request_id = mint() %}<form method="post" action="/record_customer" class="stack">""" + CSRF + """\
<input type="hidden" name="request_id" value="{{ request_id }}">
""" + "{CUSTOMER_FIELDS}" + """
<div><button type="submit" class="primary">Записать клиента</button></div></form></section></main>"""

CUSTOMER_FIELDS = """<fieldset><legend>Контакт</legend>
<div class="field"><label for="c-name">Имя *</label><input id="c-name" type="text" name="customer.name" value="{{ CUST.name }}"></div>
<div class="field"><label for="c-kind">Тип *</label><select id="c-kind" name="customer.customer_kind">""" \
    + CUSTOMER_KIND_OPTIONS.replace("ckind ==", "CUST.customer_kind ==") + """</select></div>
<div class="field"><label for="c-phone">Телефон</label><input id="c-phone" type="text" name="customer.phone" value="{{ CUST.phone }}"></div>
<div class="field"><label for="c-email">Эл. почта</label><input id="c-email" type="text" name="customer.email" value="{{ CUST.email }}"></div>
<div class="field"><label for="c-lang">Язык общения</label><select id="c-lang" name="customer.language">""" \
    + LANGUAGE_OPTIONS.replace("lang ==", "CUST.language ==") + """</select></div>
</fieldset>
<fieldset><legend>Для счетов</legend>
<div class="field"><label for="c-tax">NIF / CIF</label><input id="c-tax" type="text" name="customer.tax_id" value="{{ CUST.tax_id }}"></div>
<div class="field"><label for="c-legal">Юридическое название</label><input id="c-legal" type="text" name="customer.legal_name" value="{{ CUST.legal_name }}"></div>
<div class="field wide"><label for="c-fiscal-address">Фискальный адрес</label><input id="c-fiscal-address" type="text" name="customer.fiscal_address" value="{{ CUST.fiscal_address }}"></div>
<div class="field"><label for="c-fiscal-postal-code">Почтовый индекс</label><input id="c-fiscal-postal-code" type="text" name="customer.fiscal_postal_code" value="{{ CUST.fiscal_postal_code }}"></div>
<div class="field"><label for="c-fiscal-city">Город</label><input id="c-fiscal-city" type="text" name="customer.fiscal_city" value="{{ CUST.fiscal_city }}"></div>
<div class="field"><label for="c-fiscal-province">Провинция</label><input id="c-fiscal-province" type="text" name="customer.fiscal_province" value="{{ CUST.fiscal_province }}"></div>
<div class="field"><label for="c-fiscal-country">Страна</label><input id="c-fiscal-country" type="text" name="customer.fiscal_country" value="{{ CUST.fiscal_country }}"></div>
</fieldset>"""

CUSTOMER = """<main>{% if answer.changed %}<p class="ok" role="status">Изменения сохранены.</p>{% endif %}
{% if answer.customer is CustomerDetail %}
<div><a href="/list_customers">← Все клиенты</a>
<div class="row"><h1>{{ c.name }}</h1>\
{% if c.restricted_at %}<span class="badge warn">Обработка ограничена с {{ c.restricted_at | date }}</span>{% endif %}\
{% if c.relationship_ended_on %}<span class="badge grey">Отношения завершены {{ c.relationship_ended_on | date }}</span>{% endif %}</div>
<p class="meta">{{ c.customer_kind | label:customer_kind }} · номер {{ c.customer_ref }} · версия {{ c.revision }} · записан {{ c.created_at | datetime }} · изменён {{ c.last_changed_at | datetime }}</p></div>
<div class="cols"><div class="main"><section class="card"><h2>Данные клиента</h2>
<form method="post" action="/correct_customer?target={{ c.customer_ref | url }}" class="stack">""" + CSRF + """\
<input type="hidden" name="stated_version" value="{{ c.revision }}">
""" + CUSTOMER_FIELDS.replace("CUST.", "c.") + """
<div><button type="submit" class="primary">Сохранить изменения</button></div></form></section></div>
<aside><section class="card"><h3>Статус данных</h3>
{% if c.restricted_at %}{% include mark_lift %}{% else %}{% include mark_restrict %}{% endif %}
{% if c.relationship_ended_on %}{% include mark_resume %}{% else %}{% include mark_end %}{% endif %}</section>
<section class="card"><h3>Проекты клиента</h3><p class="meta">Номер клиента для формы проекта: {{ c.customer_ref }}</p>\
<a href="/?list_choice=">Перейти к проектам →</a></section>
<section class="card danger"><h3>Стереть данные клиента</h3>
<p class="meta">Имя, контакты и данные для счетов удаляются безвозвратно. Остаётся только номер клиента, чтобы проекты по-прежнему на него ссылались.</p>
<form method="post" action="/erase_customer?target={{ c.customer_ref | url }}">""" + CSRF + """\
<input type="hidden" name="stated_version" value="{{ c.revision }}"><button type="submit" class="danger">Стереть данные</button></form></section>
</aside></div>
{% else %}<div><a href="/list_customers">← Все клиенты</a><h1>Данные клиента стёрты</h1>
<p class="meta">Номер {{ answer.customer.customer_ref }} · стёрты {{ answer.customer.erased_at | datetime }}</p></div>{% endif %}</main>"""


def _mark(transition, with_date):
    date = ("""<div class="field"><label for="end-date">Дата окончания отношений</label>\
<input id="end-date" type="date" name="end_date" value=""><span class="meta">Пусто — сегодня.</span></div>"""
            if with_date else """<input type="hidden" name="end_date" value="">""")
    return ("""<form method="post" action="/mark_customer?target={{ c.customer_ref | url }}" class="stack">""" + CSRF
            + f"""<input type="hidden" name="transition" value="{transition}">"""
            + """<input type="hidden" name="stated_version" value="{{ c.revision }}">""" + date
            + f"""<div><button type="submit" class="secondary">{{{{ CustomerTransition.{transition} | label:customer_transition }}}}</button></div></form>""")


SESSION_LIST = """<main><h1>Сессии агента</h1><section class="card scroll"><table><thead><tr><th>Сессия</th><th>Начата</th>\
<th>Проектов выдано</th><th>Запрос доступа</th></tr></thead><tbody>
{% for s in answer.items %}<tr><td><a href="/read_session?target={{ s.access.session_id | url }}">{{ s.access.session_id }}</a></td>\
<td class="muted">{{ s.registered_at | datetime }}</td><td>{% for g in s.access.granted_project_ids %}{{ g }} {% else %}—{% endfor %}</td>\
<td>{% if s.access.request_pending %}<span class="badge warn">ждёт ответа</span> {{ s.request_text }}{% else %}—{% endif %}</td></tr>
{% else %}<tr><td colspan="4" class="muted">Сессий нет.</td></tr>{% endfor %}</tbody></table></section></main>"""

SESSION_ACCESS = """<main>{% if answer.changed %}<p class="ok" role="status">Готово.</p>{% endif %}
<div><a href="/list_sessions">← Все сессии</a><h1>Сессия {{ a.session_id }}</h1>
<p class="meta">Версия доступа {{ a.access_version }}{% if a.active_project_id %} · активный проект {{ a.active_project_id }}{% endif %}</p></div>
{% if a.request_pending %}<section class="card"><h2>Запрос доступа</h2><div class="row">
<form method="post" action="/answer_access_request?target={{ a.session_id | url }}" class="row">""" + CSRF + """\
<input type="hidden" name="stated_version" value="{{ a.access_version }}"><input type="hidden" name="access_answer.answer_kind" value="grant">
<div class="field"><label for="g-project">Номер проекта</label><input id="g-project" type="text" name="access_answer.project_id" value="" required></div>
<div class="field"><label for="g-active">Сделать активным</label><select id="g-active" name="access_answer.make_active">\
<option value="false">Нет</option><option value="true">Да</option></select></div>
<button type="submit" class="primary">Выдать проект</button></form>
<form method="post" action="/answer_access_request?target={{ a.session_id | url }}">""" + CSRF + """\
<input type="hidden" name="stated_version" value="{{ a.access_version }}"><input type="hidden" name="access_answer.answer_kind" value="decline">\
<input type="hidden" name="access_answer.project_id" value=""><input type="hidden" name="access_answer.make_active" value="">\
<button type="submit" class="plain">Отклонить</button></form></div></section>{% endif %}
<section class="card"><h2>Выданные проекты</h2><ul class="plain">{% for g in a.granted_project_ids %}<li><span>{{ g }}{% if g == a.active_project_id %} <span class="badge">активный</span>{% endif %}</span><span class="row">
<form method="post" action="/set_active_project?target={{ a.session_id | url }}">""" + CSRF + """\
<input type="hidden" name="stated_version" value="{{ a.access_version }}"><input type="hidden" name="project_id" value="{{ g }}"><button type="submit" class="secondary">Сделать активным</button></form>
<form method="post" action="/revoke_project?target={{ a.session_id | url }}">""" + CSRF + """\
<input type="hidden" name="stated_version" value="{{ a.access_version }}"><input type="hidden" name="project_id" value="{{ g }}"><button type="submit" class="plain">Отозвать</button></form></span></li>
{% else %}<li class="muted">Ни одного.</li>{% endfor %}</ul>
<form method="post" action="/set_active_project?target={{ a.session_id | url }}">""" + CSRF + """\
<input type="hidden" name="stated_version" value="{{ a.access_version }}"><input type="hidden" name="project_id" value=""><button type="submit" class="plain">Снять активный проект</button></form></section>
<section class="card"><h2>Выдать проект</h2>
<form method="post" action="/grant_project?target={{ a.session_id | url }}" class="row">""" + CSRF + """\
<input type="hidden" name="stated_version" value="{{ a.access_version }}">
<div class="field"><label for="gp-project">Номер проекта</label><input id="gp-project" type="text" name="project_id" value="" required></div>
<div class="field"><label for="gp-active">Сделать активным</label><select id="gp-active" name="make_active"><option value="false">Нет</option><option value="true">Да</option></select></div>
<button type="submit" class="primary">Выдать</button></form></section>
<section class="card danger"><h3>Завершить сессию</h3>
<form method="post" action="/end_session?target={{ a.session_id | url }}">""" + CSRF + """\
<input type="hidden" name="stated_version" value="{{ a.access_version }}"><button type="submit" class="danger">Завершить</button></form></section></main>"""

AUDIT = """<main><h1>Журнал</h1><section class="card scroll"><table><thead><tr><th>№</th><th>Когда</th><th>Кто</th><th>Что</th><th>Предмет</th></tr></thead><tbody>
{% for e in answer.entries %}<tr><td>{{ e.sequence_number }}</td><td class="muted">{{ e.recorded_at | datetime }}</td>\
<td>{{ e.principal.principal_kind | label:principal_kind }}{% if e.principal.service %} · {{ e.principal.service | label:service_name }}{% endif %}</td>\
<td>{{ e.action | label:audit_action }}{% if e.erased_before %} (до {{ e.erased_before | date }}){% endif %}</td>\
<td>{% if e.subject is ProjectSubject %}проект {{ e.subject.project_id }}{% elif e.subject is CustomerSubject %}клиент {{ e.subject.customer_ref }}\
{% elif e.subject is SessionProjectSubject %}сессия {{ e.subject.session_id }} · проект {{ e.subject.project_id }}\
{% elif e.subject is ImportSubject %}импорт {{ e.subject.file_digest }}{% else %}—{% endif %}</td></tr>
{% else %}<tr><td colspan="5" class="muted">Записей нет.</td></tr>{% endfor %}</tbody></table></section>
<section class="card danger"><h3>Стереть записи журнала</h3>
<form method="post" action="/show_confirmation" class="row">""" + CSRF + """\
<input type="hidden" name="confirm_action" value="erase_audit_entries"><input type="hidden" name="stated_version" value=""><input type="hidden" name="confirmation_value" value="">
<div class="field"><label for="erase-before">Записи до даты</label><input id="erase-before" type="date" name="erase_before" value=""></div>
<button type="submit" class="danger">Стереть…</button></form></section></main>"""

PICKS_FIELDS = """{% for i, p in PICKS %}<fieldset><legend>Проект {{ p.project_id }}</legend>\
<input type="hidden" name="import_choices.picks.{{ i }}.project_id" value="{{ p.project_id }}">
<div class="field"><label>Название</label><input type="text" name="import_choices.picks.{{ i }}.display_name" value="{{ p.display_name }}"></div>
<div class="field"><label>Короткое имя</label><input type="text" name="import_choices.picks.{{ i }}.alias" value="{{ p.alias }}"></div></fieldset>{% endfor %}"""

CUSTOMERS_FIELDS = """{% for i, c in CUSTOMERS %}<fieldset><legend>Клиент из VPS: {{ c.v1_value }}</legend>\
<input type="hidden" name="import_choices.customers.{{ i }}.v1_value" value="{{ c.v1_value }}">
<div class="field"><label>Имя</label><input type="text" name="import_choices.customers.{{ i }}.name" value="{{ c.name }}"></div>
<div class="field"><label>Тип</label><select name="import_choices.customers.{{ i }}.customer_kind"><option value="">— не указан —</option>""" \
    + CUSTOMER_KIND_OPTIONS.replace("ckind ==", "c.customer_kind ==") + """</select></div>
<div class="field"><label>Значение — NIF/CIF</label><select name="import_choices.customers.{{ i }}.is_tax_id">\
<option value="false"{% if not c.is_tax_id %} selected{% endif %}>Нет</option><option value="true"{% if c.is_tax_id %} selected{% endif %}>Да</option></select></div></fieldset>{% endfor %}"""

IMPORT_UPLOAD = """<main><h1>Импорт с VPS</h1><p class="meta">Файл {{ answer.file_digest }} · загрузка №{{ answer.upload_number }}</p>
<section class="card"><h2>Все проекты файла</h2>
<form method="post" action="/show_import_mapping" class="stack">""" \
    + PICKS_FIELDS.replace("PICKS", "answer.projects").replace("value=\"{{ p.display_name }}\"", "value=\"\"").replace("value=\"{{ p.alias }}\"", "value=\"\"") \
    + """<div><button type="submit" class="primary">Показать сопоставление</button></div></form></section>
<section class="card"><h2>По одному проекту</h2><ul class="plain">{% for p in answer.projects %}<li><span>{{ p.project_id }} · {{ p.status }}</span>\
<form method="post" action="/show_import_mapping"><input type="hidden" name="import_choices.picks.0.project_id" value="{{ p.project_id }}">\
<input type="hidden" name="import_choices.picks.0.display_name" value=""><input type="hidden" name="import_choices.picks.0.alias" value="">\
<button type="submit" class="secondary">Только этот</button></form></li>{% endfor %}</ul></section></main>"""

MAPPED_RECORDS = """
<div class="wide"><p class="meta">Помещения</p><ul class="plain">{% for r in p.rooms %}<li><span>{{ r.name }} · {{ r.room_id }}</span><span class="meta">добавлено {{ r.added_at | datetime }}</span></li>{% else %}<li class="muted">Нет.</li>{% endfor %}</ul></div>
<div class="wide"><p class="meta">Ссылки на материалы</p><ul class="plain">{% for x in p.pointers %}<li><span>{{ x.artifact_type }} v{{ x.version }} · {{ x.pointer_id }} · {{ x.status | label:pointer_status }} · {{ x.owner_service | label:service_name }}{% if x.uri %} · {{ x.uri }}{% endif %}{% if x.payload_ref %} · {{ x.payload_ref }}{% endif %}{% if x.content_digest %} · {{ x.content_digest }}{% endif %}</span><span class="meta">опубликована {{ x.published_at | datetime }}{% if x.superseded_at %} · заменена {{ x.superseded_at | datetime }}{% endif %}</span></li>{% else %}<li class="muted">Нет.</li>{% endfor %}</ul></div>"""

MAPPED_LINKS = """
<p class="meta wide">Свяжет проекты: {% for g in c.project_ids %}{{ g }} {% else %}—{% endfor %}</p>"""

IMPORT_MAPPING = """<main><h1>Сопоставление импорта</h1><p class="meta">Файл {{ answer.file_digest }}</p>

{% if not m.clean %}<section class="alert"><strong>В сопоставлении есть ошибки</strong><ul>\
{% for x in m.malformed %}<li>{{ x.record_kind | label:record_kind }} {{ x.record_id }} (№{{ x.position }}): {% for d in x.defects %}{{ d | label:import_defect }}; {% endfor %}</li>{% endfor %}\
{% for x in m.conflicts %}<li>{{ x.record_kind | label:record_kind }} {{ x.record_id }} (№{{ x.position }}): уже есть в Registry</li>{% endfor %}\
{% for x in m.missing %}<li>{{ x.subject }}: нет значения «{{ x.field | label:mapping_field }}»</li>{% endfor %}\
{% for x in m.form_failures %}<li>{{ x.subject }}, {{ x.field | label:mapping_field }}: {{ x.kind | label:refusal_kind }}</li>{% endfor %}</ul></section>{% endif %}
<section class="card"><h2>Проекты и клиенты</h2>
<form method="post" action="/show_import_mapping" class="stack">""" \
    + PICKS_FIELDS.replace("PICKS", "m.projects").replace("</fieldset>", MAPPED_RECORDS + "</fieldset>") \
    + CUSTOMERS_FIELDS.replace("CUSTOMERS", "m.customers").replace("</fieldset>", MAPPED_LINKS + "</fieldset>") + """\
<div><button type="submit" class="secondary">Обновить сопоставление</button></div></form></section>
{% if m.clean %}<section class="card"><h2>Принять импорт</h2>
<form method="post" action="/show_confirmation" class="stack">""" + CSRF + """\
<input type="hidden" name="confirm_action" value="confirm_import"><input type="hidden" name="stated_version" value=""><input type="hidden" name="confirmation_value" value="">\
<input type="hidden" name="upload_number" value=""><input type="hidden" name="file_digest" value="">\
{% for i, p in m.projects %}<input type="hidden" name="import_choices.picks.{{ i }}.project_id" value="{{ p.project_id }}">\
<input type="hidden" name="import_choices.picks.{{ i }}.display_name" value="{{ p.display_name }}"><input type="hidden" name="import_choices.picks.{{ i }}.alias" value="{{ p.alias }}">{% endfor %}\
{% for i, c in m.customers %}<input type="hidden" name="import_choices.customers.{{ i }}.v1_value" value="{{ c.v1_value }}">\
<input type="hidden" name="import_choices.customers.{{ i }}.name" value="{{ c.name }}"><input type="hidden" name="import_choices.customers.{{ i }}.customer_kind" value="{{ c.customer_kind }}">\
<input type="hidden" name="import_choices.customers.{{ i }}.is_tax_id" value="{{ c.is_tax_id }}">{% endfor %}\
<div><button type="submit" class="primary">Принять…</button></div></form></section>{% endif %}</main>"""

IMPORT_ACCEPTED = """<main><p class="ok">Импорт принят.</p><section class="card"><h2>Проекты</h2><ul class="plain">\
{% for p in answer.projects %}<li><a href="/read_project?target={{ p.project_id | url }}">{{ p.display_name }}</a><span>{{ p.status | label:project_status }}</span></li>{% endfor %}</ul>
<h3>Новые клиенты</h3><ul class="plain">{% for c in answer.customers %}<li><span>{{ c.v1_value }}</span><a href="/read_customer?target={{ c.customer_ref | url }}">карточка →</a></li>\
{% else %}<li class="muted">Нет.</li>{% endfor %}</ul></section></main>"""

def _confirm_form(action, path, inputs):
    head = '<form method="post" action="' + path + '" class="stack">'
    versions = ('<input type="hidden" name="stated_version" value="{{ s.shown_version }}">'
                '<input type="hidden" name="confirmation_value" value="{{ s.confirmation_value }}">')
    tail = ('<div class="row"><button type="submit" class="danger">Подтвердить</button>'
            '<a href="/?list_choice=">Отмена</a></div></form>')
    return head + CSRF + versions + inputs + tail


IMPORT_INPUTS = """<input type="hidden" name="upload_number" value="{{ s.inputs.upload_number }}">\
<input type="hidden" name="file_digest" value="{{ s.inputs.file_digest }}">\
{% for i, p in s.inputs.import_choices.picks %}<input type="hidden" name="import_choices.picks.{{ i }}.project_id" value="{{ p.project_id }}">\
<input type="hidden" name="import_choices.picks.{{ i }}.display_name" value="{{ p.display_name }}"><input type="hidden" name="import_choices.picks.{{ i }}.alias" value="{{ p.alias }}">{% endfor %}\
{% for i, c in s.inputs.import_choices.customers %}<input type="hidden" name="import_choices.customers.{{ i }}.v1_value" value="{{ c.v1_value }}">\
<input type="hidden" name="import_choices.customers.{{ i }}.name" value="{{ c.name }}"><input type="hidden" name="import_choices.customers.{{ i }}.customer_kind" value="{{ c.customer_kind }}">\
<input type="hidden" name="import_choices.customers.{{ i }}.is_tax_id" value="{{ c.is_tax_id }}">{% endfor %}\
<p>Проектов: {% for p in s.inputs.import_choices.picks %}{{ p.project_id }} {% endfor %}</p>"""

CONFIRMATION = """<main class="narrow"><section class="card danger">
<p class="meta">НУЖНО ПОДТВЕРЖДЕНИЕ</p><h1>{{ s.action | label:confirmed_action }}?</h1>
{% if s.target %}<p class="meta">{{ s.target }}</p>{% endif %}
{% if s.action == ConfirmedAction.archive_project %}""" + _confirm_form("archive_project", "/archive_project?target={{ s.target | url }}", "") + """\
{% elif s.action == ConfirmedAction.erase_project %}""" + _confirm_form("erase_project", "/erase_project?target={{ s.target | url }}",
    """<input type="hidden" name="erasure" value="{{ s.inputs.erasure }}"><p>Способ: <strong>{{ s.inputs.erasure | label:project_erasure }}</strong></p>""") + """\
{% elif s.action == ConfirmedAction.confirm_import %}""" + _confirm_form("confirm_import", "/confirm_import", IMPORT_INPUTS) + """\
{% else %}""" + _confirm_form("erase_audit_entries", "/erase_audit_entries",
    """<input type="hidden" name="erase_before" value="{{ s.inputs.erase_before }}"><p>Записи до {{ s.inputs.erase_before | date }}</p>""") + """\
{% endif %}</section></main>"""

BACKUP = """<main><h1>Резервная копия</h1><section class="card">{% if answer.newest is NewestBackupFound %}\
<p>Последняя проверенная копия сделана {{ answer.newest.made_at | datetime }}.</p>\
{% elif answer.newest is NoBackup %}<p class="alert">Копий ещё нет.</p>{% else %}<p class="alert">Каталог копий недоступен.</p>{% endif %}</section></main>"""

ALIASES = {
    "project_card": ("card", "answer.card"), "customer": ("c", "answer.customer"),
    "mark_restrict": ("c", "answer.customer"), "mark_lift": ("c", "answer.customer"),
    "mark_end": ("c", "answer.customer"), "mark_resume": ("c", "answer.customer"),
    "session_access": ("a", "answer.access"), "confirmation": ("s", "answer"),
    "import_mapping": ("m", "answer.mapping"), "pointer": ("x", "answer.pointer"),
    "customer_list": ("blank", "request.values.customer"),
}


_OPT = re.compile(r'<option value="([^"]*)"\{% if ([^%]+?) %\} selected\{% endif %\}>(.*?)</option>', re.S)


def _whole_options(text):
    return _OPT.sub(lambda m: (f'{{% if {m.group(2).strip()} %}}<option value="{m.group(1)}" selected>{m.group(3)}</option>'
                               f'{{% else %}}<option value="{m.group(1)}">{m.group(3)}</option>{{% endif %}}'), text)


def _dealias(name, text):
    if name not in ALIASES:
        return text
    alias, path = ALIASES[name]
    pattern = re.compile(r"(\{\{|\{%)(.*?)(\}\}|%\})", re.S)
    def fix(match):
        inner = re.sub(rf"(?<![A-Za-z0-9_.]){alias}\.", path + ".", match.group(2))
        inner = re.sub(rf"(?<![A-Za-z0-9_.]){alias}(?=\s*(\||\}}|%|$| is| ==| !=))", path, inner)
        return match.group(1) + inner + match.group(3)
    return pattern.sub(fix, text)


TEMPLATES = {
    "page": LAYOUT, "nav": NAV, "sign_in": SIGN_IN, "refusal": REFUSAL, "body": BODY,
    "project_list": PROJECT_LIST, "project_card": PROJECT_CARD, "project_erased": PROJECT_ERASED,
    "room_added": ROOM_ADDED, "pointers": POINTERS, "pointer": POINTER,
    "customer_list": CUSTOMER_LIST.replace("{CUSTOMER_FIELDS}", CUSTOMER_FIELDS.replace("CUST.", "blank.")),
    "customer": CUSTOMER,
    "mark_restrict": _mark("restrict", False), "mark_lift": _mark("lift", False),
    "mark_end": _mark("end", True), "mark_resume": _mark("resume", False),
    "session_list": SESSION_LIST, "session_access": SESSION_ACCESS, "audit": AUDIT,
    "import_upload": IMPORT_UPLOAD, "import_mapping": IMPORT_MAPPING, "import_accepted": IMPORT_ACCEPTED,
    "confirmation": CONFIRMATION, "backup": BACKUP,
}
TEMPLATES = {name: _whole_options(_dealias(name, text)) for name, text in TEMPLATES.items()}

VOCABULARIES = {
    "project_status": "ProjectStatus", "object_kind": "ObjectKind", "customer_kind": "CustomerKind",
    "customer_language": "CustomerLanguage", "project_erasure": "ProjectErasure",
    "customer_transition": "CustomerTransition", "confirmed_action": "ConfirmedAction",
    "pointer_status": "PointerStatus", "service_name": "ServiceName", "principal_kind": "PrincipalKind",
    "record_kind": "RecordKind", "mapping_field": "MappingField", "refusal_code": "RefusalCode",
    "audit_action": "AuditAction", "import_defect": "ImportDefect", "refusal_kind": "RefusalKind",
}

LABELS = {
    name: {"constant": constant, "key": "key", "text": "text", "positions": None, "vocabulary": VOCABULARIES[name]}
    for name, constant in {
        "project_status": "PROJECT_STATUS_LABELS", "object_kind": "OBJECT_KIND_LABELS",
        "customer_kind": "CUSTOMER_KIND_LABELS", "customer_language": "CUSTOMER_LANGUAGE_LABELS",
        "project_erasure": "PROJECT_ERASURE_LABELS", "customer_transition": "CUSTOMER_TRANSITION_LABELS",
        "confirmed_action": "CONFIRMED_ACTION_LABELS", "pointer_status": "POINTER_STATUS_LABELS",
        "service_name": "SERVICE_NAME_LABELS", "principal_kind": "PRINCIPAL_KIND_LABELS",
        "record_kind": "RECORD_KIND_LABELS", "mapping_field": "MAPPING_FIELD_LABELS",
        "refusal_code": "REFUSAL_CODE_LABELS", "audit_action": "AUDIT_ACTION_LABELS",
        "import_defect": "IMPORT_DEFECT_LABELS", "refusal_kind": "REFUSAL_KIND_LABELS",
    }.items()
}

BACKEND_IR = {
    "kind": "html_pages_backend", "schema_version": 2,
    "backend": {"emitter": "python_html_pages_v1"},
    "wiring": {"module": "owner_pages", "function": "render_owner_page", "models_module": "app.models",
               "data_provider_module": "app.data_provider",
               "record_items": {"module": "app.model_fields", "function": "model_items"}},
    "entry": "page",
    "templates": TEMPLATES,
    "ports": {"mint": {"module": "app.random_values", "function": "mint_identity"}},
    "labels": LABELS,
    "formats": {"date": "%d.%m.%Y", "datetime": "%d.%m.%Y %H:%M", "timezone": "Europe/Madrid"},
    "forms": {
        "routes": {"constant": "OWNER_ACTIONS", "action": "action", "method": "method", "path": "path", "change": "is_change"},
        "fields": {"constant": "OWNER_ACTION_FIELDS", "action": "action", "field": "field", "position": "OWNER_FORM_POSITION_MARK", "separator": "OWNER_FORM_PATH_SEPARATOR"},
        "controls": {"constant": "OWNER_ACTION_CONTROLS", "action": "action", "control": "control", "link": "link", "form": "form"},
        "delegates": {"constant": "CONFIRMED_OWNER_ACTIONS", "selector": "confirm_action", "key": "confirm_action", "action": "owner_action"},
        "csrf": "OWNER_CSRF_FIELD",
        "target": "OWNER_TARGET_PARAMETER",
        "navigation": {"constant": "OWNER_NAVIGATION_ACTIONS", "template": "nav"},
    },
}

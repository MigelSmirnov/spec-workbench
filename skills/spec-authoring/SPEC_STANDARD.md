# Стандарт создания спецификации (global_spec.json)

Короткий индекс для точечных правок: [SPEC_STANDARD_INDEX.md](SPEC_STANDARD_INDEX.md).

## Зачем

Спецификация — единый источник правды о проекте. По ней:
- нормализатор строит модуль-центричную структуру
- билдер собирает контекст для каждого модуля
- агент-сборщик исправляет шумный код
- линкер верифицирует межмодульные вызовы

Если спека полная и точная — сборка проходит чисто. Если дырявая — агент будет угадывать и ошибаться.

---

## Структура файла

```json
{
  "standard_version": 2,
  "contracts": { ... },
  "notes": [ ... ],
  "config": { ... },
  "models": { ... },
  "implementation_obligations": { ... },
  "rules": { ... },
  "persistence": { ... },
  "properties": { ... },
  "determinism": { ... },
  "imports": { ... },
  "module_functions": { ... },
  "module_order": [ ... ],
  "function_order": [ ... ],
  "module_paths": { ... },
  "default_module": "app"
}
```

`standard_version` — обязательная целочисленная редакция этого стандарта.
Отсутствующее или неизвестное значение является BLOCK: умолчание и чтение по
«ближайшей» версии запрещены. Нормализатор сохраняет значение без изменения;
editor, deploy, handoff, verification и terminal OTK записывают его в lineage
рядом с хэшами base и normalized spec. Изменение нормативного прочтения
существующего ключа требует новой редакции, даже если JSON-форма не изменилась.

---

## Архитектура создаваемого кода

Фабрика генерирует код с помощью LLM, поэтому спека должна задавать не только список функций, но и устойчивую архитектуру. Предпочтение отдаётся **глубоким модулям**: модуль должен иметь ясную ответственность, скрывать внутренние детали и отдавать наружу небольшой публичный API через `imports.internal`.

**Правила:**
- Модуль не обязан быть одним файлом. Если смысловой шов очевиден, лучше выделить новый модуль/файл через `module_paths`, чем наращивать один большой скрипт.
- Допустимы широкие правки спеки, если они нужны для глубоких модулей: перенос функций между модулями, выделение guard/helper/policy/catalog модулей, уточнение `module_order`, `imports.internal`, `module_paths`.
- Широкая правка спеки не должна менять продуктовую семантику сама по себе. Если меняется поведение, это должно быть явно отражено в notes/contracts/rules и проходить валидацию.
- Не складывай данные в notes. Поведение остаётся в notes, а значения, таблицы, словари, лимиты и политики выносятся в `config`, `models` или `rules`.
- Модуль `api` должен оставаться тонким роутером: HTTP wiring, auth/dependencies, request/response boundary. Бизнес-логика, policy checks, artifact guards, storage rules и rendering должны жить в отдельных модулях.
- Если endpoint начинает концентрировать много требований разных типов, это сигнал к декомпозиции, а не к добавлению ещё notes в router.

---

## 1. contracts

**Что это:** точные сигнатуры всех функций и методов проекта.

**Формат ключа:**
- Обычная функция: `"function_name"`
- Метод класса: `"ClassName.method_name"`

**Формат значения:** строка с типизированной сигнатурой Python.

**Правила:**
- Каждая публичная и приватная функция должна быть в contracts
- Сигнатура должна включать все аргументы с типами и возвращаемый тип
- `self` указывается для методов
- Дефолтные значения указываются: `db_path: str = DB_PATH`
- Используй реальные имена типов из проекта, не абстракции

```json
{
  "contracts": {
    "validate_file": "(file_bytes: bytes, filename: str) -> tuple[bool, str]",
    "extract_images": "(file_bytes: bytes, filename: str) -> list[Image.Image]",
    "Database.__init__": "(self, db_path: str = DB_PATH) -> None",
    "Database.save_result": "(self, meta: ProjectMeta, result: RecognitionResult) -> int",
    "ClaudeClient.recognize": "(self, image: Image.Image) -> RecognitionResult"
  }
}
```

**Частые ошибки:**
- Пропущен `self` у методов
- Не указан тип возврата (`-> None` тоже нужен)
- Имя в contracts не совпадает с реальным именем функции

---

## 2. notes

**Что это:** конкретные требования к реализации каждой функции.

**Формат:** массив строк. Каждая строка ДОЛЖНА начинаться с имени функции/метода/модуля и двоеточия. Новый стандарт notes использует classified prose:

```
"function_name: [NOTE_CLASS] описание требования"
"ClassName.method_name: [NOTE_CLASS] описание требования"
"module_name: [NOTE_CLASS] описание требования"
```

`[NOTE_CLASS]` — машинно-читаемый маркер из закрытого реестра классов. Человеческий текст после маркера остаётся основным semantic payload для LLM/codegen. Маркер не должен превращать note в псевдокод.

**Правила:**

### Обязательный префикс
```
ПРАВИЛЬНО: "parse_response: [VALIDATION_ERROR] MUST raise ValueError when JSON cannot be parsed"
ПРАВИЛЬНО: "Database.__init__: [BEHAVIOR] MUST open the file named by the imported DATABASE_FILE_NAME constant"

НЕПРАВИЛЬНО: "opens sqlite3.connect and calls _create_tables"
НЕПРАВИЛЬНО: "__init__: opens sqlite3.connect"  ← неоднозначно, чей __init__?
```

Для методов всегда используй полное имя `ClassName.method_name`, не голое имя метода. `__init__`, `to_dict`, `from_dict`, `close` — без класса невозможно определить принадлежность.

### Требование пишется модальностью

Note — требование к функции только тогда, когда в ней есть положительная
модальность: `MUST`, `SHOULD` или `MAY`, за которой не следует `NOT`. Каждая
функция из `contracts`, которую генерирует LLM, обязана иметь хотя бы одну note
с её точным префиксом, семантическим классом (любым, кроме `[TEST_EVIDENCE]` и
`[FALLBACK]`) и положительной модальностью; иначе генератор фабрики её не
генерирует (`tools/spec_underspec_gate.py`). Note только с запретом
(`MUST NOT …`) или в повелительном наклонении («Returns …») требованием не
является, даже если описывает поведение верно.

```
ПРАВИЛЬНО:   "parse_token: [VALIDATION_ERROR] MUST raise ValueError for a token without the separator"
НЕПРАВИЛЬНО: "parse_token: [VALIDATION_ERROR] Raise ValueError for a token without the separator"
НЕПРАВИЛЬНО: "parse_token: [SECURITY_BOUNDARY] MUST NOT touch storage"  ← единственная note: только запрет
```

### Модуль-level notes
Для общих правил модуля, не привязанных к конкретной функции, обязательно используй точный префикс модуля:

```
"image_pipeline: [RETURN_SHAPE] All public functions return PIL.Image.Image, never numpy array"
"logging: [DEPENDENCY_BOUNDARY] Use logging.getLogger(__name__) for all warnings"
```

Нота без префикса запрещена. Нормализатор разрешает адресата только тремя
механизмами: точный `function_name:`, точный `ClassName.method_name:` и точный
`module_name:`. Поиск имён и ключевых слов в теле ноты, контекстные hints и
падение в `default_module` не являются допустимыми механизмами. Если префикс не
соответствует явно объявленной функции, методу или модулю, нормализация
завершается ошибкой до генерации.

### Реестр классов notes

Класс выбирается по основной роли note, а не по продуктовой теме. Нельзя плодить классы вида `CIRCUIT_LOGIC`, `OCR_LOGIC`, `RENDERING_BUSINESS_RULE`: это продуктовая таксономия, не стандарт notes.

Текущий реестр:
- `[BEHAVIOR]` — доменное поведение, когда более точный generic-класс не подходит.
- `[CONFIG_REFERENCE]` — требование ссылается на `= config.*`. Адрес законен только для листов,
  перечисленных в §15.3.1 для редакции 2; настройку, которую читает генерируемый код, note называет
  полем объекта настроек (§6.11). Только редакция 2: в редакции 3 класса нет (§15.3.1).
- `[MODEL_REFERENCE]` — требование ссылается на `= models.*`: закрытое перечисление или схему модели.
- `[RULE_REFERENCE]` — требование ссылается на `= rules.*`. Адрес законен только внутри IR
  детерминированного backend-а (§15.3.1); значение политики, которое читает генерируемый код, note
  называет именем импортируемой константы (§6.10). Только редакция 2: в редакции 3 класса нет (§15.3.1).
- `[FORBIDDEN_ACTION]` — запрет действия: MUST NOT, never, no file I/O, no direct access.
- `[SCHEMA_CONSTRAINT]` — форма модели/DTO/полей, required/optional/no extra fields.
- `[VALIDATION_ERROR]` — invalid/unsupported/missing input, raise/reject/error response.
- `[RETURN_SHAPE]` — структура возвращаемого значения или response shape.
- `[FIELD_ASSIGNMENT]` — присваивание/заполнение конкретного поля.
- `[FIELD_PROJECTION]` — перенос/проекция полей из одного объекта/слоя в другой.
- `[DETERMINISM_OR_ORDERING]` — стабильный порядок, deterministic ids, неизменность результата.
- `[PROVENANCE]` — источник данных, source_ref, tracking, audit trail.
- `[SECURITY_BOUNDARY]` — auth/owner scoping/access control/security boundary.
- `[PATH_OR_ARTIFACT_POLICY]` — artifact kind, path safety, file/artifact access policy.
- `[DEPENDENCY_BOUNDARY]` — allowed imports, layering, module dependency direction.
- `[TEST_EVIDENCE]` — проверочное ожидание, fixture/evidence, regression evidence.
- `[FALLBACK]` — degraded behavior, fallback path, tolerated incomplete input.
- `[ORCHESTRATION]` — wiring/orchestration: register route, import-and-call, thin wrapper, exception handler.

Если note смешивает несколько ролей, выбери primary class по смыслу, потеря которого сильнее изменит generated behavior. Не расщепляй note механически ради классификации, если это только ухудшает читаемость.

### Что включать в notes

**Поведение:**
```
"parse_response: [FALLBACK] if json.loads fails MUST attempt to extract JSON from raw text"
"ClaudeClient.recognize: [VALIDATION_ERROR] wrap API call in try/except anthropic.APIError and return a user-facing error"
```

**Формат данных:**
```
"ClaudeClient.recognize: [SCHEMA_CONSTRAINT] message format uses role/content parts accepted by the provider client"
"Database._create_tables: [SCHEMA_CONSTRAINT] creates the required storage table columns"
```

**Граничные случаи:**
```
"validate_item: [VALIDATION_ERROR] quantity must be int >= 1; if validation fails return None"
"export_excel: [FALLBACK] if items is empty, write an empty-result message in the output sheet"
```

**Промпты (для модулей с LLM-вызовами):**
```
"RECOGNITION_PROMPT: [BEHAVIOR] module-level constant instructs the model to return only raw JSON, no markdown"
```

**Что НЕ включать:**
- Очевидные вещи: `"save_result: saves result to database"` — это и так понятно из имени
- Реализацию: не пиши алгоритм построчно, пиши требования к поведению
- Дублирование contracts: сигнатура уже есть в contracts, не повторяй
- Inline-данные: таблицы соответствий, allow-lists, пороги, TTL, пути, рейтинги, размеры, словари alias'ов. Значение размещается процедурой 15.2 и доходит до кода одним из трёх путей §15.3.1; note называет
  перечисление адресом `= models.SomeStatus` (член — его именем рядом с адресом, §15.3.1),
  константу — именем импортируемого символа
  (`the imported RETRY_LIMIT constant`), настройку — полем объекта настроек. Форма
  `MUST use = rules.some_policy` для значения, которое читает генерируемый код, невалидна: модель не
  получает значений (§15.9). Адрес называет значение, которое уже размещено,
  и не размещает значения, записанного рядом прозой. Таблица — это когда по
  члену перечисления выбирается значение: член другого перечисления, код,
  категория. Такое соответствие — само значение, таблица соответствий, даже
  когда оно сводится к «один член — одно, остальные — другое»; подмножество
  членов, задающее категорию, — allow-list. Код читает их как константу
  поставщика данных (§15.3.1, §6.10), а не как прозу рядом с `= models.X`.
  Условие, по которому член выбирает, что делает код, — не таблица и
  остаётся прозой.

**Несовпадение форм на стыке вызова:**

Если caller располагает данными в форме, отличной от контракта callee, это
поведение принадлежит конкретному вызову и записывается классифицированной
нотой caller-а, например:

```text
process_upload: [ORCHESTRATION] MUST call validate_file with the uploaded byte content and filename and MUST read the byte content once
```

Владелец такой ноты — caller/callsite, не callee. Нота остаётся требованием к
поведению: выражения, вызовы методов, точечная навигация и строковый
микро-синтаксис в ней запрещены. Нормативные значения размещаются процедурой
15.2 и адресуются ссылкой. Если точный внешний способ извлечения значения
является частью контракта, он объявляется отдельным портом/контрактом, а не
прячется псевдокодом в note.

---

## 4. config

**Что это:** runtime/product configuration: плоские значения, лимиты, пути, TTL, feature knobs, списки разрешённых пользовательских ключей.

```json
{
  "config": {
    "role": "data",
    "schema_version": 1,
    "public_calc": {
      "rate_limit": {
        "max_requests": 20,
        "window_seconds": 3600
      }
    }
  }
}
```

**Правила:**
- `role` имеет служебное значение `"data"`; `schema_version` на верхнем уровне — целое число версии секции.
- Имена `role` и `schema_version` зарезервированы и не используются внутри вложенных namespace.
- В `config` идут небольшие runtime/product knobs, которые могут меняться независимо от моделей предметной области.
- Значение `config`, которое читает генерируемый код, доходит до него через модуль настроек запуска
  (§6.11), а не адресом в note: note называет поле объекта настроек. В редакции 2 адрес `= config.*` в
  note законен ещё для `= config.persistence.<имя>_table_name` и
  `= config.persistence.storage_schema_revision`; в редакции 3 адресов `= config.*` в note нет (§15.3.1).
- Не клади в `config` большие структурные доменные таблицы, enum definitions или Pydantic schema semantics.

---

## 5. models

**Что это:** описание dataclass'ов и DTO проекта.

```json
{
  "models": {
    "role": "data",
    "schema_version": 1,
    "RecognitionResult": {
      "identity": "value",
      "fields": {
        "items": "list[SpecItem]",
        "raw_response": "str",
        "model_used": "str",
        "processing_time": "float",
        "image_hash": "str"
      }
    }
  }
}
```

**Правила:**
- `role` имеет служебное значение `"data"`; `schema_version` на верхнем
  уровне — целое число версии секции. Имена зарезервированы и не являются
  объявлениями моделей.
- Указывай все поля с типами
- Если поле имеет default — укажи в типе: `"str = ''"` или добавь note
- Модели должны совпадать с реальными dataclass'ами в `models.py`
- Каждая runtime-модель без `kind` обязана объявлять
  `identity: "value"|"entity"`; модели с `kind` поле `identity` не содержат.
- Большие структурные доменные справочники и catalog/mapping tables тоже живут в `models`, если это domain taxonomy или upstream/downstream contract. Справочник, который читает генерируемый код, доставляет константа поставщика данных (§15.3.1): запись `models` с таким `kind` до кода не доходит.
- Не смешивай таблицы только потому, что у них похожая форма. Решение о merge/split принимается по change-axis: что меняется вместе и по одной причине.

### kind моделей

Запись в `models` может объявлять `kind`. Реестр закрытый:

| `kind` | Значение |
| --- | --- |
| (отсутствует) | обычная модель-произведение: `fields` обязательны |
| `enum` | перечисление с закрытым списком значений |
| `mapping`, `vocabulary`, `catalog` | структурные spec-данные (read-only справочники), не runtime-DTO |
| `discriminated_union` | именованный тип-сумма (см. ниже) |
| `interface` | порт с методами, объявленными в `contracts` (см. ниже) |

Неизвестный `kind` делает спеку невалидной; компилятор обязан отказать
(fail-closed), а не эмитить заглушку.

### kind: discriminated_union

Тип-сумма: значение — ровно один из закрытого списка вариантов, выбираемый по
полю-дискриминатору. Вторая половина алгебры типов рядом с моделью-произведением;
эквиваленты — OpenAPI `oneOf` + `discriminator`, protobuf `oneof`.

```json
"TypedValue": {
  "kind": "discriminated_union",
  "discriminator": "value_type",
  "variants": ["StringValue", "IntegerValue", "DecimalValue", "BooleanValue"]
}
```

**Правила (нарушение = невалидная спека):**
- `discriminator` и непустой `variants` обязательны; `fields` отсутствует или пуст
- каждый variant — объявленная в этой же спеке модель с `fields`
- каждый variant содержит поле с именем дискриминатора типа `Literal['…']`
  с уникальным в пределах union значением
- union внутри union (variant с `kind: discriminated_union`) запрещён
- union — именованный тип: употребим в полях моделей и сигнатурах contracts
  наравне с моделями

Семантика: при десериализации variant выбирается по значению дискриминатора.
Форма эмиссии (например, `Annotated[Union[…], Field(discriminator=…)]`) —
деталь компилятора: backend вправе эмитить alias для именованной конструкции
языка, но произвольный `type_alias` в спеке запрещён.

### kind: interface

Порт: узкая граница, за которой прячется реализация (repository, unit of work,
authorizer, gateway). Интерфейс не вводит нового синтаксиса сигнатур — методы
объявляются в `contracts` под ключами `ИмяИнтерфейса.метод`, как обычные
классовые методы:

```json
"models": {
  "DiagramRepository": { "kind": "interface" }
},
"contracts": {
  "DiagramRepository.get": "(self, diagram_id: DiagramId) -> Diagram | None",
  "DiagramRepository.save": "(self, diagram: Diagram) -> None"
}
```

**Правила (нарушение = невалидная спека):**
- интерфейс, экспортируемый модулем (`imports.internal`), обязан иметь хотя бы
  один контракт `Имя.*`
- каждый такой контракт — полная машинно-проверяемая сигнатура: все параметры
  с типами и возвращаемый тип; усечённые записи не допускаются
- у интерфейса нет `fields` и нет данных
- восстанавливать методы интерфейса из реализаций (кода, ORM-классов)
  запрещено: спека — единственный источник истины; отсутствие method
  contracts у экспортированного порта — дефект спеки

### 5.1 implementation_obligations

`implementation_obligations` машинно связывает interface-typed dependency с
его способом реализации. Это не прежний call-shape `adapters` DSL: секция не
преобразует аргументы и не описывает вызовы. Она закрывает архитектурный вопрос,
который нельзя восстанавливать из имён классов или текста notes.

```json
"implementation_obligations": {
  "DiagramRepository": {
    "disposition": "local",
    "implementations": ["PostgresDiagramRepository"]
  },
  "IdentityProvider": {
    "disposition": "external"
  }
}
```

**Правила (нарушение = BLOCK до Factory handoff):**

- каждый `kind: interface`, используемый в type position параметра другого
  контракта, обязан иметь ровно одну запись;
- `disposition` принадлежит закрытому реестру `local|policy|external`;
- `local` и `policy` содержат непустой уникальный список `implementations`;
  каждый символ является объявленным concrete-классом в `module_functions` и
  имеет contract для каждого метода interface с той же канонической
  сигнатурой;
- модуль-владелец каждой `local` concrete-реализации выбирается
  зарегистрированным deterministic backend IR; fallback в LLM-генерацию
  запрещён, потому что сигнатуры и prose не замыкают исполняемую границу;
- `policy` — локальная реализация порта без исполняемой границы: каждый
  аргумент её `__init__` — позиционный, только по ключу, `*args` или
  `**kwargs` — имеет тип объявленного interface, объявленной модели или
  скаляра (`str|int|bool|float|Decimal|datetime`), и сама она не владеет
  соединениями, файлами или сетью. Модуль-владелец не объявляет в
  `imports.stdlib_by_module`/`third_party_by_module` и не использует в коде
  модулей соединений, файлов, процессов и сети (закрытый список
  `POLICY_FORBIDDEN_IMPORT_ROOTS` в `tools/implementation_obligations.py`;
  `io` для буферов в памяти разрешён) и не вызывает `open`/`__import__`.
  Такой класс генерируется как обычный behavioral module, но генератор
  держит его к тем же обязательствам, что и `local`: наследует interface,
  каждый метод порта не заглушка. Исполняемые границы остаются за его
  портами;
- `external` не содержит local implementations и явно оставляет создание
  реализации внешнему composition/deployment boundary;
- имя, общий суффикс, соседство в модуле и prose note не доказывают отношение
  concrete↔interface;
- генератор получает эту секцию в local spec как implementation obligations и
  не вправе считать один только `__init__` полной реализацией порта.

---

## 6. rules

**Что это:** read-only structured normative data двух непересекающихся видов:
project policy data и зарезервированные versioned backend IR.

```json
{
  "rules": {
    "role": "data",
    "schema_version": 1,
    "example_policy": {
      "kind": "policy",
      "threshold": 10
    }
  }
}
```

**Правила:**
- `role` имеет служебное значение `"data"`; `schema_version` на верхнем
  уровне — целое число версии секции. Имена зарезервированы и не являются
  политиками.
- Обычный ключ `rules` содержит декларативную domain/policy semantics и не
  является исполняемым кодом или псевдокодом.
- Зарезервированный backend namespace имеет `kind`, `schema_version` и
  `backend`; его полную закрытую форму определяет соответствующий подраздел
  этого стандарта. Backend IR не является project policy и не может молча
  наследовать поля другой версии.
- Не смешивай `rules` с `config`: config — runtime knobs, rules — domain/policy semantics.
- Не переносись сюда schema/model definitions.
- Значение политики, которое читает генерируемый код, живёт константой поставщика данных (§6.10), и note
  называет импортируемый символ. То, что выпускает детерминированный backend, note называет именем
  выпущенного символа, например функцию рецепта (§6.7), класс хранилища (§6.5), функции (§6.6),
  репозиторий (§6.2, §6.3), функцию построения записи (§6.13). В редакции 2 адрес
  `= rules.*` в note законен ещё внутри IR детерминированного backend-а, например
  `= rules.canonical_digest_backend.recipes.request_hash`; в редакции 3 адресов `= rules.*` в note нет
  (§15.3.1).

### 6.0 Закрытый словарь backend IR

Детерминированный backend читает только форму, полностью известную его версии.
Ссылка на источник значения внутри backend IR является объектом закрытого
словаря, а не строковым выражением:

```json
{"ref": "parameter", "path": ["invoice_id"]}
{"ref": "literal", "value": 300}
```

**Правила (нарушение = невалидная спека):**

- `ref` — листовой объект. Значения всех его полей — JSON-скаляры либо массивы
  JSON-скаляров. Вложенный объект, вложенный `ref` и массив объектов запрещены.
- `literal:300`, `arg0`, `payload.email`, `file.getvalue()`, `Capability.X` и
  иной строковый микро-синтаксис запрещены.
- Допустимые `ref`, их точные поля и значения принадлежат версии конкретного
  backend-а. Допустимость ref в другом backend-е ничего не разрешает.
- Неизвестный ref, поле или enum-значение останавливает сборку fail-closed.
- Реестр конструкций backend-а не содержит проектных имён. Проектные имена
  являются значениями валидных ячеек IR, но не расширяют словарь конструкций.
- Последовательность операций не является значением спеки. Спека объявляет
  форму; порядок и число операций lowering-а детерминированы backend version.

§6.0 действует только для backend IR. Notes остаются прозой требований, однако
общий запрет псевдокода в notes сохраняется.

### 6.1 `http_router_backend/v1`

`rules.http_router_backend` — нормативный IR детерминированной сборки тонкого
HTTP-router. Он описывает экспонирование handler-ов, transport wiring и
принадлежность исключений, но не повторяет Python-контракты.

Обязательный верхнеуровневый состав версии 1 показан ниже; пустые коллекции и
`error_policy` здесь только сокращают схему и должны быть заполнены согласно
инвариантам валидатора:

```json
{
  "kind": "http_router_backend",
  "schema_version": 1,
  "backend": {"framework": "fastapi", "emitter": "fastapi_sync_v1"},
  "wiring": {
    "module": "api",
    "app_factory": "create_app",
    "request_parameter": "request",
    "state_bindings": {
      "store": {"factory_parameter": "store", "state_attribute": "store"}
    },
    "credential_extractors": {}
  },
  "auth_policies": {},
  "principals": {},
  "routes": [],
  "projections": [],
  "error_policy": {},
  "irregular_ownership": {"module": "api_irregular"}
}
```

Маршрут с `emission: "table"` содержит только transport/orchestration data:

```json
{
  "handler": "get_invoice",
  "method": "GET",
  "path": "/invoices/{invoice_id}",
  "auth": "staff_bearer",
  "success_status": 200,
  "response_mode": "json",
  "emission": "table",
  "authorize": [],
  "delegate": {
    "function": "load_invoice",
    "args": [
      {"ref": "slot", "name": "store"},
      {"ref": "parameter", "path": ["invoice_id"]},
      {"ref": "enum", "type": "Capability", "member": "INVOICE_READ"}
    ]
  },
  "projection": null,
  "returns": "delegate"
}
```

Нормативные инварианты:

- Единственный источник сигнатуры handler-а, app factory, resolver-а,
  delegate-а и projection-функции — `contracts[function]`. Поле `signature` в
  route row запрещено. Path parameters и parameter refs обязаны разрешаться
  через этот контракт и поля `models`.
- Аргумент вызова — объект закрытого DSL, а не Python-строка. Версия 1 знает
  только `slot`, `credential`, `parameter`, `enum` и JSON-scalar `literal`.
  Неизвестный `ref`, дополнительное поле или строка вроде
  `"payload.email"`/`"Capability.X"` — дефект спеки.
- `wiring.state_bindings` связывает параметры контракта app factory с
  атрибутами app state; имена slots проектные. Backend не содержит
  project-specific классов, state names, capability constants или companion
  module names.
- `principals`, `auth_policies`, `authorize`, `delegate` и `projection`
  ссылаются только на объявленные функции/slots/credentials. Число аргументов
  проверяется по canonical contract; результат authorization-step может
  связать один `context`, delegate — `result` для projection.
- `projections` обязаны точно покрывать поля модели возвращаемого типа из
  контракта projection-функции. Форма модели и сигнатура в IR не дублируются.
- Маршрут `emission: "irregular"` не содержит скрытого тела. Он объявляет
  `irregular_reason`, а handler обязан принадлежать ровно companion-модулю из
  `irregular_ownership.module`. Router только импортирует и регистрирует его.
- `irregular_ownership` является механизмом реестра маршрутов: handler —
  свободная функция, а обязательство router-а исчерпывается регистрацией.
  Механизм неприменим к членам типа. Перенос метода класса в другой модуль не
  освобождает класс от реализации метода; распространение companion ownership
  на repositories и другие типы является дефектом спеки.
- `error_policy` задаёт единое отображение exception → HTTP status. Доступные
  router-модулю исключения обязаны быть прямыми imports; намеренно недоступные
  перечисляются в `unavailable_to_module` и lower-ятся backend-ом без
  project-specific констант.
- Пара `(method, path)` и `handler` уникальны; status/method/response/return
  modes принадлежат закрытым реестрам версии backend. Неизвестные поля на всех
  узлах запрещены.
- Если `http_router_backend/v1` присутствует и владеет router-модулем,
  генерация fail-closed: дефект IR останавливает сборку, а не переводит модуль
  на LLM. Отсутствие IR оставляет проекту обычный недетерминированный путь.

Версия backend является частью значения. Новая форма extractor-а, ref-а,
response mode или lowering требует новой поддерживаемой версии; emitter не
угадывает форму по существующему Python-коду.

### 6.2 `persistence_backend/v2`

`rules.persistence_backend` — нормативный IR детерминированной сборки SQLite
repository-модулей. `persistence_backend/v1` был донормативной реализацией без
текста стандарта и не поддерживается. Первая нормативная версия — 2.

Верхнеуровневая форма v2 закрыта:

```json
{
  "kind": "persistence_backend",
  "schema_version": 2,
  "backend": {"engine": "sqlite", "emitter": "sqlite_sync_v2"},
  "conventions": {
    "assert_open": "inside_try",
    "guard_reraise": "unchanged",
    "codec_naming": "row_to_snake_model",
    "primary_key_not_null": "always"
  },
  "tables": [],
  "aggregates": [],
  "repositories": []
}
```

Дополнительные поля запрещены на каждом узле. Коллекции являются списками;
идентификаторы таблиц, агрегатов, репозиториев и методов уникальны.

#### Таблицы и колонки

Каждая table row содержит ровно `table`, `table_name_ref`, `model`, `read_by`,
`columns`, `primary_key`, `unique`. Column row содержит ровно `column`, `field`,
`storage`, `nullable`, `check`, `element_model`. Эти ячейки ссылаются на уже
объявленные models/config и не повторяют тип поля. `primary_key` и строки
`unique` — непустые списки имён колонок. `read_by` равен module name или null;
`check` и `element_model` имеют закрытые формы валидатора версии.

#### Aggregate persistence

Если repository contract принимает или возвращает объявленный aggregate,
состоящий из персистируемых моделей в форме реестра v2, backend обязан принять
и детерминированно lower-ить эту форму. Неподдержка является `DEFECT` версии,
а не разрешённым пропуском или основанием для генерации по догадке.

Aggregate row имеет ровно `aggregate`, `root` и `relations`. Root row содержит
`field`, `model`, `table`, `key`. Relation row содержит `field`, `model`,
`table`, `cardinality`, `root_columns`, `related_columns`, `order_by`.
`root_columns` и `related_columns` — равнодлинные непустые списки скаляров;
поэлементные пары задают join и допускают разные имена колонок. `field`
обязан резолвиться в поле aggregate model с соответствующим model type;
`cardinality: "one"` требует неoptional поле и ровно одну строку,
`cardinality: "many"` — `list[Model]`. Версия 2 знает только обязательную
`one` и коллекционную `many`; появление допустимого repository aggregate с
иной cardinality означает `DEFECT` версии.

Все поля aggregate model обязаны быть покрыты root/relations. Runtime outcome,
default, fallback и иное неперсистируемое значение не добавляются literal-ом в
aggregate IR: они принадлежат другой модели/слою. Поэтому значение вроде
`replayed` не может быть угадано lowering-ом.

Repository row имеет одну из двух закрытых форм:

- deterministic: ровно `repository`, `module`, `schema_function`,
  `emission: "table"`, `methods`;
- irregular: ровно `repository`, `module`, `schema_function`,
  `emission: "irregular"`, `irregular_reason`.

Один persistence module владеет ровно одной repository class и её schema
function. Нерегулярность одного метода делает весь такой module irregular;
частичная эмиссия класса/файла и companion-делегирование отсутствуют.

Для обычной table method версия 2 сохраняет закрытые виды `insert`,
`insert_many`, `get_by_key`, `get_unique`, `list_by`, `update_fields`,
`update_many`, `upsert`. Их обязательные ячейки соответственно:

```text
insert, insert_many                 -> table, columns
get_by_key                          -> table, filter, select
get_unique                          -> table, filter, select, on_multiple
list_by                             -> table, filter, select, order_by
update_fields, update_many          -> table, filter, updates, require_existing
upsert                              -> table, columns, conflict, updates
```

Aggregate methods образуют закрытый реестр:

```text
get_aggregate_by_key                -> aggregate, filter
get_aggregate_by_unique             -> aggregate, filter, on_multiple
list_aggregates_by                  -> aggregate, filter, order_by
insert_aggregate                    -> aggregate
replace_aggregate                   -> aggregate
```

Method row всегда содержит `method` и `query` плюс ровно ячейки выбранного
вида. `filter`, `order_by`, column lists и `on_multiple` используют закрытые
формы этой версии; field/column/model names обязаны резолвиться. Список шагов,
SQL, временные значения и передача результата между запросами отсутствуют.
Чтение root, обязательных one relations и many relations, а также запись или
замена их строк разворачиваются lowering-ом на переданном соединении.

#### Владение транзакцией и guarded mutation

Backend не владеет `begin`, `commit`, `rollback` или `close`: открытое
соединение передаёт внешний Unit of Work. Это не запрещает lowering-у выполнить
несколько SQL-операций внутри уже открытой транзакции.

Условие записи, зависящее от доменного состояния другой сущности, не является
storage shape. Например, разрешение записи только при project-specific enum
state принадлежит policy/use case или порту и не расширяет persistence IR.
Метод с таким требованием irregular, пока требование остаётся на repository
boundary.

Версия backend является частью значения. Новая форма relation, query,
constraint или storage representation требует новой поддерживаемой версии,
если она меняет смысл хотя бы одной валидной спеки. Аддитивная форма может
войти в текущую поддерживаемую версию, только если не меняет смысла ни одной
валидной спеки: до неё такая форма отвергалась валидатором, и эмиссия каждой
спеки и каждой фикстуры репозитория — байт в байт и отказ в отказ, через оба
emitter-а — остаётся прежней. Это доказывает тест-пин эмиссии
(`test_persistence_emission_compat.py`); форма, сдвигающая хотя бы один пин,
требует новой версии, а не правки пина. Форма вносится в текст своей версии
вместе с пином (решение владельца 2026-10-25). Владение транзакцией, второй
движок, блокировка, множественные фильтры и удаление строк введены версией 3
(§6.3); в версии 2 они остаются невалидными.

---

### 6.3 `persistence_backend/v3`

Версия 3 — надмножество версии 2. Форма таблиц, колонок, агрегатов, видов
запросов и конвенций не меняется; v3 добавляет ровно десять вещей, каждая из
которых в v2 останавливала сборку репозиториев, чьи контракты уже приняты
(восьмая, девятая и десятая вошли аддитивно по правилу §6.2):

1. второй движок — PostgreSQL;
2. владение транзакцией репозиторием;
3. вид метода `lock`;
4. два bind-а фильтра для множеств и необязательных аргументов;
5. формы хранения `json_model` и `json_value` для вложенных значений;
6. адресация ключей внутри вложенных значений (`path`) в фильтрах и
   `unique`;
7. виды запросов `upsert_many` и `list_all`;
8. вид запроса `list_selected` — одно чтение таблицы, чью колонку равенства
   выбирает аргумент-перечисление;
9. вид запроса `delete_by` — удаление строк таблицы по непустому фильтру с
   числом удалённых строк в ответе;
10. частичная уникальность — группа `unique` в форме объекта с предикатом
    по константе перечисления.

Всё остальное читается по §6.2. Версия — часть значения: спека с
`schema_version: 3` валидируется только правилами v3, спека с
`schema_version: 2` никогда не получает v3-формы по умолчанию.

#### Движок

`backend` принимает ровно одну из двух закрытых пар:

```json
{"engine": "sqlite", "emitter": "sqlite_sync_v2"}
{"engine": "postgres", "emitter": "postgres_sync_v1"}
```

Движок не меняет IR. Типы DDL, плейсхолдеры, синтаксис `ON CONFLICT`,
драйвер (`sqlite3` или `psycopg`) и форма блокировки принадлежат emitter-у
названной версии. Неизвестная пара останавливает сборку fail-closed.

Пара выбирает producer целиком, а не по содержимому IR: то, что emitter
названной версии из v3 не понижает, — DEFECT внутри него с перечнем ячеек, а
не повод отдать объявленную table-строку генерации. Текущие границы:

| emitter | понижает из v3 | DEFECT |
|---|---|---|
| `postgres_sync_v1` | `transaction: "owned"`, `lock`, оба новых bind-а, `json_model`, `json_value`, `path`, `upsert_many`, `list_all`, `delete_by`, частичная уникальность | `transaction: "external"`, агрегаты, `list_selected` |
| `sqlite_sync_v2` | всё из v2 (включая агрегаты), `transaction: "external"`, `delete_by` (с bind-ами `argument` и `constant`), `json_model`, `json_value`, `list_selected`, частичная уникальность | `transaction: "owned"`, `lock`, `argument_set`, `optional_argument`, `path` в фильтре и в `unique`, `upsert_many`, `list_all` |

#### Владение транзакцией

Repository row в deterministic-форме v3 содержит ровно `repository`,
`module`, `schema_function`, `emission: "table"`, `transaction`, `methods`.
Irregular-форма получает ту же ячейку `transaction`. Значение закрыто:

- `"external"` — как в v2: конструктор принимает открытое соединение, backend
  не владеет `begin`/`commit`/`rollback`/`close`. В v3 форму guard-а выбирает
  контракт конструктора, и других форм нет:
  `(self, connection, context)` — guard версии 2 по `conventions`
  (`context.assert_open()`, `context.translate_error(error)`);
  `(self, connection)` — контекста нет, спрашивать и транслировать не через
  что: методы выполняются на переданном соединении без `try`, ошибка драйвера
  доходит до владельца транзакции как есть, а `conventions.assert_open` и
  `conventions.guard_reraise` не имеют цели lowering-а;
- `"owned"` — репозиторий сам открывает одну транзакцию на одну операцию
  сервиса. Конструктор обязан иметь контракт
  `(self, database_url: str) -> None`; класс обязан объявить в `contracts`
  ровно `begin(self) -> None`, `commit(self) -> None`,
  `rollback(self) -> None`. Эти три метода **не** перечисляются в `methods`:
  их lowering фиксирован версией — `begin` открывает соединение и
  транзакцию и отвергает вложенный `begin`; `commit` фиксирует ровно один раз
  и освобождает соединение; `rollback` идемпотентен, освобождает соединение
  и не скрывает исходную ошибку. Все `methods` выполняются на соединении
  активной транзакции; вызов без активной транзакции — ошибка, а не
  autocommit.

Для `transaction: "owned"` `schema_function` имеет контракт
`(database_url: str) -> None`: она открывает собственное соединение,
идемпотентно создаёт таблицы репозитория и закрывает его. Для `"external"`
контракт остаётся `(connection: object) -> None`.

`database_url` — секретная конфигурация: lowering не логирует её и не
включает в текст исключений.

#### Вид метода `lock`

```text
lock                                -> scope, keys
```

`scope` — непустой строковый литерал, уникальный среди `lock`-методов
репозитория; `keys` — список имён аргументов метода, совпадающий с его
сигнатурой; пустой список означает одну блокировку на весь scope. Метод
захватывает транзакционную эксклюзивную блокировку на кортеж
`(scope, keys...)` и держит её до конца активной транзакции. Блокировка
существует до строки: она применима к ключу, которого ещё нет в таблице.
Lowering в PostgreSQL — `pg_advisory_xact_lock` над детерминированным хешем
кортежа; в SQLite — перевод транзакции в режим немедленной записи. Метод
обязан иметь контракт `(self, <keys...>) -> None`. `lock` не принимает
`table`, `filter` или `select`: условие «какую строку читать после
блокировки» принадлежит следующему методу.

#### Bind-ы фильтра

К `argument` и `constant` версия 3 добавляет:

- `argument_set` — ровно `bind`, `column`, `argument`; аргумент метода имеет
  тип `tuple[<scalar>, ...]`, lowering — `column IN (...)` с одним
  плейсхолдером на элемент; пустой кортеж даёт пустой результат без запроса;
- `optional_argument` — ровно `bind`, `column`, `argument`; аргумент метода
  имеет тип `<scalar> | None`; при `None` условие опускается целиком.

Метод `get_unique` с `optional_argument` обязан объявить `on_multiple`, как и
без него: опущенное условие не делает выборку уникальной.

#### Формы хранения для вложенных значений

К формам `storage` версии 2 добавляются две, нужные персистируемым моделям с
вложенными значениями:

- `json_model` — ровно одна вложенная record-модель; `element_model`
  обязателен и называет её. Lowering — JSON-объект, кодек — сериализация
  модели (`model_dump(mode="json")` / `model_validate`); вложенные
  коллекции и модели внутри неё не перечисляются в IR;
- `json_value` — JSON-значение без одной элементной модели: кортеж скаляров,
  `dict[str, object]` или коллекция моделей (`tuple[<Model>, ...]`);
  `element_model` равен `null`, тип значения берётся из
  `models.<table model>.fields.<field>`.

Форма `json` по-прежнему означает список record-моделей. Все три формы
хранятся как TEXT.

Кодек `json_model` у обоих emitter-ов один: `model_dump_json()` /
`model_validate_json()`. Кодек `json_value` принадлежит emitter-у:

- `sqlite_sync_v2` — `pydantic.TypeAdapter` объявленного типа поля: один
  адаптер уровня модуля на колонку, тип берётся без значения по умолчанию и
  без `None` (nullable принадлежит колонке), запись `dump_json`, чтение
  `validate_json`. Такой кодек несёт и коллекцию моделей, и возвращает кортеж
  кортежем;
- `postgres_sync_v1` — `json.dumps` / `json.loads`; он несёт скаляры,
  `str`-enum и `dict`, список к кортежу приводит модель-владелец, а коллекцию
  record-моделей не несёт вовсе. Для кортежа скаляров сохранённый текст у
  обоих кодеков совпадает.

Кодек называет вложенные модели, которых нет в сигнатурах контрактов
(`element_model`, модели внутри типа `json_value`). Модуль репозитория обязан
импортировать их через `imports.module_internal.<module>`; иначе emitter
останавливается с перечнем недостающих имён — файл с несвязанным именем не
собрался бы.

#### Ключи внутри вложенных значений

Персистируемая модель может нести ключ поиска внутри `json_model`-поля
(например, `card_revision.invoice_id`). Версия 3 адресует его, не раскрывая
вложенную модель в колонки:

- терм фильтра с bind `argument`, `optional_argument` или `argument_set`
  может нести ячейку `path` — непустой список имён полей вложенной модели;
  `column` при этом обязана иметь storage `json_model`, и путь обязан
  резолвиться в скалярное поле вложенной модели. Lowering —
  `column::jsonb #>> '{path}'` (PostgreSQL) или `json_extract` (SQLite);
- элемент `unique` может быть объектом ровно из `column` и `path` с теми же
  правилами; такая группа lower-ится в уникальный индекс по выражению, а не
  в табличный constraint. `primary_key` остаётся списком колонок.

#### Частичная уникальность

Запись, которая хранит историю и допускает одну действующую строку на ключ
(выдача доступа: отозванные остаются, активная — одна на пару), не выражается
табличным `UNIQUE`: он запретил бы и историю. Проверка в операции её не
заменяет — чтение и вставка в разных шагах транзакции не исключают гонку.
Версия 3 объявляет такую уникальность в хранилище:

```json
{"columns": ["staff_id", "project_id"],
 "where": [{"column": "status", "bind": "constant", "enum": "GrantStatus", "member": "ACTIVE"}]}
```

- группа `unique` может быть объектом ровно из `columns` и `where`;
  `columns` — непустой список различных колонок таблицы (без `path`);
- `where` — непустой список термов константной формы фильтра (`column`,
  `bind: "constant"`, `enum`, `member`); колонка терма хранит именно это
  перечисление (`storage: "enum"`, `element_model` равен `enum`), член
  существует; одна колонка — один терм;
- lowering обоих emitter-ов — `CREATE UNIQUE INDEX IF NOT EXISTS
  ux_<table>_<members>_per_<columns> ON <table> (<columns>) WHERE <column> =
  '<хранимое значение члена>'`, где `<members>` — имена членов в нижнем
  регистре через `_`, `<columns>` — колонки через `_`; значение пишется
  литералом, потому что предикат частичного индекса не принимает параметр.
  Имя индекса — часть значения: миграция существующей базы обязана создать
  индекс под тем же именем;
- табличного constraint для такой группы нет; метод, читающий действующую
  строку, объявляет тот же константный терм в своём фильтре.

#### Дополнительные виды запросов

```text
upsert_many                         -> table, columns, conflict, updates
list_all                            -> table, select, order_by
```

`upsert_many` — `upsert` над аргументом-коллекцией моделей; пустая коллекция
не выполняет запрос. `list_all` — единственный вид без `filter`: он
объявляет чтение всей таблицы явно, поэтому `order_by` обязателен.

#### Чтение с выбором колонки

```text
list_selected                       -> table, selector, select, order_by
selector                            -> enum, field_argument, value_argument, cases
case                                -> member, column
```

```json
{
  "method": "page_run_rows", "query": "list_selected", "table": "run_rows",
  "selector": {
    "enum": "FilterField", "field_argument": "field", "value_argument": "value",
    "cases": [
      {"member": "FLOW_VERSION_ID", "column": "flow_version_id"},
      {"member": "STATUS", "column": "status"}
    ]
  },
  "select": ["store_position", "record_type", "run_id", "flow_version_id", "status", "record"],
  "order_by": [{"column": "store_position", "direction": "asc"}]
}
```

Соответствие члена перечисления колонке равенства — правило backend-а
(§6.10), а не код вызывающего. `enum` — объявленное перечисление; контракт
метода — ровно `(self, <field_argument>: <enum> | None, <value_argument>:
str | None)` и возвращает `tuple[<model>, ...]` или `list[<model>]` модели
таблицы; `select` — вся модель. `cases` — список (может быть пустым) пар
`member`/`column`: член резолвится в `enum` по тем же именам членов, что и
`constant`-терм фильтра, колонка — в таблицу со storage `text` или `enum`;
члены и колонки уникальны. Ячеек `filter` и `path` у вида нет.

При обоих аргументах `None` метод возвращает всю таблицу в `order_by`; при
члене из `cases` и значении — строки, чья колонка равна значению: для `text`
значение связывается как есть, для `enum` значение — value члена
перечисления колонки (`<Enum>(value).value`), и неизвестное значение —
ошибка. Любой другой вызов — член вне `cases` или ровно один аргумент
`None` — поднимает `ValueError` в теле метода (при конструкторе с контекстом
— через тот же guard, что и прочие ошибки метода), без запасной ветви.
Равенство со значением не совпадает с NULL nullable-колонки.

Лимита, диапазона и множественного условия у вида нет: страница, порядок
вывода и объединение множеств остаются у вызывающего, который вызывает метод
по одному разу на значение.

#### Удаление по фильтру

```text
delete_by                           -> table, filter
```

```json
{
  "method": "delete_session", "query": "delete_by", "table": "agent_sessions",
  "filter": [{"column": "session_id", "bind": "argument", "argument": "session_id"}]
}
```

`delete_by` удаляет строки одной таблицы, которые называет `filter`, и
возвращает их число. Контракт метода — ровно
`(self, <аргументы фильтра>) -> int`: аргументы — в точности имена, которые
связывают термы фильтра (порядок задаёт контракт), лишнего аргумента нет;
ответ — число удалённых строк, `0` включительно. Отсутствие строки — не ошибка: вызывающий, которому нужна ровно
одна удалённая строка, проверяет ответ сам.

`filter` использует закрытые формы термов версии (`argument`, `constant`, оба
bind-а v3 и `path`) с теми же правилами, что и у прочих видов; `argument_set`
допустим, как у `list_by`, потому что удаление по природе затрагивает ноль или
много строк, и пустой кортеж даёт `0` без запроса. Фильтр непуст, и хотя бы
один терм не `optional_argument`: удаление всей таблицы не является storage
shape этой версии. Ячеек `select`, `order_by`, `updates` и `require_existing` у
вида нет.

Lowering — один `DELETE FROM <table> WHERE <filter>` на соединении
репозитория по правилам владения транзакцией версии: при `"external"` — на
переданном соединении, без `begin`/`commit`, тем же guard-ом, что и прочие
методы; при `"owned"` — на соединении активной транзакции. Ответ —
`cursor.rowcount`. Строки других таблиц метод не трогает: удаление
связанных строк — отдельные методы `delete_by`, которые сервис вызывает в
одной транзакции; каскада и `ON DELETE` в IR нет.

#### Что остаётся вне v3

Условные записи («переиспользовать только эквивалентную запись», «разрешить
только этот переход состояния», «удалить, только если состояние позволяет»)
по-прежнему не являются storage shape. Репозиторий выдаёт `get_*`, `list_*`,
`insert*`, `update_*`, `upsert`, `delete_by`; решение принимает сервис под
`lock`. Метод с таким требованием на границе
репозитория остаётся irregular, и весь его module уходит на LLM-path.

#### Версия 4: ранние формы хранилища

`schema_version: 4` — это v3 плюс одна обязательная ячейка корня
`earlier_forms`. Она объявляет, как репозиторий читает хранилище, записанное
до совместимого добавления в модель. Хранилище при этом **не мигрируется**:
строки не переписываются, и кодек каждой колонки сам принимает обе формы.
Основание — решение 67 кейса `cabinet-kernel` (владелец, 2026-12-10: «эмиттер,
а не миграция»). v4 объявляет только пару `sqlite`/`sqlite_sync_v2`. Спека с
`schema_version: 3` ячейку `earlier_forms` не принимает.

```json
"earlier_forms": {
  "omitted_when_empty": [{"model": "ElementKey", "field": "enclosing"}],
  "value_forms": [{"model": "FlowVersion", "path": ["nodes", "map_over"], "form": "tuple_from_null_or_text"}],
  "added_columns": [{"table": "standing_grant_rows", "column": "enclosing_nodes"}]
}
```

Все три списка обязательны, и каждый может быть пуст. v4 с тремя пустыми
списками эмитирует байт в байт то же, что v3.

- `omitted_when_empty` — ровно `model` и `field`. `model` — элементная модель
  хотя бы одной колонки `json_model`. `field` — совместимое добавление:
  кортеж, объявленный `= ()`, или поле, допускающее `None`. Пока поле пусто,
  ключ пишется в ранней форме, то есть без этого поля. Сравнение по такой
  колонке находит обе формы (`column IN (<ранняя>, <полная>)`). Поэтому
  строка, записанная до добавления, находится по ключу, а новая строка
  совпадает с ней текстом.
- `value_forms` — ровно `model`, `path` и `form`. `path` — непустой путь
  полей через record-модели, от элементной модели колонки `json_model`.
  `form` — закрытый реестр. В нём одна форма: `tuple_from_null_or_text`.
  Она читает `null` (или отсутствующее поле) как `()`, а строку `s` — как
  `(s,)`. Последнее поле пути обязано иметь тип `tuple[str, ...]`. Чтение
  приводит текст к текущей форме до проверки моделью. Запись всегда идёт в
  текущей форме.
- `added_columns` — ровно `table` и `column`. Колонка объявлена в таблице и
  не входит ни в `primary_key`, ни в группу `unique`: ключевая колонка
  никогда не добавляется. У колонки есть пустое значение, которое прочтёт
  старая строка: `NULL` у nullable-колонки или `'[]'` у колонки `json_value`
  поля-кортежа. `schema_function` после `CREATE TABLE IF NOT EXISTS`
  проверяет `PRAGMA table_info` и, если колонки нет, выполняет один
  `ALTER TABLE <table> ADD COLUMN <column> ... DEFAULT <пустое значение>`.
  Шаг идемпотентен, и на новом хранилище его нет.

Ранние формы не понижаются для таблиц агрегатов. Повтор одного и того же
элемента в списке — ошибка. Переименование, удаление и смена типа колонки,
перезапись строк и версия хранилища — **не** формы этой ячейки. Хранилище,
которому они нужны, остаётся за пределами storage shape.

Проверки, которым нужны модели (совместимость поля, тип последнего поля
пути, тип поля добавленной колонки), выполняет gate Factory
(`tools/persistence_ir.py`). Валидатор Workbench проверяет то, что
разрешается внутри самого IR: формы списков, реестр форм, таблицы и
колонки, ключи, хранение и агрегаты.

---

### 6.4 `holded_transport_backend/v1`

`rules.holded_transport_backend` — нормативный закрытый IR для конкретного
HTTP-клиента Holded Invoicing V1 purchase documents. Версия 1 поддерживает
только emitter `python_httpx_holded_purchase_v1`: один POST create, один GET
полного списка для recovery и один GET точного документа. Пагинационный,
повторный или repair-цикл в transport lowering отсутствует.

IR обязан фиксировать `wiring`, точные HTTP method/path, имя credential header,
TLS/redirect/retry policy, отображение полей payload/item и отображение полей
трёх response shapes. Runtime credential берётся из `config`; секретное
значение не входит в IR. Origin и wire contract берутся из принятого
экспериментального evidence, а не угадываются по SDK, V2 API или prose.

Closure считается пригодным для deterministic emission только когда
`70_holded_transport_closure.json` имеет статус `closed`, а его `backend_ir`
дословно равен `rules.holded_transport_backend` в assembled spec. Любое
неизвестное поле, другое значение protocol/payload/response registry или
неполное покрытие concrete contracts останавливает генерацию fail-closed;
fallback к LLM запрещён.

---

### 6.5 `source_byte_store_backend/v1`

`rules.source_byte_store_backend` — нормативный закрытый IR локального
файлового хранилища байтов источников с двухфазной публикацией
(staging → content-addressed final). Версия 1 поддерживает только emitter
`python_filesystem_source_byte_store_v1`; значения `layout` берутся из
принятого решения об атомарности публикации (`rules.archive_byte_publication`),
а не угадываются.

Форма закрыта:

```json
{
  "kind": "source_byte_store_backend",
  "schema_version": 1,
  "backend": {"emitter": "python_filesystem_source_byte_store_v1"},
  "wiring": {
    "module": "<module>",
    "concrete_class": "<Class>",
    "interface": "SourceByteStore",
    "models_module": "<package>.models"
  },
  "layout": {
    "staging_directory": "staging",
    "final_directory": "final",
    "hash_algorithm": "sha256",
    "final_path_scheme": "sha256_content_addressed",
    "publication_primitive": "same_filesystem_atomic_rename"
  }
}
```

Модуль `wiring.module` владеет ровно одним классом `wiring.concrete_class`,
реализующим Protocol `SourceByteStore` из `models` с контрактами
`__init__(self, root_path: str)`, `final_reference_for(self, expected_hash:
str) -> str`, `stage(...) -> str`, `verify(...) -> bool`, `publish(...) ->
None`, `remove_staging(...) -> None`. Семантика зафиксирована версией:
ссылки — относительные POSIX-пути под корнем, созданные только самим стором;
`publication_id` любой формы нормализуется стором в имя staging-файла
(символы вне `[A-Za-z0-9._-]` заменяются на `_`, пустой id отвергается), так
что вызывающий модуль не составляет имена файлов; staging-кандидат пишется
эксклюзивно, сбрасывается на диск, перечитывается и сверяется по хешу и
размеру; финальная ссылка —
`<final_directory>/<hash[:2]>/<hash>`; публикация — `rename` в пределах
одной файловой системы, существующий финал переиспользуется только после
точной сверки и никогда не перезаписывается; удаляется только staging.
Конструктор отвергает относительный корень и корень, где staging и final
лежат на разных файловых системах. Любое неизвестное поле или другое
значение `layout` останавливает генерацию fail-closed; fallback к LLM
запрещён.

---

### 6.6 `credential_security_backend/v2`

`rules.credential_security_backend` версии 2 — закрытый IR механизма
сервисных credential-ов: выпуск случайного секрета, его envelope для
предъявления и проверка верификатора с deployment pepper. Версия 1 —
донормативная (`python_credential_security_v1`, парольный профиль без pepper)
и не описывается этим текстом; версия 2 поддерживает только emitter
`python_credential_security_v2`.

Форма закрыта:

```json
{
  "kind": "credential_security_backend",
  "schema_version": 2,
  "backend": {"emitter": "python_credential_security_v2"},
  "wiring": {"module": "<module>", "models_module": "<package>.models"},
  "secret": {
    "entropy_codec": "urlsafe_base64_unpadded",
    "envelope_separator": ".",
    "selector_codec": "token_text"
  },
  "secret_hash": {
    "algorithm": "argon2id",
    "profile": "RFC_9106_LOW_MEMORY",
    "pepper": "hmac_sha256"
  }
}
```

Модуль `wiring.module` владеет ровно тремя функциями с фиксированными
контрактами:

```text
issue_service_credential(credential_id: str, entropy_bytes: int, pepper: str) -> IssuedCredentialSecret
parse_service_token(token: str) -> PresentedCredentialSecret
verify_service_secret(secret: str, secret_hash: str, pepper: str) -> bool
```

`IssuedCredentialSecret(credential_id, token, secret_hash)` и
`PresentedCredentialSecret(credential_id, secret)` — value-модели в `models`.
Семантика фиксирована версией: секрет — `entropy_bytes` случайных байт в
`entropy_codec`; token — `<credential_id><separator><secret>`, где
`credential_id` — непустой токен `[A-Za-z0-9._-]`; верификатор —
Argon2id (`profile`) над `HMAC-SHA256(pepper, secret)`; проверка —
постоянного времени, `False` на любой ошибке формата; пустой pepper —
`ValueError` при выпуске и проверке. Секрет и pepper никогда не входят в
текст исключений.

### 6.7 `canonical_digest_backend/v1`

`rules.canonical_digest_backend` версии 1 — закрытый IR канонических
дайджестов проекта: сохраняемых ключей, идентичностей содержимого и
хешей запросов, которые прежде описывались прозой в notes каждого
потребителя и переизобретались генерацией в каждом модуле (четыре
написания «канонического JSON» в одном дереве, duck-typed `hasattr`
перед `model_dump`). Единственный emitter — `python_canonical_json_digest_v1`.

Форма закрыта:

```json
{
  "kind": "canonical_digest_backend",
  "schema_version": 1,
  "backend": {"emitter": "python_canonical_json_digest_v1"},
  "wiring": {"module": "<module>"},
  "recipes": {
    "<recipe_name>": {
      "input": "model",
      "exclude_fields": ["<field>"],
      "datetime_normalization": "utc"
    },
    "<other_recipe>": {"input": "json_text"},
    "<third_recipe>": {"input": "string_tuple"},
    "<fourth_recipe>": {"input": "bytes"}
  }
}
```

Модуль `wiring.module` владеет ровно одной функцией на рецепт, в порядке
объявления, с контрактом, фиксированным полем `input`:

```text
<recipe_name>(model: BaseModel) -> str          # input: model
<recipe_name>(text: str) -> str                 # input: json_text
<recipe_name>(values: tuple[str, ...]) -> str   # input: string_tuple
<recipe_name>(data: bytes) -> str               # input: bytes
```

Дайджест один для всех рецептов и фиксирован версией: SHA-256, строчный hex.
Входы `model`, `json_text` и `string_tuple` приходят к нему через одну
процедуру — канонический JSON (ключи отсортированы, разделители компактные,
`ensure_ascii` False, UTF-8). Для `model` значение — сериализация
модели в JSON-режиме после исключения `exclude_fields`; при
`datetime_normalization: utc` каждый datetime нормализуется к UTC (наивный
принимается как UTC, aware — конвертируется), при `none` — сериализуется
как есть. Для `json_text` документ разбирается и сериализуется заново
канонически. Для `string_tuple` дайджест берётся от JSON-массива строк.
Вход `bytes` уже каноничен и хешируется как есть — без декодирования и без
обрамления; байтовой нагрузке нет места в JSON-документе, поэтому потребитель
хеширует её этим рецептом и несёт полученную строку в рецепт `model` или
`string_tuple`. Новый вход — значение закрытого словаря, а не параметр
процедуры: описать рецептом, какие поля записи определяющие и в каком порядке
их обходить, нельзя и не предполагается — это остаётся типом входной модели.
Ключи рецепта закрыты: `model` требует все три поля, остальные входы —
только `input`. Потребитель называет рецепт по имени функции; note не
воспроизводит процедуру. Фокусная проверка эмиттера — вектор на фикстуре
с offset-aware datetime и не-ASCII строкой, а для `bytes` — на
последовательности, не являющейся UTF-8 и содержащей NUL.

### 6.8 `time_source_policy/v1`

`rules.time_source_policy` версии 1 — единственное место, где спека
объявляет, откуда сгенерированный код берёт время. Воркбенч доказывает, что
источник времени объявлен; фабрика по этому блоку доказывает, что Python-код
объявлению подчиняется (гейт `python_time_source_conformance`,
`tools/python_time_source_gate.py`). Имена модулей, типа и поля — значения
ячеек; словарь примитивов и конверсий закрыт версией
(`tools/time_source_policy.py`).

```json
{
  "kind": "time_source_policy",
  "schema_version": 1,
  "wall_clock": {
    "authority_modules": ["<module>"],
    "allowed_primitives": ["time.time_ns"],
    "single_host_source": true,
    "samples_per_read": 1
  },
  "elapsed_time": {
    "authority_modules": ["<module>"],
    "allowed_primitives": ["time.monotonic_ns"],
    "samples_per_read": 1,
    "persisted": false
  },
  "representation": {
    "type": "<Model>", "field": "<field>",
    "unit": "epoch_us", "conversion": "floor_ns_to_us"
  }
}
```

- `wall_clock` обязателен; `elapsed_time`, `representation` и оба
  `samples_per_read` — по необходимости. Отсутствующий `elapsed_time` означает,
  что измерять длительность не вправе никто.
- `elapsed_time.samples_per_read` и `elapsed_time.persisted` необязательны;
  версия блока от них не меняется, спека без них читается как прежде.
  `samples_per_read` привязывает каждую операцию полномочного модуля, читающую
  примитив, к объявленному числу показаний. `persisted: false` объявляет, что
  показание длительности не покидает процесс: оно не понижается в
  `representation.type`, не сохраняется и не участвует в доменном порядке.
  Статически гейт доказывает первое — показание (прямое или полученное через
  выданную операцию) не попадает в конструктор `representation.type`;
  хранение и порядок остаются обязательством дизайна.
- Полномочие на длительность может принадлежать тому же модулю, что и
  настенные часы: тогда он единственный читатель обоих часов хоста и обязан
  принадлежать backend-у §6.9 версии 3, 5 или 6, а потребители получают длительность
  через его операцию (`wiring.elapsed_clock_function`). Разность двух таких
  показаний — законная длительность, а не
  `wall_clock_used_for_elapsed_duration`.
- `authority_modules` — модули из `module_functions`. Пустой список вместе с
  пустым `allowed_primitives` означает «настенные часы не читает никто».
- `single_host_source: true` требует ровно одного модуля и ровно одного
  примитива; гейт тогда считает второго читателя `alternate_wall_clock_source`.
- Каждый модуль из `wall_clock.authority_modules` и
  `elapsed_time.authority_modules` — адаптер часов: он обязан принадлежать
  детерминированному backend-у (§6.9), иначе
  `local_implementation_requires_deterministic_backend` (capability
  `wall_clock_authority`, `host_clock_authority` или
  `elapsed_clock_authority`). Обязанность следует из полномочия, а не из
  `single_host_source`: этот флаг задаёт, сколько читателей допускает гейт, и
  `false` над одним полномочным модулем модуль часов в LLM-генерацию не
  выпускает.
- `representation` описывает целочисленное мгновение. Мгновение — naive UTC
  `datetime` — закрепляют версии 4 и 5 backend-а §6.9, timezone-aware UTC
  `datetime` — версия 6: такая политика `representation` не объявляет, а её
  единственный полномочный модуль читает `datetime.datetime.now`.
- `conversion` — из закрытого набора `identity_ns`, `floor_ns_to_us`,
  `floor_ns_to_ms`, `floor_ns_to_s`; `unit` обязан совпадать с тем, что даёт
  конверсия, единица примитива — с её входом, а `models.<type>.fields.<field>`
  обязан быть `int`.

Что блокирует гейт (любая находка = BLOCK, в черновике и в линкере):

| код | смысл |
|---|---|
| `undeclared_wall_clock_access` | модуль без полномочия читает настенные часы |
| `alternate_wall_clock_source` | второй читатель при едином источнике, либо неразрешённый примитив внутри полномочного модуля |
| `clock_dependency_bypassed` | модуль, которому спека выдала часы (импорт полномочного модуля или его интерфейс в сигнатуре), читает часы хоста сам |
| `undeclared_elapsed_clock_access` | модуль без полномочия измеряет длительность |
| `disallowed_elapsed_clock_primitive` | полномочный модуль измеряет неразрешённым примитивом |
| `wall_clock_used_for_elapsed_duration` | длительность как разность двух показаний настенных часов (в том числе полученных через выданные часы) |
| `clock_representation_mismatch` | операция чтения возвращает не `<type>(<field>=<одно показание через conversion>)` |
| `wall_clock_sample_count_mismatch` | число показаний за одно чтение отличается от `samples_per_read` |
| `elapsed_clock_sample_count_mismatch` | при объявленном `elapsed_time.samples_per_read`: операция читает примитив иное число раз, либо чтение стоит вне операции |
| `elapsed_reading_used_as_instant` | при `elapsed_time.persisted: false`: показание длительности передано в конструктор `representation.type` |

Кому выданы часы и через какие имена — выводится из спеки
(`imports.module_internal`, `implementation_obligations`, сигнатуры
контрактов) и в блоке не повторяется. Спека без блока находится вне гейта:
необъявленное полномочие проверить нельзя. Поэтому спека, объявившая
`rules.system_clock_backend` (любой версии), обязана объявить и
`rules.time_source_policy`, иначе `time_source_policy_required`: часы, выданные
модулям, без политики не защищены от прямого чтения часов хоста. Код
детерминированных backend-ов проверяется против политики уже в
`validate_spec`, до Route B.

### 6.9 `system_clock_backend/v1`, `/v2`, `/v3`, `/v4`, `/v5`, `/v6`

Значение, которое возвращают часы, — внешнее наблюдение и от вызова к вызову
различно; код адаптера часов полностью определён спекой. Поэтому модуль
часов понижается детерминированно и в LLM-генерацию не попадает.
`determinism.*: false` для показания часов этому не противоречит.

Версия 1 (`python_system_utc_clock_v1`) — один конкретный класс порта `Clock`,
чей `now` возвращает timezone-aware UTC `datetime`:

```json
{
  "kind": "system_clock_backend",
  "schema_version": 1,
  "backend": {"emitter": "python_system_utc_clock_v1"},
  "wiring": {"module": "<module>", "concrete_class": "<Class>",
             "interface": "Clock", "models_module": "<models module>"},
  "time": {"source": "system_utc",
           "representation": "timezone_aware_utc_datetime",
           "read": "per_call"}
}
```

Версия 2 (`python_host_epoch_clock_v1`) — одна модульная операция,
возвращающая каноническое целочисленное мгновение:

```json
{
  "kind": "system_clock_backend",
  "schema_version": 2,
  "backend": {"emitter": "python_host_epoch_clock_v1"},
  "wiring": {"module": "<module>", "function": "<function>",
             "models_module": "<models module>"},
  "time": {"policy": "rules.time_source_policy", "read": "per_call"}
}
```

Примитив, число показаний и представление в backend-е не повторяются: они
читаются из `rules.time_source_policy` (§6.8) — тех же ячеек, по которым гейт
проверяет все остальные модули. Версия 2 требует: `single_host_source: true`
с `wiring.module` как единственным полномочным модулем, примитив
`time.time_ns`, `samples_per_read: 1`, объявленный `representation`;
`module_functions[<module>] == ["<function>"]` и контракт
`<function>: "() -> <representation.type>"`. Lowering фиксирован версией:
одно показание, целочисленное деление вниз на делитель конверсии,
конструирование `<type>(<field>=...)`; ни кеша, ни входного «текущего
времени», ни арифметики повторов, хранения, троттлинга или авторизации.
Любая иная ячейка, примитив или форма результата — дефект валидации, а не
повод отдать модуль генерации.

Версия 3 (`python_host_clock_v1`) — тот же модуль как единственный читатель
обоих часов хоста: операция настенных часов версии 2 и одна операция
длительности.

```json
{
  "kind": "system_clock_backend",
  "schema_version": 3,
  "backend": {"emitter": "python_host_clock_v1"},
  "wiring": {"module": "<module>", "wall_clock_function": "<function>",
             "elapsed_clock_function": "<function>",
             "models_module": "<models module>"},
  "time": {"policy": "rules.time_source_policy", "read": "per_call"}
}
```

Сверх требований версии 2 к `wall_clock` и `representation` версия 3
требует от `elapsed_time`: `authority_modules == ["<module>"]` (раздать
полномочие конечным модулям нельзя — это дефект валидации), ровно один
примитив `time.monotonic_ns`, `samples_per_read: 1`, `persisted: false`.
`module_functions[<module>]` — ровно две операции (порядок списка не значим),
контракты `<wall_clock_function>: "() -> <representation.type>"` и
`<elapsed_clock_function>: "() -> int"`. Lowering: операция настенных часов
побайтно та же, что в версии 2; операция длительности возвращает показание
примитива как есть — одно чтение, без пересчёта единиц, без обёртки. Иных
функций и классов модуль не содержит; обе операции принадлежат эмиттеру и
нот не требуют, покрытие подтверждает обе. Фокусная проверка дополнительно
доказывает, что показания длительности — целые, неубывающие и лежат между
двумя чтениями того же примитива проверяющим.

Версия 2 не расширяется: она по-прежнему владеет только операцией настенных
часов и служит спекам, где длительность измеряют другие модули.

Версия 4 (`python_host_naive_utc_clock_v1`) — одна модульная операция,
возвращающая настенное время хоста как naive UTC `datetime` (`tzinfo` равен
`None`). Она служит дизайну, чьи принятые мгновения — UTC без смещения, а
операции получают время импортированной функцией, а не удерживаемым портом:

```json
{
  "kind": "system_clock_backend",
  "schema_version": 4,
  "backend": {"emitter": "python_host_naive_utc_clock_v1"},
  "wiring": {"module": "<module>", "function": "<function>"},
  "time": {"policy": "rules.time_source_policy", "read": "per_call",
           "representation": "naive_utc_datetime"}
}
```

Представление закреплено версией, поэтому `rules.time_source_policy` его не
объявляет (`representation` отсутствует; объявленное — дефект валидации).
Политика обязана объявить `single_host_source: true` с `wiring.module` как
единственным полномочным модулем, примитив `datetime.datetime.now` и
`samples_per_read: 1`; модуль не держит полномочия на длительность.
`module_functions[<module>] == ["<function>"]`, контракт
`<function>: "() -> datetime"`. `<function>` — идентификатор, не ключевое
слово Python и не одно из имён, которые связывает сам выпущенный модуль
(`annotations`, `datetime`, `timezone`): иначе операция заменила бы импорт,
который читает её же тело, — дефект валидации. Lowering фиксирован версией: одно чтение
`datetime.now(timezone.utc)` за вызов и `.replace(tzinfo=None)` — ни кеша, ни
локального времени, ни второго чтения, ни арифметики. Иных функций и классов
модуль не содержит; операция принадлежит эмиттеру и нот не требует. Фокусная
проверка доказывает, что оба показания — naive `datetime` и лежат между
двумя naive UTC чтениями проверяющего.

Сколько раз операция потребителя читает часы и переиспользует ли она одно
мгновение — решение дизайна этой операции (State 2), а не backend-а:
backend отдаёт одно показание на вызов. Модуль, которому выданы часы
(импорт операции, `imports.module_internal`), читает время только через
неё; прямое чтение часов хоста — `clock_dependency_bypassed` (§6.8).

Версия 4 не измеряет длительность: её модуль не держит полномочия на
`elapsed_time`, а полномочие у любого другого модуля требует
детерминированного backend-а (`elapsed_clock_authority`, §6.8). Дизайну с
naive UTC мгновениями, который ещё и измеряет длительность, служит версия 5.

Версия 5 (`python_host_naive_utc_and_elapsed_clock_v1`) — операция настенных
часов версии 4 и одна операция длительности в том же модуле, единственном
читателе обоих часов хоста:

```json
{
  "kind": "system_clock_backend",
  "schema_version": 5,
  "backend": {"emitter": "python_host_naive_utc_and_elapsed_clock_v1"},
  "wiring": {"module": "<module>", "wall_clock_function": "<function>",
             "elapsed_clock_function": "<function>"},
  "time": {"policy": "rules.time_source_policy", "read": "per_call",
           "representation": "naive_utc_datetime"}
}
```

Сверх требований версии 4 к `wall_clock` версия 5 требует от `elapsed_time`:
`authority_modules == ["<module>"]`, ровно один примитив — `time.monotonic`
или `time.monotonic_ns`, `samples_per_read: 1`, `persisted: false`.
`module_functions[<module>]` — ровно две операции (порядок не значим);
контракты `<wall_clock_function>: "() -> datetime"` и
`<elapsed_clock_function>: "() -> float"` для `time.monotonic` или
`"() -> int"` для `time.monotonic_ns`. Имена обеих операций различны, не
ключевые слова Python и не связываемые модулем имена (`annotations`,
`datetime`, `timezone`, `time`). Lowering: операция настенных часов побайтно
та же, что в версии 4; операция длительности возвращает показание примитива
как есть — одно чтение, без пересчёта единиц (секунды `float` или
наносекунды `int`), без обёртки. Иных функций и классов модуль не содержит;
обе операции принадлежат эмиттеру. Фокусная проверка доказывает для
длительности объявленный тип, неубывание и попадание между двумя чтениями
того же примитива проверяющим. Потребитель, которому выдана операция
длительности, измеряет время только через неё; прямое чтение примитива —
`undeclared_elapsed_clock_access` (§6.8).

Версия 6 (`python_host_utc_and_elapsed_clock_v1`) — форма версии 5 для
дизайна, чьи мгновения — timezone-aware UTC `datetime`: один модуль,
единственный читатель обоих часов хоста, ровно две операции — настенные часы
и длительность:

```json
{
  "kind": "system_clock_backend",
  "schema_version": 6,
  "backend": {"emitter": "python_host_utc_and_elapsed_clock_v1"},
  "wiring": {"module": "<module>", "wall_clock_function": "<function>",
             "elapsed_clock_function": "<function>"},
  "time": {"policy": "rules.time_source_policy", "read": "per_call",
           "representation": "aware_utc_datetime"}
}
```

Требования к `rules.time_source_policy` — те же, что у версии 5:
`wall_clock.single_host_source: true` с `wiring.module` как единственным
полномочным модулем, примитив `datetime.datetime.now`, `samples_per_read: 1`;
представление закреплено версией, поэтому политика его не объявляет
(объявленное — дефект валидации); `elapsed_time.authority_modules ==
["<module>"]`, ровно один примитив — `time.monotonic` или
`time.monotonic_ns`, `samples_per_read: 1`, `persisted: false`.
`module_functions[<module>]` — ровно две операции (порядок не значим);
контракты `<wall_clock_function>: "() -> datetime"` и
`<elapsed_clock_function>: "() -> float"` для `time.monotonic` или
`"() -> int"` для `time.monotonic_ns`. Имена обеих операций различны, не
ключевые слова Python и не связываемые модулем имена (`annotations`,
`datetime`, `timezone`, `time`). Lowering: операция настенных часов — одно
чтение `datetime.now(timezone.utc)` за вызов, возвращённое как есть
(timezone-aware, `tzinfo` — UTC): ни `.replace`, ни кеша, ни локального
времени, ни арифметики; операция длительности побайтно та же, что в версии 5.
Иных функций и классов модуль не содержит; обе операции принадлежат эмиттеру
и нот не требуют. Фокусная проверка доказывает, что показания настенных
часов — timezone-aware `datetime` со смещением UTC, равным нулю, и лежат между
двумя timezone-aware UTC чтениями проверяющего; для длительности — то же, что
в версии 5. Как и в версии 5, потребитель, которому выданы часы, читает время
только через них: прямое чтение настенных часов — `clock_dependency_bypassed`,
прямое чтение примитива длительности — `undeclared_elapsed_clock_access`
(§6.8).

Версия 5 не расширяется: её мгновение остаётся naive UTC; дизайну с
timezone-aware UTC мгновениями служит версия 6, а не флаг в версии 5.

### 6.10 `data_provider_backend/v1`

Поставщик данных — детерминированный provider-модуль §15.9: единственный дом
значений политики и соответствий над таксономией (§15.2), которые читает
генерируемый код. Модуль состоит только из типизированных констант; поведения,
выборок, проверок и значений по умолчанию в нём нет.

```json
{
  "rules": {
    "data_provider_backend": {
      "kind": "data_provider_backend",
      "schema_version": 1,
      "backend": {"emitter": "python_constant_data_v1"},
      "wiring": {"module": "data_provider", "models_module": "app.models"},
      "constants": {
        "RETRY_LIMIT": {"value_type": "positive_integer", "value": 5},
        "WAIT_REASONS": {"value_type": "string_tuple", "value": ["service_unreachable", "outcome_unknown"]},
        "FAILURE_DELAYS": {
          "value_type": "record_tuple",
          "row_model": "FailureDelayRule",
          "value": [{"failure_count": 1, "delay_seconds": 0}]
        }
      }
    }
  }
}
```

**Закрытая форма (нарушение = DEFECT эмиттера):**

- Корень содержит ровно `kind`, `schema_version`, `backend`, `wiring`,
  `constants`; `backend` равен `{"emitter": "python_constant_data_v1"}`;
  `wiring` содержит ровно `module` и `models_module`.
- `module_functions[wiring.module]` перечисляет ровно объявленные константы и
  ничего больше; модуль, владеющий чем-то ещё, этим backend-ом не эмитируется.
- Имя константы — идентификатор `UPPER_SNAKE`; `constants` не пуст.
- Строка константы содержит ровно `value_type` и `value`, а для `record_tuple` —
  ровно `value_type`, `row_model`, `value`.

**Типы значений и сигнатура доступа, которую получает consumer:**

| `value_type` | значение | тип символа |
|---|---|---|
| `string` | непустая строка | `str` |
| `positive_integer` | целое больше нуля | `int` |
| `boolean` | `true` или `false` | `bool` |
| `string_tuple` | непустой список непустых строк без повторов | `tuple[str, ...]` |
| `string_mapping` | непустой объект строка → строка | `Mapping[str, str]` (только для чтения) |
| `record_tuple` | непустой список записей `row_model` | `tuple[RowModel, ...]` |

`row_model` — объявленная модель с полями, каждое из которых `str` или `int`;
ключи каждой записи в точности равны полям модели; строковая ячейка непуста,
целая ячейка — целое (ноль допустим). Модуль импортирует `row_model` из
`wiring.models_module`. Константы эмитируются в алфавитном порядке имён.

**Правила для автора спеки:**

- У значения один дом (§15.4): константа. То же значение не остаётся в другом
  namespace `rules` или `config` и не повторяется в contracts и notes.
- Consumer объявляет ребро `module_internal[consumer][wiring.module]` со списком
  символов, которые называет; note называет символ по имени: `the imported
  RETRY_LIMIT constant`. В локальную спеку consumer-а попадают имя и тип символа,
  значение — никогда.
- **Одна точная запись — одна скалярная константа.** Consumer, которому нужен
  один элемент набора или одно значение отображения, получает отдельную
  константу `string`, а не позицию в `string_tuple` и не ключ `string_mapping`:
  позиция в массиве идентификатором не является (§15.4).
- Note, называющая `record_tuple`, в той же note называет хотя бы одно поле
  `row_model`, по которому выбирается запись, либо контракт, чьи notes это
  делают.
- **Literal-check.** Значение константы `string`, импортированной consumer-ом, не
  встречается литералом в его коде. Проверяются значения длиной от трёх символов,
  не совпадающие с именем поля какой-либо модели. `string_tuple`,
  `string_mapping` и `record_tuple` — структурный словарь, который код consumer-а
  законно называет; их шов — сам типизированный импорт.
- Адрес `rules.data_provider_backend.constants.<SYMBOL>` достижим (§15.3) через
  `wiring.module`; ссылка из note ему не нужна и не пишется.

#### Версия 2: столбцы-перечисления, ключ и полнота

Версия 2 — надмножество версии 1; версия 1 не расширяется. Всё сказанное выше
верно и для неё, кроме формы строки `record_tuple` и типов полей `row_model`:
их расширяют ровно три вещи ниже, и все три — в `record_tuple`:

1. поле `row_model` может быть ещё `bool` или объявленным в `models`
   перечислением (`kind: enum`); ячейка такого поля — `true`/`false` или
   значение члена перечисления, и модуль импортирует это перечисление из
   `wiring.models_module` вместе с `row_model`;
2. `key` — непустой список полей `row_model` без повторов: записи различаются
   по ключу, повтор ключа — DEFECT;
3. `total: true` — только вместе с `key`, все поля которого — перечисления или
   `bool`: записи покрывают каждое сочетание их членов. Член, добавленный в
   перечисление без своей записи, — DEFECT эмиттера, а не молчаливый пропуск.

Строка `record_tuple` содержит ровно `value_type`, `row_model`, `value` и,
необязательно, `key` и `total`; `wiring.models_module` равен пути модуля
`models` (`module_paths.models`). Член перечисления эмитируется через значение
(`OrderStatus('shipped')`), сигнатура доступа не меняется:
`tuple[RowModel, ...]`. Ячейка столбца-перечисления — ссылка на член, а не
второй дом его значения (§15.4): дом члена — перечисление в `models`.

Так одной формой выражаются четыре вида знания о членах перечисления, которое
читает код (§15.2, «Соответствие над таксономией»): категория — таблица с
полем-ключом и полем `bool` при `total: true`, так что новый член обязательно
классифицирован; соответствие член → член — поле-перечисление; отношение между
членами — ключ из двух полей; значение у пары членов разных перечислений — ключ
из полей обоих. Значение у члена — строка, целое, `bool` или член другого
перечисления; для значения фиксированной точности или составного значения формы
нет. Соответствие члена функции или методу — не данные: это контракт или правило
backend-а.

```json
"ORDER_STATUS_CLASSES": {
  "value_type": "record_tuple",
  "row_model": "OrderStatusClass",
  "key": ["status"],
  "total": true,
  "value": [
    {"status": "draft", "terminal": false},
    {"status": "paid", "terminal": false},
    {"status": "shipped", "terminal": true}
  ]
}
```

с `"OrderStatusClass": {"fields": {"status": "OrderStatus", "terminal": "bool"}}`
и `"OrderStatus": {"kind": "enum", "values": ["draft", "paid", "shipped"]}`.

### 6.11 Модуль настроек запуска (`runtime_settings`)

Настройки запуска — второй детерминированный provider §15.9: значения `config`,
которые зависят от окружения процесса. Backend выбирается владением: модуль
`runtime_settings`, которому принадлежит ровно одна функция
`load_runtime_settings`, эмитируется детерминированно; отсутствие таблицы тогда
является DEFECT, а не поводом генерировать модуль моделью.

```json
{
  "config": {
    "runtime_environment_variables": {
      "kind": "runtime_environment_variables",
      "schema": {
        "closed": true,
        "entry_fields": ["target", "value_type", "requiredness", "normalization",
                         "default_when_absent", "accepted_values", "validation_reference"],
        "value_types": ["string", "positive_integer"],
        "requiredness_values": ["required", "optional"],
        "normalization_values": ["none", "base10_integer"],
        "default_environments": ["development", "test", "production"],
        "constraint_kinds": ["less_than_or_equal"]
      },
      "variables": {
        "SEARCH_MAX_LIMIT": {
          "target": "RuntimeSettings.search_max_limit",
          "value_type": "positive_integer",
          "requiredness": "optional",
          "normalization": "base10_integer",
          "default_when_absent": {
            "development": "= config.search.max_limit",
            "test": "= config.search.max_limit",
            "production": "= config.search.max_limit"
          },
          "accepted_values": null,
          "validation_reference": null
        }
      },
      "constraints": []
    }
  }
}
```

**Закрытая форма:**

- `kind` равен `runtime_environment_variables`; `schema.closed` равен `true`;
  `schema.entry_fields` содержит все семь полей записи; `value_types`,
  `requiredness_values`, `normalization_values` и `constraint_kinds` — непустые
  подмножества закрытых наборов backend-а: типы `string`,
  `runtime_environment`, `origin`, `comma_separated_list`, `positive_integer`,
  `boolean`; обязательность `required`, `optional`, `required_in_production`;
  нормализации `none`, `trim_lowercase`, `canonical_origin`, `split_comma_trim`,
  `base10_integer`; ограничение `less_than_or_equal`. `default_environments` —
  ровно `development`, `test`, `production`.
- Ключ `variables` — имя переменной окружения; `target` называет поле объявленной
  модели настроек, которую возвращает `load_runtime_settings`.
- Значение по умолчанию записывается ссылкой `= config.<namespace>.<лист>` на
  единственный дом значения; операнды `constraints` — ссылки на строки этой же
  таблицы. Это ссылки блока данных на блок данных, которые §15.3 засчитывает как
  достижимость; весь `config` считается потребляемым модулем настроек.

**Правила для автора спеки:**

- Настройку, которую читает генерируемый код, note называет полем объекта
  настроек, полученного от `load_runtime_settings`, а не адресом `= config.*`.
- Второго поставщика настроек не бывает: чтение окружения и значения по умолчанию
  вне этого модуля — дефект.
- Детерминированный backend, которому нужна настройка, получает её так же: его IR
  называет поле модели настроек (`RuntimeSettings.<поле>`), которое является
  `target` ровно одной строки таблицы, а эмитированный модуль вызывает
  `load_runtime_settings` по ребру, объявленному в `imports.module_internal`.
  Строка с `target: validation_only` до кода не доходит: её значение проверяется
  при старте и больше нигде не читается. Так устроен `binary_storage_backend/v2`
  (`settings.storage_root`, `settings.read_limit`). `binary_storage_backend/v1`
  читает переменные окружения сам и нарушает это правило.
- Объявленная таблица понижается только в модуль, который владеет ровно
  `load_runtime_settings`: ровно один такой модуль и ни одного другого символа в
  нём, иначе `runtime_settings_owner_missing`, `runtime_settings_owner_ambiguous`
  или `runtime_settings_owner_not_exclusive`. Модуль с лишним символом ушёл бы в
  LLM-генерацию вместе с границей окружения.
- Спека без модуля настроек не имеет пути от листа `config` к генерируемому
  коду; такой лист либо читает детерминированный backend (§15.3.1), либо он
  недостижим и является ошибкой спеки (§15.3).

### 6.12 `sqlite_unit_of_work_backend/v1`

`rules.sqlite_unit_of_work_backend` — нормативный закрытый IR единицы работы
SQLite над репозиториями `rules.persistence_backend` (§6.2, §6.3): стор, который
на каждый `begin` открывает одно соединение, транзакция, которая строит на нём
каждый репозиторий с собой в роли его контекста, и, по желанию, bootstrap-стор
«создать, если пусто». Это отдельный модуль со своей разводкой, а не поле
persistence IR: репозиторий v2 не владеет `begin`/`commit`/`rollback`/`close`
(§6.2), их держит эта единица работы. Версия 1 поддерживает только emitter
`python_sqlite_unit_of_work_v1`.

Форма закрыта:

```json
{
  "kind": "sqlite_unit_of_work_backend",
  "schema_version": 1,
  "backend": {"emitter": "python_sqlite_unit_of_work_v1"},
  "wiring": {
    "module": "<module>",
    "models_module": "<package>.models",
    "error_class": "<Error>",
    "store_class": "<Store>",
    "transaction_class": "<Transaction>",
    "context_interface": "<ContextInterface>"
  },
  "accessors": [
    {"accessor": "<name>", "repository": "<persistence_backend repository>"}
  ],
  "unbacked_methods": {"methods": ["<sorted names>"], "reason": "<recorded deferral>"},
  "transaction": {
    "connection": "one_per_begin",
    "schema": "create_on_begin_in_accessor_order",
    "close": "exactly_once",
    "commit_failure": "rollback_then_close",
    "use_after_close": "raise_error_class",
    "error_translation": "every_exception_to_error_class"
  },
  "bootstrap_store": {
    "module": "<module>",
    "class": "<Class>",
    "port": "<Port>",
    "operation": "<operation>",
    "guard_table": {"ref": "config", "path": ["<section>", "<table name key>"]},
    "writes": [
      {"parameter": "<parameter>", "repository": "<persistence_backend repository>", "method": "<insert method>"}
    ],
    "transaction": {
      "begin": "exclusive",
      "driver_autocommit": "disabled",
      "schema": "create_for_written_repositories",
      "when_not_empty": "rollback_and_return_false",
      "close": "exactly_once",
      "error_translation": "sqlite_database_error_to_error_class"
    }
  }
}
```

`unbacked_methods` и `bootstrap_store` необязательны, остальные ключи
обязательны; неизвестный ключ на любом уровне — DEFECT.

**Разводка.** Имена в `wiring`, `bootstrap_store` (`module`, `class`, `port`,
`operation`) и `accessor` — идентификаторы; `models_module` — dotted-путь.
`error_class`, `store_class` и `transaction_class` различны; модуль
`wiring.module` владеет ровно ими тремя (`module_functions`); модуль
`bootstrap_store.module` отличается от него и владеет ровно
`bootstrap_store.class`. У обоих модулей есть importable `module_paths`.
`context_interface` — интерфейс `models` с ровно такими контрактами:

```text
<ContextInterface>.assert_open(self) -> None
<ContextInterface>.translate_error(self, error: BaseException) -> BaseException
```

Фиксированные контракты версии:

```text
<Error>.__init__(self) -> None                                   единственный контракт класса
<Store>.__init__(self, database_url: str) -> None                ровно эти два
<Store>.begin(self) -> <Transaction>
<Transaction>.__init__(self, connection: object) -> None
<Transaction>.commit(self) -> None
<Transaction>.rollback(self) -> None
<Transaction>.assert_open(self) -> None
<Transaction>.translate_error(self, error: BaseException) -> BaseException
<Transaction>.<accessor>(self) -> <RepositoryInterface>          по одному на accessor
<Repository>.__init__(self, connection: object, context: <ContextInterface>) -> None
```

Транзакция может объявить помощники `_assert_open(self) -> None` и
`_translate_persistence_error(self, error: BaseException) -> <Error>` — только с
этими сигнатурами; emitter определяет их всегда.

**Accessors.** Список непуст; ни accessor, ни repository не повторяются; имя
accessor-а не начинается с `_` и не совпадает с фиксированным методом
транзакции. `repository` — строка `rules.persistence_backend.repositories`;
модуль репозитория и его `schema_function` читаются оттуда и в этом IR не
повторяются. Интерфейс accessor-а — тип возврата
`contracts.<Transaction>.<accessor>`: контракт без параметров, возвращающий
интерфейс `models`. Этот интерфейс объявляет хотя бы один метод, и репозиторий
объявляет каждый его метод с той же сигнатурой. Схемы создаются, а репозитории
строятся в порядке `accessors`.

**Что выводится из contracts, а не перечисляется.** Каждый прочий контракт
`<Transaction>.<method>` делегируется единственному accessor-у, чей интерфейс
объявляет этот метод с той же сигнатурой. Ни одного или несколько — DEFECT,
если метод не перечислен в `unbacked_methods`. `unbacked_methods.methods` —
непустой отсортированный список без повторов; каждый элемент — объявленный
делегируемый контракт транзакции, который не объявляет ни один интерфейс
accessor-а (иначе DEFECT); `reason` — непустая запись отложенного решения.
Такой метод проверяет, что транзакция открыта, и поднимает `<Error>`, никогда
не возвращая молча `None` или пустой результат. Делегируемые и записывающие
методы принимают только простые аннотированные позиционные параметры; имена в
аннотациях — модели, builtins, локальные классы модуля или `UUID`, `date`,
`datetime`, `Decimal`.

**Семантика `transaction` фиксирована версией** (§6.0): блок — закрытые
константы, иное значение — DEFECT. `begin` открывает одно соединение, создаёт
схемы accessor-ов и возвращает транзакцию; любой сбой закрывает соединение и
поднимает `<Error>`. Accessor проверяет открытость и возвращает свой
репозиторий; делегированный метод переводит любое исключение в `<Error>`.
`commit` и `rollback` закрывают ровно один раз, сбой `commit` сначала
откатывает и закрывает; после закрытия любая операция поднимает `<Error>`;
`translate_error` всегда возвращает `<Error>`. `<Error>.__init__` задаёт
фиксированное сообщение без деталей драйвера.

**`bootstrap_store`.** `port` — интерфейс `models`, отличный от
`context_interface`, с ровно одним контрактом `<Port>.<operation>`;
`<operation>` не начинается с `_` и не совпадает с фиксированным методом.
Контракты `bootstrap_store.class` ровно:

```text
<Class>.__init__(self, database_url: str) -> None
<Class>.assert_open(self) -> None
<Class>.translate_error(self, error: BaseException) -> BaseException
<Class>.<operation>(self, <parameter>: <Model>, ...) -> bool     та же сигнатура, что <Port>.<operation>
```

`writes` непуст и записывает каждый параметр операции ровно один раз, в
порядке параметров: `repository` — репозиторий `persistence_backend`,
`contracts.<Repository>.<method>` равен `(self, <name>: <Model параметра>) ->
None`, имя модуля репозитория не совпадает с `connection`, `cursor`, `error`
или параметром операции. `guard_table` — ровно
`{"ref": "config", "path": [<section>, <key>]}`: `config.<section>.<key>` — имя
таблицы `persistence_backend`, чей `table_name_ref` равен `<key>`, и модель этой
таблицы записывается одним из `writes`. Семантика `bootstrap_store.transaction`
фиксирована версией: одно соединение с выключенным autocommit драйвера, схемы
записываемых репозиториев, `BEGIN EXCLUSIVE`, проверка строки в guard table;
строка есть — откат и `False`; иначе запись через репозитории, commit и `True`;
сбой — откат; закрытие ровно один раз; `translate_error` переводит в `<Error>`
только `sqlite3.DatabaseError`.

**Правила для автора спеки:**

- Классы, реализующие `context_interface` и `port`, записываются в
  `implementation_obligations` с disposition `local` (§5.1): интерфейс, который
  получают репозитории, привязан к детерминированному backend-у, а не оставлен
  генератору.
- Note называет выпущенные символы — стор, транзакцию, класс ошибки,
  bootstrap-стор — их именами; в редакции 3 адресов
  `= rules.sqlite_unit_of_work_backend.*` в note нет (§15.3.1).
- Любое неизвестное поле, другое значение `transaction`, отсутствующий или
  несовпадающий контракт или неоднозначное делегирование останавливает
  генерацию fail-closed; fallback к LLM запрещён.

### 6.13 `record_construction_backend/v1`

`rules.record_construction_backend` версии 1 — закрытый IR построения записей
объявленных моделей из входов: из какого источника каждое поле цели и какое
поле входа отброшено и почему. Прежде это описывалось прозой notes («same-named
field of …», «None, never amended») и переизобреталось генерацией в каждом
модуле. Единственный emitter — `python_record_builders_v1`. IR допустим в
редакциях 2 и 3.

Форма закрыта:

```json
{
  "kind": "record_construction_backend",
  "schema_version": 1,
  "backend": {"emitter": "python_record_builders_v1"},
  "wiring": {"module": "record_builders", "models_module": "<package>.models"},
  "constructions": {
    "<builder>": {
      "form": "construct",
      "target": "<Model>",
      "consumers": ["<module>"],
      "over": null,
      "element": null,
      "base": null,
      "parts": {
        "<part>": {"target": "<Model>", "over": null, "element": null, "fields": {}}
      },
      "fields": {"<field>": {"ref": "name", "name": "<parameter>"}},
      "dropped": {"<name>": {"<field>": {"reason": "checked_only", "decision": null}}}
    }
  }
}
```

Все ключи обязательны; неизвестный ключ на любом уровне — DEFECT.

**Разводка.** `wiring.module` — идентификатор модуля построителей (один на
проект), `models_module` — dotted-путь, равный `module_paths.models`.
Модуль `wiring.module` владеет ровно функциями из `constructions`
(`module_functions`), и никакой другой модуль не владеет функцией с тем же
именем. Имя построителя публично. Сигнатура построителя — только
`contracts[<builder>]`, без параметров по умолчанию; в IR она не повторяется.

**Строка построения.**

- `form`: `construct` — новая запись; `replace` — новая запись того же типа
  вместо входной (неизменяемые модели).
- `target` — объявленная модель-запись (не `enum`, не `interface`).
- `consumers` — непустой список различных модулей, которые вызывают
  построитель; модуль построителей среди них не бывает.
- `over` и `element` — вместе или оба `null`. `over` — ref `name`, `field`
  или `part_field` без `convert` на коллекцию `list[T]` или `tuple[T, ...]`;
  `element` — имя, под которым элемент `T` виден ссылкам. Тогда построитель
  возвращает `list[target]`, по записи на элемент, в порядке коллекции; иначе —
  `target`.
- `base` — при `replace` обязателен и только там: имя параметра типа
  `target`. Поля, которых нет в `fields`, переходят из `base` без изменения;
  `fields` не повторяет поле ссылкой на то же поле `base` (второй дом
  значения).
- `parts` — именованные вложенные построения одиночной строки `construct`.
  Строка части содержит ровно `target`, `over`, `element`, `fields` и всегда
  строит новую запись. Части образуют ациклический граф по ссылкам
  `part`/`part_field`; каждая часть используется; поле части-коллекции снаружи
  её не читается — снаружи видна только вся коллекция.
- `fields` — ровно один источник на каждое поле цели (при `replace` — на
  каждое изменяемое поле); поля вне модели нет.
- `dropped` — для каждого модельного имени (параметр или `element` типа
  модели-записи) поля, которые построение сознательно не читает: код причины и
  `decision` — идентификатор решения или инварианта кейса либо `null`.

Параметры, элементы и части одного построителя называются по-разному.
Прочитанные поля не перечисляются: у факта «поле прочитано» один дом — сама
ссылка (§15.4). Ссылка `name` и аргумент `call` с модельным именем читают все
его поля; `base` расходует все поля своего параметра.

Источник поля — листовой ref §6.0 из закрытого набора версии:

| ref | ячейки | значение |
|---|---|---|
| `name` | `name` | параметр контракта или `element` целиком |
| `field` | `of`, `field` | одно поле модельного имени — ровно один уровень |
| `part` | `name` | запись или коллекция части |
| `part_field` | `part`, `field` | поле одиночной части |
| `call` | `function`, `args` | результат детерминированного контракта без портов; `args` — массив имён |
| `fresh_id` | `kind` | новый идентификатор; `kind`: `uuid4` |
| `constant` | `symbol` | константа поставщика данных §6.10 |
| `enum` | `type`, `member` | член объявленного перечисления — имя, которое пишет emitter моделей (как в §6.1) |
| `literal` | `value` | `true` или `false` |
| `none` | — | `None` (поле nullable) |
| `empty` | — | пустая коллекция |

Часов в наборе нет: построитель не читает часы, мгновение — всегда параметр
построителя. Одно показание настенных часов на операцию остаётся у
вызывающей операции (§6.8, §6.9).

`name`, `field` и `part_field` могут нести `convert` из закрытого набора:

| `convert` | из → в | значение |
|---|---|---|
| `uuid_canonical_string` | `UUID` → `str` | каноническая строка идентификатора |
| `is_present` | `T \| None` → `bool` | источник не `None` |
| `enum_by_value` | `str` → перечисление поля цели | член по значению |
| `naive_utc` | `datetime` → `datetime` | aware приводится к UTC без зоны, naive не меняется |

Конверсия nullable-источника пропускает `None` насквозь, кроме `is_present`.
Выражений, условий, сумм, строковых и числовых литералов нет: значение,
которое вычисляется поведением, приходит параметром построителя, а его
вычисление остаётся поведением вызывающей функции. Строковое значение,
которое читает код, — член перечисления или константа поставщика (§15.3.1).

`call` называет функцию из `contracts` с `determinism: true`, без параметра
типа `interface`, с публичным именем, которой владеет модуль, отличный от
модуля построителей и от каждого потребителя, — либо другой построитель этого
IR (без циклов вызовов). Число и типы `args` совпадают с параметрами
контракта. Приватный помощник, который нужен как источник, становится
публичной функцией модуля своей политики.

Коды причины отброса — закрытый набор: `not_in_target`,
`authorization_fact`, `checked_only`, `confidential`, `stored_elsewhere`,
`superseded_by_persisted`, `filter_only`, `ordering_only`, `binary_boundary`.

**Замыкание (нарушение = невалидная спека):** у каждого поля цели и каждой
части ровно один источник, поля вне модели нет; каждое поле каждого
модельного имени прочитано ссылкой или отброшено, но не то и другое; каждый
параметр использован; тип источника присваивается типу поля по §12 без
неявных преобразований (`T` в `T | None`; коллекция части — в `list[T]` или
`tuple[T, ...]`; `none` — только в nullable, `empty` — только в коллекцию,
`fresh_id` — только в `UUID`, `literal` — в `bool`, `constant` — по типу
доступа §6.10); все имена, части, функции, члены и символы существуют;
`determinism` построителя равен `false` ровно тогда, когда он сам или
вызванный им построитель содержит `fresh_id`; у каждого потребителя есть ребро
`imports.module_internal[<consumer>][<wiring.module>]` с построителем, у модуля
построителей — ребро к поставщику данных с каждой `constant` и к модулю
каждой вызываемой функции с её именем; граф импорта без циклов. Workbench
проверяет то же на передаче State 6
(`deterministic_record_construction_closure`, коды RC001–RC015), фабрика — в
`validate_spec` до генерации; обе стороны прогоняют один набор фикстур.

**Lowering** фиксирован версией: одна функция на построитель в
лексикографическом порядке имён; части — в топологическом порядке с
лексикографическим разрешением ничьих; каждое поле — keyword-аргумент
конструктора в порядке объявления полей модели; `replace` понижается в полный
конструктор, где неизменённые поля — `base.<field>`; `over` — list
comprehension; `fresh_id` — новый UUID4 на поле и на элемент. Ветвлений,
исключений и ввода-вывода нет.

**Потребитель.** Note потребителя называет построитель именем выпущенного
символа (§15.3.1) и не описывает источники полей. Локальная спека
потребителя получает `rules.record_construction_backend` как вид владения —
`{"owned_targets": {"<Model>": ["<builder>"]}}`: цели (и цели частей) всех
построителей, где он записан потребителем; таблица источников в промпт не
идёт. Модуль, которому спека выдала построитель цели, сам эту цель не
конструирует: вызов её конструктора, `model_construct`/`model_validate` или
`model_copy` параметра этого типа — `record_construction_bypassed` (BLOCK).

Новая форма ref, конверсии или кода причины — новое значение закрытого
набора и новая версия, если меняет смысл хотя бы одной валидной спеки.

---

## 7. imports

```json
{
  "imports": {
    "stdlib": ["os", "json", "logging", "sqlite3"],
    "third_party": [
      "import streamlit as st",
      "from PIL import Image",
      "import anthropic"
    ],
    "internal": {
      "models": ["SpecItem", "ProjectMeta", "RecognitionResult", "CLAUDE_MODEL", "DB_PATH"],
      "upload_handler": ["validate_file", "extract_images"],
      "preprocessor": ["preprocess"],
      "claude_client": ["ClaudeClient"],
      "exporter": ["export_excel", "export_pdf"],
      "db": ["Database"],
      "parser": ["parse_response"]
    },
    "module_internal": {
      "upload_handler": {
        "models": ["RecognitionResult"],
        "preprocessor": ["preprocess"]
      }
    }
  }
}
```

**Правила:**
- `stdlib` — имя модуля (`"json"`) или полная import-строка
  (`"from decimal import Decimal"`). Голое имя модуля — runtime-импорт, оно
  **не связывает типовых имён**; тип, используемый в полях или сигнатурах,
  обязан быть связан полной строкой
- `third_party` — полные строки импорта как в коде
- `internal` — модуль → список экспортируемых символов (функции, классы, константы)
- `module_internal` — явный граф зависимостей: consumer → provider → список
  импортируемых символов. Имена consumer/provider — логические ключи из
  `module_functions`; каждый символ обязан принадлежать provider. Это
  **единственный авторитетный источник** внутренних импортов consumer-а:
  объявленные символы входят в его локальную спеку всегда
- Кроме объявленных, проектор импортирует типы, названные в сигнатурах
  contracts consumer-а и в контрактах provider-функций, объявленных в его
  `module_internal`: это структурная ссылка, а не вывод из текста.
  Перечислять такие типы в `module_internal` не обязательно; перечисление
  не ошибка
- `module_internal[consumer][provider]` — **полный и минимальный** прямой
  runtime import surface consumer-модуля, а не копия публичного API
  provider-а: ровно те символы, которые код consumer-а называет напрямую —
  вызывает, конструирует, проверяет (членство в enum, тип), пишет в
  аннотации. Само наличие символа в `models`, `imports.internal` или
  `module_functions[provider]` зависимостью не является. Недостающий символ —
  такая же ошибка спеки, как лишний: в строгом режиме импортов (ниже)
  сгенерированный модуль без него отвергается
- Для provider-а `models` перечисляй ровно модели, enum и interface, которые
  consumer непосредственно называет, конструирует или проверяет в своём
  runtime коде. Тип поля выбранной модели, variants discriminated union и
  другие транзитивные model-ссылки расширяют model-context локального
  прохода и входят в Python-import consumer-а только тогда, когда consumer
  обращается к ним сам: сравнивает с членом enum (`Cardinality.MANY`),
  конструирует вложенную модель, проверяет тип
- Запрещено заполнять `module_internal` широким переносом всего
  `imports.internal[provider]`, всего реестра `models` или wildcard-семантикой
  «может понадобиться». Лишний символ реально раздувает dependency graph,
  affected-set и prompt context; это ошибка спеки, а не безвредная
  избыточность
- Если consumer не импортирует ни одного символа provider-а, ребро provider-а
  отсутствует целиком. Facade/router также перечисляет только реально
  используемые символы, даже если по замыслу имеет доступ ко многим операциям
- **Вывод импортов из текста — подсказка, а не источник.** Проектор локальной
  спеки находит кандидатов в импорт по тексту: имя чужого экспорта,
  встреченное **целым словом** в позитивном тексте notes или в тексте
  contracts consumer-а, и модели context closure. Каждый такой символ, не
  объявленный в `module_internal`, отчёт проектора
  (`python -m tools.slicer report --spec <base spec>`) называет находкой
  `SLICE_IMPORT_UNDECLARED` (repair_class `spec`): его объявляют в
  `module_internal` или убирают потребность в нём
  - Строгий режим импортов (политика проектора `strict_imports`) — поведение
    фабрики по умолчанию с 2026-11-21: выведенные символы не импортируются;
    импорт consumer-а = объявленное в `module_internal` + типы сигнатур
    contracts. Символ, которого нет ни там, ни там, в промпт генерации не
    попадает: спека проекта объявляет каждый импорт, который использует её код
  - Выход для спеки, ещё не объявившей свои импорты:
    `CODE_FACTORY_STRICT_IMPORTS=0` (или `--no-strict-imports` у
    `tools/build_local_spec.py`) — выведенные символы снова **добавляются** к
    объявленным. Отчёт проектора всегда считает с выводом, поэтому называет
    недостающие объявления и в строгом режиме
  - Пока вывод импортирует, действуют правила имён, защищающие от ложного
    вывода:
    - экспортируемая функция не носит имя параметра ни одного контракта: параметр
      в сигнатуре consumer-а становится импортом функции, а внутри тела затеняет её;
    - экспортируемая функция, носящая имя поля модели, превращает каждое упоминание
      этого поля в note или contract любого модуля в импорт функции; для `models`,
      который функций не импортирует, это остановка генерации. Такое имя допустимо,
      только пока поле называют лишь модули, действительно вызывающие функцию;
      новой функции такое имя не дают;
    - экспортируемая функция не носит обиходное слово, которым notes пользуются
      как словом (`inspect`, `author`, `activate`): такая фраза в note чужого
      модуля становится ребром зависимости и может замкнуть цикл импортов;
    - note, которая не должна создавать ребро, не называет чужой экспорт целым
      словом
- Полные import-строки — авторская форма записи. Нормализация разбирает их
  один раз в структурную форму (module, symbol, alias); все последующие
  инструменты (resolver, validator, inspector, slicing, generator) работают
  только по структурной таблице, а не по regex-разбору Python-текста
- `stdlib_by_module` и `third_party_by_module` — module → список полных import
  строк, необходимых конкретному модулю. Для записи в этих таблицах projector
  обязан перенести import в local spec без поиска имени библиотеки в notes или
  contracts. Глобальные `stdlib`/`third_party` остаются каталогом допустимых
  imports; module-scoped таблицы являются структурным доказательством
  необходимости. Не объявленный там module import может быть сужен только по
  связанному импортом symbol/type, но не по совпадению сырого текста import
  statement с prose

**`internal` и `module_internal` отвечают на разные вопросы:**
- `internal` определяет полный публичный export surface provider-модуля
- `module_internal` определяет минимальный прямой import surface каждого
  consumer-модуля
- локальный model-context может быть транзитивно шире прямого runtime-import,
  но не должен превращать этот context closure в новые dependency edges

---

## 8. module_functions

**Что это:** явный маппинг каждой функции/класса/константы на модуль.

```json
{
  "module_functions": {
    "app": ["check_api_key", "init_session_state", "render_sidebar", "main"],
    "claude_client": ["ClaudeClient", "RECOGNITION_PROMPT"],
    "db": ["Database"],
    "models": ["SpecItem", "ProjectMeta", "RecognitionResult", "CLAUDE_MODEL", "DB_PATH"],
    "parser": ["validate_item", "parse_response"],
    "preprocessor": ["to_rgb", "auto_rotate", "enhance_scan", "normalize_dpi", "preprocess"],
    "upload_handler": ["get_extension", "validate_file", "extract_images"],
    "exporter": ["export_excel", "export_pdf"]
  }
}
```

**Правила:**
- Каждая функция и константа из `contracts` должна быть ровно в одном модуле
- Для классов — указывай имя класса, методы подтянутся автоматически
- Класс неделим при назначении модулю: методы следуют за классом. Если один
  метод не принят deterministic backend-ом, весь владеющий persistence module
  (`schema_function` плюс одна repository class) остаётся на LLM-path.
  Частичное смешивание и companion-делегирование для членов типа запрещены.
- Константы (UPPER_CASE) тоже включай
- Если функция не указана — она попадёт в модуль из `default_module` (по умолчанию `"app"`)
- Предпочитай глубокие модули с ясными смысловыми границами. Если функция является guard/policy/catalog/storage/render helper, вынеси её в соответствующий модуль, а не оставляй в толстом endpoint/script.
- `api`/router modules должны содержать минимум orchestration и не становиться владельцами бизнес-логики.

**Разница с `imports.internal`:**
- `imports.internal` — что модуль ЭКСПОРТИРУЕТ другим (публичный API)
- `module_functions` — что модуль СОДЕРЖИТ внутри (все функции, включая внутренние)

Пример: `preprocessor` экспортирует только `preprocess`, но содержит также `to_rgb`, `auto_rotate`, `enhance_scan`, `normalize_dpi`.

---

## 9. module_order и function_order

```json
{
  "module_order": ["upload_handler", "preprocessor", "claude_client", "parser", "exporter", "db", "app"],
  "function_order": ["check_api_key", "init_session_state", "render_sidebar", "..."]
}
```

- `module_order` — порядок сборки модулей (зависимости идут первыми)
- `function_order` — порядок функций внутри файлов (для читаемости)
- Если добавлен новый helper/guard/catalog/policy модуль, явно поставь его в `module_order` после его зависимостей и до потребителей.

---

## 10. module_paths

**Что это:** маппинг модулей на пути в файловой системе проекта.

**Когда нужен:** когда проект использует вложенную структуру директорий, а не плоскую раскладку файлов.

```json
{
  "module_paths": {
    "models": "core/models",
    "db": "storage/db",
    "parser": "core/parser",
    "preprocessor": "processing/preprocessor",
    "app": "app"
  }
}
```

**Правила:**
- Ключ — имя модуля (как в `module_functions`)
- Значение — путь без расширения `.py` (добавляется автоматически)
- Если модуль не указан в `module_paths` — дефолтится к `"<module_name>.py"` в корне
- Если секция отсутствует целиком — все модули ложатся в корень (плоская структура)
- Вложенная структура предпочтительна, когда она отражает смысловые границы: `core/*`, `domain/*`, `services/*`, `adapters/*`, `rendering/*`, `api/*`.
- Не бойся разделять старый файл на несколько `module_paths`, если это уменьшает связность и делает промпт для LLM уже и точнее.

**Пример использования:** агент при генерации кода берёт `path` из нормализованной спеки и создаёт файл по указанному пути: `core/models.py`, `storage/db.py` и т.д.

---

## 11. default_module

**Что это:** имя модуля, в который попадают неопределённые функции.

```json
{
  "default_module": "app"
}
```

**Правила:**
- Строка с именем модуля
- Если секция отсутствует — дефолтится к `"app"`
- Модуль с этим именем должен существовать в `module_functions`
- Сюда попадают функции из `contracts` без записи в `module_functions`.
- Для notes `default_module` не применяется: неизвестный или отсутствующий
  префикс является ошибкой нормализации.

---

## 12. Система типов и происхождение имён

**Что это:** правило замыкания языка. Пространство типов спеки состоит из трёх
источников:

1. **builtins** — закрытый список, фиксируемый этим стандартом:
   `str`, `int`, `float`, `bool`, `bytes`, `None`, `object`, `dict`, `list`,
   `set`, `tuple`, `Exception`, `BaseException`, плюс формы `Literal[...]`,
   `type[X]` и nullable-запись `X | None`.
   Список не расширяется под проект.
2. **объявленные модели** всех `kind` (включая `discriminated_union`,
   `interface`, enum и структурные spec-данные).
3. **символы, связанные полными import-строками** в `imports.stdlib` /
   `imports.third_party` (после структурной нормализации, см. раздел 7).
4. **классы, которыми владеют модули**: символ, экспортируемый через
   `imports.internal` и имеющий хотя бы один классовый контракт
   `Имя.метод` в `contracts`. Экспортированные функции и константы типами
   не являются.

**Правила:**
- Каждое имя в type position (поле модели, сигнатура contracts, `variants`)
  обязано резолвиться ровно в один источник. Неизвестное имя — ошибка
  валидации, не warning.
- **Коллизия происхождения — всегда BLOCK:** builtin, модель, import,
  interface и union не могут неоднозначно владеть одним локальным именем.
- Совпадение имени экспортируемой функции с именем поля модели или параметра
  контракта коллизией происхождения типов не является и этой таблицей не
  ловится; его регулируют правила имён раздела 7, потому что оно создаёт
  выведенный импорт.
- Таблицу происхождения строит один общий resolver; validator, inspector,
  slicing и generator обязаны использовать его, а не собственные списки.
  Проектные allowlist'ы известных типов запрещены.

### Нормативный NOT-list

Следующее в язык спецификаций **не входит**. Это нормативные запреты, а не
пояснительные заметки; их обход через notes или нестандартные ключи делает
спеку невалидной:

- generics / TypeVar
- untagged unions — union без дискриминатора (nullable-форма `X | None`
  остаётся полевой записью, а не union-конструкцией)
- callable-типы и иные runtime-only типы в полях моделей
- модельное наследование как механизм union: принадлежность варианта
  объявляется в `variants`, а не через subclass
- проектное расширение builtins: новый тип — это модель, объявленный import
  или изменение этого стандарта
- восстановление `interface` из реализации: методы порта существуют только в
  `contracts`
- произвольный именованный `type_alias`: alias может появляться лишь как
  форма эмиссии именованных конструкций языка (см. раздел 5)

---

## 13. properties

**Что это:** исполняемые инварианты функции. Ключ — точное имя из
`contracts`, значение — непустой список строковых булевых выражений.

```json
{
  "properties": {
    "normalize_loads": [
      "all(0 <= load.uncertainty <= 1 for load in result)",
      "len(project.loads) > 0 implies len(result) > 0"
    ],
    "BoardDesignResult.to_summary": [
      "result.design_id == self.design_id"
    ]
  }
}
```

Нормативное подмножество выражений замкнуто:

- корневые имена: `result`, аргументы контракта и `self` для метода;
- литералы `str`, `int`, `float`, `bool`, `None`, коллекционные литералы;
- чтение атрибутов и элементов, сравнения, `in` / `not in`, булевы и
  арифметические операции;
- comprehensions/generator expressions с локально связанными именами;
- чистые builtins `abs`, `sum`, `len`, `all`, `any`, `range`, `min`, `max`,
  `str`; чистые строковые проверки `startswith`, `endswith`, `lower`, `upper`;
- одна верхнеуровневая форма `A implies B`, эквивалентная `not A or B`.

Выражение обязано возвращать `bool` и не должно выполнять import, assignment,
I/O, mutation, вызов проектной функции, доступ к clock/random/global state или
вычисление через undeclared helper. `properties` описывает наблюдаемое
отношение входов и результата, а не алгоритм реализации.

**Правила:**

- функция обязана существовать в `contracts`;
- пустой список запрещён: удали ключ, если properties нет;
- имена аргументов должны точно совпадать с контрактом;
- property должно быть истинно для всех допустимых входов; предусловие пиши
  через `implies`, а не скрывай внутри тестовой fixture;
- правило, требующее побочного эффекта, exception/transaction observation,
  внешнего состояния или интеграции, остаётся classified note;
- таблицы переходов, allow-lists и policy values остаются в `rules`.

---

## 14. determinism

**Что это:** явное требование повторяемости функции при одинаковых аргументах
и одинаковом допустимом состоянии `self`.

```json
{
  "determinism": {
    "normalize_loads": true,
    "BoardDesignResult.to_summary": true
  }
}
```

Ключ обязан существовать в `contracts`, значение обязано быть JSON boolean.
`true` запрещает зависимость результата от clock, random, uuid, secrets,
порядка hash-контейнеров и иного скрытого недетерминированного состояния.
Если порядок результата значим, закрепи его отдельной property или note класса
`[DETERMINISM_OR_ORDERING]`.

`false` означает, что недетерминизм является осознанной частью контракта, а не
«не проверено». Не добавляй записи для функций, по которым решение ещё не
принято. `determinism` не заменяет properties: повторяемый `return []` остаётся
детерминированной заглушкой.

---

## 15. Данные: замыкание, размещение, жизненный цикл

**Что это:** правило замыкания значений. Раздел 12 замыкает пространство *типов*;
этот раздел замыкает пространство *значений*. Оба обязательны: спека без
замкнутых значений допускает несколько корректных сборок и не может быть
собрана детерминированно.

Блоки данных эмитируются детерминированным генератором и в контекст модели не
подаются. Значения не участвуют в генерации кода: модель получает только
адрес и тип. Алгоритм не имеет права догадываться. Поэтому каждое состояние,
допущенное в финализированной спеке, формулируется как машинно-проверяемое
условие, а нарушение является ошибкой валидации, а не предупреждением.
Авторские semantic-gates могут требовать вопроса владельцу продукта до
финализации; их результат обязан быть материализован в спеке так, чтобы
валидатор отличал принятое решение от пропущенного вопроса.

При переходе от доменной семантики к детерминированной эмиссии различаются
четыре механизма. Смешивать их запрещено:

1. **derivation** — техническое следствие уже однозначно выводится из
   канонического объявления спеки; нового проектного решения нет;
2. **placement** — продуктовое значение обязано получить ровно один дом по
   процедуре 15.2;
3. **lowering** — одно и то же значение представляется в двух технических
   формах и требуется каноническое преобразование между ними;
4. **legacy recovery** — существующая реализация содержит решение, которое
   старая спека не сохранила; код служит только источником обнаружения
   semantic gap, но не источником нормы.

Отсутствие отдельной ячейки допустимо только для `derivation`: компилятор
обязан уметь доказать результат из уже объявленных данных и версии backend.
Во всех остальных случаях отсутствие решения является недоспецификацией, а
не разрешением эмиттеру выбрать наиболее правдоподобный вариант.

---

### 15.1 Границы данных спеки

Спека содержит **только значения времени сборки**. Значение принадлежит спеке
тогда и только тогда, когда оно известно до запуска приложения и не зависит от
действий пользователя.

**Правила:**

- Экземпляры доменных сущностей в спеке не хранятся. Площадь помещения, имя
  контрагента, номинал конкретного аппарата, дата замера — это runtime-данные;
  в спеке у них есть только поле в `models`.
- Иллюстративное значение запрещено. Пример в note (`например, 12.5`) при
  генерации превращается в дефолт или в literal внутри кода. Если значение
  нужно как дефолт — оно объявляется дефолтом в `config` или в типе поля; если
  не нужно — его не должно быть в спеке.
- Значение, порождаемое внешней системой (remote id, номер документа,
  выданный провайдером, токен), в спеку не попадает никогда, включая примеры
  формата.

#### 15.1.1 Замыкание доменной идентичности

До назначения `persistence.class` каждая runtime-модель обязана явно объявить
семантику идентичности. Это правило применяется **ко всем моделям с
отсутствующим `kind`**. Отсутствие решения не означает default: это
недоспецифицированная модель и BLOCK до генерации.

Объявление модели содержит обязательное поле:

```json
"Money": {
  "identity": "value",
  "fields": {
    "amount": "Decimal",
    "currency": "Currency"
  }
},
"Invoice": {
  "identity": "entity",
  "fields": {
    "id": "InvoiceId",
    "total": "Money"
  }
}
```

Закрытый реестр:

| `identity` | Значение |
| --- | --- |
| `value` | экземпляр определяется своими значениями; замена на равный экземпляр предметно незаметна |
| `entity` | экземпляр имеет непрерывную идентичность, сохраняемую через изменения состояния |

Поле `identity` отсутствует только у моделей с `kind`; для модели с
отсутствующим `kind` отсутствие, неизвестное значение или попытка объявить
`UNRESOLVED` делает спеку невалидной. `UNRESOLVED` существует только как
авторский исход до финализации спеки: писатель обязан запросить продуктовое
решение и не имеет права материализовать недоопределённость в валидной спеке.

Автор до валидации применяет два парных теста:

1. **Тест подстановки.** Если экземпляр заменить другим экземпляром с полностью
   равными значениями полей, должен ли продукт считать, что предметно ничего
   не изменилось? Если да — кандидат на `value`.
2. **Тест непрерывности.** Может ли экземпляр остаться тем же предметным
   объектом после изменения всех или большинства его атрибутов? Если да —
   кандидат на `entity`.

Если тесты не дают однозначного результата из продуктовых требований, это
semantic gap. Писатель обязан остановиться и запросить решение; техническая
форма хранения не может использоваться как ответ.

**Правила (нарушение = невалидная спека):**

- Запрещено выводить `identity: entity` из наличия таблицы, ORM, `id`, UUID,
  persistence или CRUD. Техническая форма хранения не определяет предметную
  идентичность.
- Запрещено добавлять `id` «на будущее» или потому, что у записей обычно есть
  идентификатор. Стабильная идентичность допустима только когда её требует
  продуктовая семантика либо внешний владелец данных.
- Запрещено считать составное значение entity только потому, что оно
  представлено отдельной моделью. `Money`, `Quantity`, `Dimensions`,
  `Address` и аналогичные типы могут иметь `identity: value`.
- Если понятие является лишь производным представлением другого факта
  (например, число упаковок как функция требуемого количества и размера
  упаковки), не создавай отдельную entity без требования продукта
  отслеживать такие экземпляры независимо.
- Для `identity: entity` писатель обязан определить, чем сохраняется
  идентичность экземпляра через изменения состояния.
- Для `identity: value` состояние полностью определяется значениями полей.
  Такой экземпляр не имеет самостоятельного mutable lifecycle. Если его нужно
  независимо адресовать, мутировать, синхронизировать или вести его историю,
  объявление `value` недействительно: семантика объявляется `entity` либо
  автор возвращается в состояние `UNRESOLVED` до финализации спеки.
- Решение об `identity` принимается **до** назначения `persistence.class`.
  `identity` отвечает на вопрос «что делает экземпляр именно этим
  экземпляром», а `persistence.class` — «как живут экземпляры». Оси различны,
  но совместимость между ними проверяется валидатором.

#### Совместимость `identity` и `persistence.class`

| `identity` | `persistence.class` | Допустимость |
| --- | --- | --- |
| `value` | отсутствует (`derived` по умолчанию) | да |
| `value` | отдельная самостоятельная persisted-запись с собственным идентификатором | нет |
| `value` | embedded/snapshot как поле entity или `issued`-документа | да |
| `entity` | `master` | да |
| `entity` | `derived` | да, если экземпляр выводим, но его идентичность определена доменом |
| `entity` | `issued` | да |
| `entity` | `mirrored` | да |
| `value` | `mirrored` | нет: внешний владелец задаёт непрерывную идентичность |

При `persistence.class = mirrored` модель обязана иметь `identity: entity`.
При `identity: value` компилятор не создаёт самостоятельное хранилище с
собственным идентификатором; значение может быть embedded, частью snapshot или
получаться как derived.

**Пример semantic gap:**

Требование «приложение считает коробки саморезов» недостаточно для объявления
`ScrewBox`.

- Если коробка означает только закупочное представление
  `ceil(required_quantity / pack_size)`, отдельная runtime-entity не нужна.
- Если продукт обязан различать конкретные физические коробки, их остаток,
  местоположение или историю, модель имеет `identity: entity` со стабильной
  идентичностью.
- Если требование не говорит, какой из двух смыслов нужен, писатель обязан
  остановиться и запросить решение до появления модели в валидной спеке.

---

### 15.2 Тотальная процедура размещения

Каждое значение спеки имеет **ровно один дом**. Дом определяется процедурой
ниже. Проверки упорядочены, выигрывает первое совпадение. Процедура тотальна:
значение, не разместившееся ни в один дом, — дефект спеки, а не повод для
свободной прозы.

| # | Проверка | Дом |
| --- | --- | --- |
| 0 | Это форма (набор полей, их типы, закрытый список вариантов), а не значение | `models` |
| 1 | Значением владеет внешняя система | не хранится; см. 15.5, класс `mirrored` |
| 2 | Значение вводит пользователь во время работы приложения | не хранится; см. 15.1 |
| 3 | Значение меняется при смене окружения или деплоя | `config` |
| 4 | Значение меняется по продуктовому, нормативному или коммерческому решению | `rules` |
| 5 | Значение — закрытая доменная таксономия | `models` с `kind: enum`, `catalog`, `mapping`, `vocabulary` |

**Различение 4 и 5 — операциональное, не тематическое.** Если добавление нового
значения требует изменения кода, это таксономия (`models`). Если существующий
код продолжает работать без изменений, это политика (`rules`). Форма данных
критерием не является: две таблицы одинаковой формы могут иметь разные дома.

**Соответствие над таксономией.** Перечисление — дом самой таксономии.
Соответствие, которое по члену таксономии выбирает значение, и подмножество её
членов, задающее категорию, генерируемый код читает как константу поставщика
данных (§15.3.1, §6.10); с проверкой, что таблица покрывает все члены, — как
`record_tuple` версии 2 со столбцом-перечислением. Запись `models` с
`kind: mapping`, `catalog` или `vocabulary` — справочник спеки, до кода она не
доходит.

**Различение 3 и 4:** `config` меняется без решения о продукте (порог нагрузки
на инфраструктуру, таймаут, путь). `rules` требует чьего-то решения и, как
правило, имеет дату вступления в силу.

---

### 15.3 Адресация и дереференсируемость

Note обращается к данным **только адресом**. Воспроизведение содержимого блока
данных внутри note запрещено (см. §2).

**Правила (нарушение = невалидная спека):**

- Каждая ссылка вида `= config.*`, `= models.*`, `= rules.*` — в note,
  в `properties` или в блоке данных — обязана резолвиться в существующий
  узел. Неразрешённая ссылка — ошибка валидации. Какие из этих форм законны в
  note, определяет редакция спеки (§15.3.1).
- Ссылка указывает на **наименьший узел, который потребитель использует
  целиком**. Ссылка на родителя при использовании одного листа запрещена:
  она расширяет affected-set при изменении соседних листьев. В редакции 3
  для `= models.*` такой узел — модель целиком: перечисление и схема
  потребляются как тип, адрес ниже модели невалиден.
- Каждый лист блока данных обязан быть достижим хотя бы одной ссылкой из
  `notes`, `properties` или другого блока данных. Недостижимый лист — мёртвые
  данные и ошибка спеки, а не безвредный остаток.
- Таблицу достижимости строит тот же resolver, что и таблицу происхождения
  типов (§12). Отдельные проектные списки известных ключей запрещены.

#### 15.3.1 Как значение доходит до кода

Модель не получает значений (§15.9), поэтому адрес в note сам по себе ничего не
доставляет. У значения, которое читает генерируемый код, ровно три пути; путь
выбирается по тому, что это за значение, и у значения один дом (§15.4).

| что это | дом значения | как note его называет | что видит модель |
|---|---|---|---|
| закрытый список вариантов: статусы, виды, коды | `models`, перечисление | `= models.ИмяПеречисления` | перечисление как тип |
| константа или таблица политики: пороги, имена, префиксы, закрытые наборы, таблицы правил | константа поставщика данных (§6.10) | `the imported X constant` | имя символа и его тип |
| настройка запуска, зависящая от окружения | `config`, через модуль настроек (§6.11) | поле объекта настроек | поле модели настроек и его тип |

**Политика, которую читает гейт фабрики** — четвёртый дом значения, не путь к
коду. Политику `rules`, которую не читает ни один модуль, может читать гейт
фабрики по её `kind`: гейт инвариантов кода — `model_policy` и
`transaction_policy`, проверка полезной нагрузки исключений —
`exception_policy`. Такая политика законна, только если её `kind` перечислен в
декларации фабрики `tools/gate_rules_reads.py` (`GATE_RULES_READS`: гейт,
функция, которая читает политику, и поля, которые она читает). Доказательство —
декларация, а не проза: фраза «её читает гейт» читателя не доказывает. Гейт
читает политику только через эту декларацию и не прочтёт `kind`, которого в
ней нет. Note такую политику не называет ни адресом, ни пересказом значений;
то, что политика требует от модуля, модуль пишет своей note как поведение
(§2), а гейт проверяет сгенерированный код. Но то, что гейт проверяет, генератор
знает, а не угадывает: декларация называет и модули, к которым гейт применяется
(`applies`), и фабрика кладёт каждую такую политику целиком в local spec модуля
(`gate_policies`), а в промпт — блоком «POLICIES ENFORCED BY FACTORY GATES ON
THIS MODULE». Модуль, к которому не применяется ни одна такая политика, не
получает ни поля, ни блока.
Workbench читает декларацию из того checkout фабрики, в который экспортирует,
и отклоняет namespace без читателя, `kind` которого в ней нет. Иначе устроена
`time_source_policy` (§6.8): её тоже проверяет гейт фабрики, но до кода она
доходит через IR `system_clock_backend` (ниже, «Что считается достижимостью
листа»), и декларация ей не нужна.

**Член перечисления** note называет его именем рядом с адресом перечисления:
`the EXPENSE_CREATE member of = models.AuditAction`. Имя — то, которое пишет
emitter моделей и которое получает генератор: имя из `member_names`, иначе
верхнее написание значения (`expense.create` → `EXPENSE_CREATE`, `pending` →
`PENDING`). Имя есть у каждого члена. Значение допустимо только как дополнение к
имени: `the EXPENSE_CREATE member (value expense.create) of = models.AuditAction`.
Член, названный одним значением, — нарушение: значение с точкой или дефисом не
является именем ни одного члена, генератор пишет только имена
(`AuditAction.EXPENSE_CREATE`), и валидатор отклоняет такую note
(`note_enum_member_by_value`).

**Когда адрес `= …` в note законен.** В редакции 3 (`standard_version: 3`) —
только `= models.*`: перечисление или схема модели, целиком. Таблица выше —
исчерпывающий список путей значения, и у каждого из них своя форма: перечисление
называется адресом, константа поставщика — `the imported X constant`,
настройка — полем объекта настроек. То, что выпускает детерминированный
backend, — например функция рецепта (§6.7), класс хранилища (§6.5), функции
(§6.6), репозиторий (§6.2, §6.3), функция построения записи (§6.13), — note
называет именем выпущенного
символа, и это имя становится импортом
(§7). Адрес IR backend-а к имени символа ничего не добавляет, а наименьшего
узла, который потребитель использует целиком, у IR нет: потребитель
использует символ. Поэтому в редакции 3 адрес `= rules.*` или `= config.*` в
note невалиден, есть такой узел или нет, а классов `[RULE_REFERENCE]` и
`[CONFIG_REFERENCE]` нет. Ребро от листа IR к модулю, который его понижает,
задают сам IR и `wiring.module` (ниже, «Что считается достижимостью листа»),
а не note.

В редакции 2 законны ещё:

- `= rules.<backend>.*` — узел IR зарегистрированного детерминированного
  backend-а (§6.0–§6.10), например рецепт канонического дайджеста;
- `= config.persistence.<имя>_table_name` и
  `= config.persistence.storage_schema_revision` — листы persistence-конфигурации.

Любой другой адрес `= rules.*` или `= config.*` помещает значение в локальную
спеку модуля, и построение промпта останавливается как нарушение шва §15.9. Адрес,
записанный без `=` — в обратных кавычках или словами, — не разыменовывается
вовсе: до модели не доходит ни значение, ни символ, и она вынуждена значение
сочинить. Обе формы невалидны для значения, которое читает генерируемый код.

**Что считается достижимостью листа (§15.3):** ссылка `= …` из note или
`properties` модуля; ссылка `= …` из другого блока данных, от которого есть путь
к модулю; принадлежность листа блоку с `wiring.module` (так достижимы константы
поставщика и IR backend-ов); для листа `config.persistence.<имя>_table_name` —
`table_name_ref` таблицы persistence backend-а, которую трогает репозиторий
модуля; для листов `config` — наличие модуля настроек (§6.11); для namespace
`rules`, `kind` которого перечислен в `tools/gate_rules_reads.py`, — гейт,
который его читает (выше). Namespace `rules` или `config`, который не достижим ни одним из этих
путей, — мёртвые данные: факт остаётся решением дизайна и в спецификацию не
кладётся, либо получает один из трёх путей.


---

### 15.4 Каноническая форма блоков данных

Блоки данных эмитируются алгоритмом, поэтому их представление обязано быть
каноническим: две сборки из одного входа дают побайтово одинаковый блок. Это
единственная часть проекта, воспроизводимая точно, и она служит опорой при
диагностике: расхождение между двумя сборками локализуется в генерации кода, а
не в данных.

**Правила:**

- Ключи объектов сериализуются в отсортированном порядке. Порядок ключей
  семантики не несёт.
- Значение фиксированной точности записывается строкой (`"21.00"`), не числом
  с плавающей точкой. Тип восстанавливается при эмиссии по объявленному типу
  поля.
- Каждая строка табличных данных имеет **стабильный идентификатор**,
  объявленный в самих данных. Позиция в массиве идентификатором не является:
  пересборка блока переставляет строки и разрывает ссылки на них из уже
  записанных runtime-данных.
- Вычисляемые значения в блоках запрещены: никаких выражений, шаблонов,
  подстановок и ссылок одного листа на другой. Производное значение
  вычисляется кодом, а не собирается склейкой блоков.
- Дублирование листа в двух домах запрещено. Совпадение значений в разных
  домах допустимо только как случайное; если значения обязаны совпадать, у них
  один дом и одна ссылка.

---

### 15.5 persistence: класс данных

**Что это:** объявление того, как живут экземпляры модели. Ключ — имя
объявленной модели, значение — объект с обязательным полем `class`.

```json
{
  "persistence": {
    "PriceCatalogItem": { "class": "master" },
    "Estimate":         { "class": "issued" },
    "EstimateLine":     { "class": "issued" },
    "RemoteInvoice":    { "class": "mirrored", "remote": "holded" }
  }
}
```

**Реестр классов закрыт:**

| `class` | Значение | Следствия эмиссии |
| --- | --- | --- |
| `master` | источник истины, мутабельный | обычная таблица, история по 15.6 |
| `derived` | производное, пересчитываемое | таблица не создаётся; хранение только как кэш с объявленным ключом инвалидации |
| `issued` | выпущенный документ, снапшот | append-only; `UPDATE` и `DELETE` запрещены; исправление вносится новой записью со ссылкой на исходную; модель эмитится immutable |
| `mirrored` | владелец — внешняя система | локально read-only; обязательны `remote_id` и `synced_at`; расхождение разрешается в пользу remote; поле `remote` обязательно |

**Правила (нарушение = невалидная спека):**

- Запись допустима только для модели с **отсутствующим `kind`**. `enum`,
  `discriminated_union`, `interface` не имеют персистируемых экземпляров;
  `catalog`, `mapping`, `vocabulary` — данные времени сборки, вне оси
  персистентности.
- Отсутствие записи означает `derived`. Перечислять все модели не требуется.
- `issued` обязан хранить значения, а не ссылки на `master` и `rules`.
  Нормализация выпущенного документа запрещена: изменение каталога или политики
  не должно изменять уже выпущенный документ. Это единственное место, где
  дублирование значения предписано, а не запрещено.
- Модель класса `mirrored` не участвует в расчётах: факт, которым владеет
  внешняя система, не выводится из локального состояния, а читается из
  подтверждённого ответа.
- Взаимодействие с внешней системой отделяется переводящим слоем
  (anti-corruption layer): DTO внешнего API не проникает в доменные модели.
  Состояние обмена — явная модель состояний, не булев флаг; повторяемый вызов
  снабжается idempotency key, выводимым из содержимого.

#### 15.5.1 Storage projection и замыкание кодека

Persistence не вводит вторую модель предметной области. Схема хранения является
детерминированной проекцией `models` плюс явно объявленных storage-решений.

**Выводимые ограничения не повторяются в persistence-данных.** Если ограничение
однозначно следует из поля модели и выбранного backend, эмиттер обязан вывести
его сам. В частности, nullable/non-nullable semantics не назначается повторно
при эмиссии: обязательность поля берётся из его объявления в `models`.
Backend-specific ограничения, являющиеся однозначным следствием модели и версии
backend, также принадлежат компилятору, а не проектной спеке.

Расхождение между доменной формой и выводимой storage-схемой является дефектом
компилятора/эмиттера. Оно не исправляется дополнительной note и не создаёт
новую проектную ячейку только ради проверки постфактум.

Для каждого персистируемого поля, чьё runtime-представление отличается от
представления хранения, преобразование обязано замыкаться парой:

```text
(domain type, storage representation)
    -> ровно один канонический codec backend-а
```

Storage representation и SQLite affinity — разные уровни. Версия backend-а
объявляет закрытый реестр representations (`text`, `integer`, `real`, `blob`,
а также закрытые codec-backed формы вроде `uuid`, `datetime`, `decimal`,
`enum`, `json`) и детерминированно lower-ит их в SQLite affinities `TEXT`,
`NUMERIC`, `INTEGER`, `REAL`, `BLOB`. `NULL` является storage class, не
affinity; nullable semantics берётся только из типа model field.

Реестр и допустимые пары не содержат проектных имён. Проект выбирает только из
разрешённых для domain type representations; если выбор единственный, он
выводится и не дублируется.

**Правила (нарушение = невалидная спека или DEFECT backend-а):**

- Допустимые storage representations образуют закрытый реестр конкретного
  deterministic backend-а. Свободная строка, содержащая выражение
  encode/decode, SQL или фрагмент кода, запрещена.
- Если для одного domain type backend допускает несколько storage
  representations, проектная спека обязана явно выбрать одну из закрытого
  словаря. Если выбор единственный, он является `derivation` и в проекте не
  дублируется.
- Для каждой допустимой пары `(domain type, storage representation)` backend
  определяет ровно один канонический encode/decode codec. Проектный генератор
  не выбирает имя, алгоритм или формат кодека.
- Имена внутренних codec/helper-функций принадлежат backend-эмиттеру,
  детерминированы его версией и не являются проектными символами:
  они не добавляются в `contracts`, `module_functions` или notes.
- Ручной проектный кодек внутри детерминированно эмитируемого persistence-модуля
  запрещён. Неподдерживаемая пара типов является `DEFECT`, а не поводом
  сгенерировать `_parse_*`, `_row_to_*` или аналогичный helper по догадке.
- Codec выполняет только представительное преобразование. Продуктовая
  нормализация, default, fallback, фильтрация и изменение смысла значения не
  являются codec-операциями и обязаны иметь владельца в `models`, `rules`,
  `config`, properties или поведении функции.
- Два repository-модуля, хранящие одну и ту же пару domain/storage типов,
  не могут иметь разные форматы преобразования. Различие означает либо другую
  явно объявленную storage representation, либо дефект.

#### 15.5.2 Область codec coverage

Равенство codec машинно обеспечивается только для модулей, целиком принятых
deterministic persistence backend. LLM-module не получает это утверждение по
умолчанию и не компенсирует разрыв classified note.

Если LLM-module и deterministic module используют хотя бы одну общую пару
`(domain type, storage representation)`, валидатор выдаёт отдельную
неблокирующую диагностику `codec_coverage_gap`. Она перечисляет обе стороны и
каждую общую пару. Диагностика не блокирует сборку, но делает состояние
`codec_coverage=complete` ложным и обязана попасть в lineage/OTK evidence.
Пары вычисляются из validated v2 table projection, не из существующего или
сгенерированного Python-кода. При отсутствии общих пар gap не возникает.

---

### 15.6 Действие во времени

Значение, изменяемое по решению и влияющее на уже выпущенные документы, имеет
период действия. Перезапись такого значения уничтожает историю и делает
пересчёт прошлого документа невоспроизводимым.

**Правила:**

- Для `master`-модели, значения которой цитируются в `issued`, объявляется
  период действия (`valid_from`, `valid_to`), а изменение выполняется вставкой
  новой строки, а не `UPDATE`.
- Расчёт, порождающий `issued`, обязан фиксировать момент, на который выбраны
  значения. Момент хранится в документе.
- Политика в `rules`, имеющая дату вступления в силу, объявляет её явно; note
  ссылается на политику адресно и не воспроизводит дату.

---

### 15.7 Версионирование и миграция

Код регенерируется, данные — нет. Поэтому форма данных версионируется
независимо от кода.

**Правила:**

- `schema_version` — целое, обязательно на верхнем уровне `config`, `models` и
  `rules`.
- Совместимое изменение: добавление поля с дефолтом, добавление значения в
  `rules`, добавление строки в каталог. Версия не повышается.
- Несовместимое изменение: удаление или переименование обязательного поля,
  изменение типа, удаление значения из закрытой таксономии, изменение
  стабильного идентификатора строки. Требует повышения `schema_version`.
- Несовместимое изменение объявляет переход как последовательность обратимых
  фаз (expand/contract): добавить новое → писать в оба → перенести → читать из
  нового → удалить старое. Одношаговая миграция запрещена.
- Читатель обязан игнорировать неизвестные поля, а не отказывать. При
  сосуществовании двух генераций кода forward-совместимость обязательна
  наравне с backward.

#### 15.7.1 Legacy recovery потерянных решений

При миграции старой спеки анализ `notes` недостаточен: прежняя генерация могла
вкомпилировать значения, predicates, ordering, storage conventions или иные
решения непосредственно в код.

Существующий код и тесты разрешено использовать как **зонд обнаружения**:
наблюдаемое решение сравнивается с текущей спекой. Если нормативного владельца
нет, фиксируется semantic gap и миграция обязана вернуть решение в правильный
дом или явно удалить его как случайную деталь реализации.

**Правила:**

- Existing code не является источником истины для новой спеки и не переносится
  автоматически в `rules`, `config`, `models` или persistence-данные.
- Найденный literal/predicate/ordering/convention без владельца в спеке является
  кандидатом на потерянное решение, а не доказательством его нормативности.
- Продуктовое значение, подтверждённое владельцем решения, размещается обычной
  процедурой 15.2; для него не создаётся специальный legacy-дом.
- Реализационная деталь, полностью выводимая из новой модели/backend, относится
  к `derivation` и в спеку не переносится.
- Миграция считается неполной, пока probe обнаруживает семантически значимые
  решения, которые новая спека не может ни вывести, ни адресовать.

---

### 15.8 Числовая точность

- Денежные и расчётные величины, требующие точности, представляются
  фиксированной точкой. `float` для них запрещён. Тип связывается полной
  import-строкой (§12, п. 3).
- Политика округления (шаг, направление, уровень применения — строка или итог)
  объявляется в `rules` и адресуется note. Округление, не описанное политикой,
  является недоспецифицированным поведением.
- Распределение суммы по позициям объявляет судьбу остатка от округления.
  Сумма частей обязана равняться целому; правило закрепляется в
  `properties`.

---

### 15.9 Контракт шва: данные и код

Блоки данных и код модулей порождаются двумя независимыми генераторами,
пишущими в один проект. Шов между ними описывается явно, иначе сборка
недетерминирована по составу файлов.

**Правила (нарушение = невалидная спека или дефект сборки):**

- **Эксклюзивное владение файлом.** Каждый файл проекта порождается ровно
  одним генератором. Файл, эмитируемый генератором данных, не редактируется
  моделью ни целиком, ни частично. Смешанное владение внутри файла запрещено.
- **Модель не видит значений.** В контекст модуля подаётся сигнатура доступа —
  имя модуля-носителя, имя символа и его тип, — но не значение. Блок данных
  является обычным provider-модулем; доступ к нему объявляется ребром
  `module_internal` наравне с любой другой зависимостью (§7). Закрытая форма
  provider-модуля — §6.10, модуля настроек запуска — §6.11; какой путь
  принадлежит какому значению — §15.3.1.
- **Literal-check.** Значение, объявленное в блоке данных, не должно
  встречаться литералом в коде модуля-потребителя. При эмиссии мимо модели это
  инвариант по построению; проверка сохраняется как ассерт сборки и ловит
  протечку значения через notes.
- **Соответствие значений форме** проверяется валидатором спеки до эмиссии, а
  не эмиттером: значение, не соответствующее объявленному типу поля или
  выходящее за закрытый список, — дефект спеки.
- **Одно объявление для выводимой схемы.** Ограничения storage-схемы,
  однозначно следующие из `models` и версии deterministic backend-а, не
  объявляются повторно при эмиссии. Доменная модель и storage-проекция
  порождаются из одного канонического объявления; расхождение между ними
  невозможно по построению и является дефектом эмиттера, а не вторым
  проектным решением.
- **Fail-closed на обеих сторонах.** Неразмещённое значение останавливает
  сборку. Подстановка значения в контекст модели «на всякий случай»
  запрещена: она молча восстанавливает старое поведение и обесценивает шов.

---

### 15.10 Протокол отказа генератора данных

Генератор различает два исхода, и смешивать их запрещено.

| Исход | Условие | Действие |
| --- | --- | --- |
| `NOT_APPLICABLE` | процедура 15.2 отработала и не нашла ни одного размещаемого значения | генератор не эмитит файлов, сборка продолжается |
| `DEFECT` | процедура отработала и обнаружила нарушение | сборка останавливается |

`NOT_APPLICABLE` допустим только как результат выполненной процедуры.
Пропуск процедуры, отсутствие секций данных или ошибка чтения спеки —
`DEFECT`, а не «нечего размещать».

**Неоднозначность не разрешается статистикой.** Эмиттер, мигратор и probe не
имеют права выбирать вариант по частоте его употребления в существующем коде.
Большинство, наиболее свежая реализация и повторяемость конвенции не обладают
нормативной силой. Если несколько наблюдаемых реализаций расходятся, а стандарт
или спека не задают единственный результат, это `DEFECT` класса
`convention_mismatch` / semantic gap. Решение принимает владелец продукта либо
новая явная норма стандарта; алгоритм не голосует.

**Классы дефектов различаются в диагностике:**

- значение не разместилось ни в один дом (15.2) — недоспецифицированное
  значение;
- ссылка не резолвится (15.3) — висящий адрес;
- лист недостижим ссылкой (15.3) — мёртвые данные; диагностика обязана
  различать потерянную note и лишний лист, поскольку исправления
  противоположны;
- значение не соответствует объявленной форме (15.9) — рассогласование
  формы и значения;
- нарушена каноническая форма (15.4) — невоспроизводимый блок.
- отсутствует или неоднозначен codec для пары domain/storage типов (15.5.1) —
  незамкнутый lowering;
- несколько legacy-реализаций расходятся без нормативного владельца (15.7.1,
  15.10) — `convention_mismatch`, а не основание выбрать большинство.

---

### 15.11 Нормативный NOT-list данных

Следующее в язык данных не входит; обход через notes или нестандартные ключи
делает спеку невалидной:

- runtime-экземпляры и иллюстративные значения в любом блоке
- runtime-модель с отсутствующим или недопустимым `identity`; `UNRESOLVED`
  не является значением DSL и не может появляться в финализированной спеке
- угадывание `identity` по форме хранения, наличию `id`, CRUD или ORM
- inline-данные в notes: таблицы, пороги, allow-list, alias-словари, пути,
  ставки, коэффициенты
- вычисляемые значения, шаблоны и внутриблочные ссылки
- позиционная идентификация строк табличных данных
- `float` для величин фиксированной точности
- нормализация `issued`-документов ссылками на изменяемые источники
- одношаговая несовместимая миграция
- ручные encode/decode codec-фрагменты и свободные storage-конвертеры внутри
  deterministic persistence emission
- compiler-generated codec/helper symbols, материализованные как проектные
  `contracts`, `module_functions` или notes
- перенос наблюдаемой legacy-конвенции в новую спеку только потому, что она
  встречается чаще остальных
- расширение или отказ от расширения backend IR по частоте случая в текущем
  корпусе; критерий — замкнутость относительно уже разрешённых форм
- строковый микро-синтаксис и вложенный `ref` внутри backend IR
- последовательность операций как значение спеки
- перенос `irregular_ownership` за пределы router registry
- проектные имена как элементы реестра конструкций backend-а
- подача значений в контекст генерации кода
- смешанное владение файлом между генератором данных и моделью
- `NOT_APPLICABLE` как результат невыполненной процедуры размещения
- секции данных, не предусмотренные этим стандартом

---

## Чек-лист перед запуском сборки

0. **Запусти валидатор:** `python validate_spec.py global_spec.json` — он проверит всё из этого списка автоматически.

1. **Каждая функция в contracts?** Проверь что нет функций без сигнатуры.

2. **Каждая функция в module_functions?** Проверь что ничего не потерялось.

3. **Notes с префиксами и классами?** Каждая новая note начинается с `"function_name: [NOTE_CLASS]"` или `"ClassName.method_name: [NOTE_CLASS]"`.

4. **Нет неоднозначных имён?** `__init__`, `to_dict`, `close` — всегда с классом: `"Database.__init__:"`.

5. **Стыки вызовов описаны?** Несовпадение форм аргументов зафиксировано
   classified note у caller; секции `adapters` в спеке нет.

6. **Импортная поверхность точная?** `imports.internal` содержит полный
   публичный API provider-ов, а каждый `module_internal` — только прямые
   runtime-импорты конкретного consumer-а; нет переноса всего provider API или
   всего реестра `models`.

7. **config/models/rules разведены?** Runtime knobs лежат в `config`, domain schemas/catalogs в `models`, policy tables в `rules`; inline-данные не остаются в notes.

8. **models описаны?** Все dataclass'ы с полями и типами.

9. **module_order корректный?** Зависимости идут раньше зависимых. `models` всегда первый; `rules`/`config` доступны до модулей, которые на них ссылаются.

10. **Каждая note имеет точный адрес?** Разрешены только `function_name:`,
    `ClassName.method_name:` и `module_name:`; ноты без префикса и эвристическая
    маршрутизация запрещены.

11. **module_paths заполнены?** Если проект не плоский — укажи пути для каждого модуля.

12. **Типы замкнуты?** Каждое имя в type position — builtin, объявленная модель или символ, связанный полной import-строкой; коллизий происхождения нет (раздел 12).

13. **Порты полны?** Каждый экспортируемый `kind: interface` имеет полные method contracts; у каждого `discriminated_union` — discriminator, закрытые variants и `Literal`-теги.

13a. **Реализации портов приземлены?** Каждый interface-typed dependency имеет
     `implementation_obligations`; у `local` concrete contracts полностью и
     сигнатурно покрывают port, а модуль-владелец имеет зарегистрированный
     deterministic backend; `external` не маскирует локальную заглушку.

14. **Инварианты приземлены?** Каждый State 2 invariant имеет одного
владельца и первичное представление в `rules`, classified note или
`properties.<function>`; подходящие чистые функции отмечены в `determinism`.

15. **Доменная идентичность замкнута?** Каждая модель без `kind` явно имеет
    `identity: value|entity`; отсутствие поля — BLOCK. `UNRESOLVED` отсутствует
    в финальной спеке; `id`/CRUD/persistence не использованы как замена
    продуктового решения; совместимость `identity` × `persistence` валидна.

16. **Каждое значение размещено процедурой 15.2?** Нет значений, оставшихся в
    notes прозой; нет значений без дома.

17. **Все ссылки резолвятся, все листья достижимы?** Нет мёртвых данных и нет
    висящих адресов.

18. **Блоки канонизированы?** Сортированные ключи, строковая фиксированная
    точка, стабильные идентификаторы строк, отсутствие вычисляемых значений.

19. **Классы персистентности объявлены?** Каждая персистируемая модель имеет
    запись в `persistence`; `issued` хранит снапшот значений; `mirrored` имеет
    `remote_id`, `synced_at` и переводящий слой.

19a. **Persistence IR нормативен?** Если присутствует `persistence_backend`,
     это версия 2 или 3; v1 отсутствует. Aggregate покрыт root/one/many без
     списка шагов, а `codec_coverage_gap` перечисляет разрывы покрытия. В
     версии 3 каждый repository row называет `transaction`, владеющий
     репозиторий объявляет `begin`/`commit`/`rollback` в contracts, а `lock`
     не несёт `table`/`filter`.

20. **Историчность обеспечена?** Значения, цитируемые в `issued`, имеют период
    действия; документ фиксирует момент расчёта.

21. **Версия стандарта проставлена?** `standard_version` равен поддерживаемой
    редакции и перенесён в normalized spec и lineage.

22. **Backend refs листовые?** Нет вложенных ref, объектов внутри ref,
    строкового микро-синтаксиса и неизвестных ref-полей.

21. **Версии и переход объявлены?** `schema_version` присутствует в трёх
    блоках; несовместимое изменение сопровождается фазами expand/contract.

22. **Шов описан?** Каждый эмитируемый файл имеет ровно одного владельца;
    потребители данных объявлены рёбрами `module_internal`; в контекст модели
    не подаётся ни одно значение.

23. **Отказ различим?** `NOT_APPLICABLE` возможен только после выполненной
    процедуры размещения; каждый класс дефекта диагностируется отдельно.

24. **Lowering замкнут?** Для каждой persistence storage projection либо
    доказан единственный вывод из модели/backend, либо выбран допустимый
    storage representation; для каждой domain/storage пары существует ровно
    один backend codec, и проект не содержит ручных codec-helper'ов.

25. **Legacy recovery завершён?** При миграции старой спеки probe существующего
    кода не оставляет значимых literals/predicates/conventions без нормативного
    владельца; расхождения не разрешались голосованием большинством.

---

## Пример минимальной спеки для нового проекта

```json
{
  "standard_version": 2,
  "contracts": {
    "fetch_data": "(url: str) -> dict",
    "transform": "(data: dict) -> list[Item]",
    "save": "(items: list[Item], path: str) -> None"
  },
  "notes": [
    "fetch_data: [BEHAVIOR] MUST call requests.get with the timeout given by the imported FETCH_TIMEOUT_SECONDS constant",
    "fetch_data: [VALIDATION_ERROR] MUST raise on non-200 HTTP status",
    "fetch_data: [RETURN_SHAPE] MUST return response.json()",
    "transform: [BEHAVIOR] MUST filter items where status is active",
    "transform: [DETERMINISM_OR_ORDERING] MUST sort by created_at descending",
    "save: [BEHAVIOR] MUST write JSON indented by the imported JSON_INDENT constant and escape non-ASCII characters exactly when the imported JSON_ENSURE_ASCII constant is true"
  ],
  "config": {
    "role": "data",
    "schema_version": 1
  },
  "models": {
    "role": "data",
    "schema_version": 1,
    "Item": {
      "identity": "value",
      "fields": {
        "id": "str",
        "name": "str",
        "status": "str",
        "created_at": "str"
      }
    }
  },
  "rules": {
    "role": "data",
    "schema_version": 1,
    "data_provider_backend": {
      "kind": "data_provider_backend",
      "schema_version": 1,
      "backend": {"emitter": "python_constant_data_v1"},
      "wiring": {"module": "data_provider", "models_module": "models"},
      "constants": {
        "FETCH_TIMEOUT_SECONDS": {"value_type": "positive_integer", "value": 30},
        "JSON_INDENT": {"value_type": "positive_integer", "value": 2},
        "JSON_ENSURE_ASCII": {"value_type": "boolean", "value": false}
      }
    }
  },
  "persistence": {},
  "properties": {
    "transform": [
      "all(item.status == 'active' for item in result)"
    ]
  },
  "determinism": {
    "transform": true
  },
  "imports": {
    "stdlib": ["json"],
    "third_party": ["import requests"],
    "internal": {
      "models": ["Item"],
      "data_provider": ["FETCH_TIMEOUT_SECONDS", "JSON_ENSURE_ASCII", "JSON_INDENT"],
      "fetcher": ["fetch_data"],
      "transformer": ["transform"]
    },
    "module_internal": {
      "fetcher": {
        "data_provider": ["FETCH_TIMEOUT_SECONDS"]
      },
      "transformer": {
        "models": ["Item"]
      },
      "saver": {
        "models": ["Item"],
        "data_provider": ["JSON_ENSURE_ASCII", "JSON_INDENT"]
      }
    }
  },
  "module_functions": {
    "models": ["Item"],
    "data_provider": ["FETCH_TIMEOUT_SECONDS", "JSON_INDENT", "JSON_ENSURE_ASCII"],
    "fetcher": ["fetch_data"],
    "transformer": ["transform"],
    "saver": ["save"]
  },
  "module_order": ["models", "data_provider", "fetcher", "transformer", "saver"],
  "module_paths": {},
  "default_module": "main"
}
```

**Примечания к примеру:**
- значения `30`, `2` и `false` живут только в константах поставщика данных (§6.10): в сигнатуре
  контракта и в notes их нет, потребители объявляют ребро `module_internal` и называют импортируемый
  символ; адресов `= config.*` и `= rules.*` в notes нет (§15.3.1)
- `module_paths` — пустой означает плоскую структуру (все файлы в корне)
- `default_module` — `"main"` вместо `"app"`, потому что точка входа в этом проекте называется `main.py`

# ARS 0.0.3

**Asynchronous Resilient Scripting**

Версия: `0.0.3`

Статус: `Pre-alpha language design draft`

Совместимость: частичная совместимость с `0.0.2`

Расширение файлов: `.ars`

Рекомендуемое имя CLI: `ars`

---

# 1. Назначение версии

ARS `0.0.3` превращает язык из набора удобных сетевых примитивов и коллекций в специализированную систему описания инфраструктурных проверок.

Версии `0.0.1` и `0.0.2` доказали две идеи:

1. Контролируемая конкурентность и `WARN` уменьшают количество служебного кода.

2. Коллекции, `CheckResult` и `audit` позволяют не писать вручную сводки, таблицы и exit codes.

Однако в `0.0.2` пользователь всё ещё вручную связывает:

- конфигурацию сервиса;

- ICMP-проверку;

- TCP-проверки;

- HTTP health-check;

- правила вычисления итогового состояния;

- критичность;

- обработку необязательных проверок.

ARS `0.0.3` вводит декларативные типизированные ресурсы:

```ars

service

tcp

http

ping

systemd

disk

log

```

Каждый ресурс:

- знает, как себя проверить;

- валидирует конфигурацию до запуска;

- формирует стандартный `CheckResult`;

- участвует в общей политике аудита;

- сохраняет внутренние результаты;

- выполняется с контролируемой конкурентностью;

- не скрывает частичные отказы.

Главная цель версии:

> Пользователь описывает инфраструктуру и правила её здоровья, а не вручную реализует механизм каждого аудита.

---

# 2. Эволюция языка

Одна и та же задача — аудит production-инфраструктуры:

| Версия  |           Строки | Основная модель                                            |
| ------- | ---------------: | ---------------------------------------------------------- |
| `0.0.1` |              803 | Низкоуровневые функции, циклы и ручной отчёт               |
| `0.0.2` |              441 | `ops`, коллекции, `CheckResult`, `audit`                   |
| `0.0.3` | ожидаемо 120–180 | Декларативные ресурсы и автоматическая композиция проверок |

Сокращение кода не является самостоятельной целью.

Цель — убрать код, который:

- одинаков во всех аудитах;

- не описывает предметную область;

- легко реализовать неправильно;

- должен иметь единое поведение во всём языке.

ARS не пытается сокращать очевидную конфигурацию. Пользователь всё ещё должен явно видеть:

- какие сервисы проверяются;

- какие порты обязательны;

- какие таймауты применяются;

- что считается критической ошибкой;

- какие проверки являются необязательными.

---

# 3. Философия ARS 0.0.3

## 3.1 Отказ является данными

Сетевой таймаут, закрытый порт или отсутствующий файл не обязаны немедленно завершать скрипт.

Операционный сбой представляется как структурированный `WARN`.

```ars

response: url.fetch(.json) except:
		log.warn(warn)
		continue

```

Но продолжение выполнения не означает сокрытие ошибки.

Каждый необработанный `WARN`:

- сохраняется в контексте выполнения;

- может попасть в `AuditReport`;

- влияет на итоговый статус;

- влияет на exit code;

- содержит исходную причину.

Основной принцип:

> Скрипт может продолжить выполнение после ожидаемого отказа, но не имеет права притвориться, что отказа не было.

---

## 3.2 Конкурентность является безопасной по умолчанию

I/O-операции могут выполняться конкурентно без ручного `async` и `await`.

```ars

func inspect(hosts) for host in hosts, .limit: 16:
		collect host.ping()

```

Однако конкурентность всегда:

- ограничена;

- принадлежит родительской области;

- отменяется вместе с родителем;

- сохраняет детерминированный порядок результатов по умолчанию;

- не создаёт неограниченное количество задач.

ARS не использует принцип:

```text

один элемент = один неконтролируемый поток

```

Вместо этого рантайм использует очередь работ и ограниченный пул исполнителей.

---

## 3.3 Декларативность не должна превращаться в скрытую магию

Пользователь может написать:

```ars

service 'Public API' {
		.host: 'api.example.com',
		.critical,

		ports [443]

		http '/health' {
				.expect: 200
		}
}

```

Но поведение этой конструкции должно быть формально определено.

Не допускается, чтобы рантайм:

- сам угадывал неизвестные порты;

- автоматически выполнял опасные команды;

- незаметно изменял таймауты;

- скрывал внутренние ошибки;

- подменял DNS или протокол;

- считал ICMP обязательным без явного правила.

Декларативная конструкция является сокращённой записью известного алгоритма, а не разрешением рантайму «сделать как-нибудь правильно».

---

## 3.4 Конфигурация должна быть исполняемой и проверяемой

Ресурс ARS — не пассивный YAML-объект.

Он имеет:

- тип;

- обязательные поля;

- ограничения;

- алгоритм проверки;

- правила агрегации результатов;

- стандартное представление;

- статус;

- критичность;

- метаданные выполнения.

```ars

database: tcp 'PostgreSQL' {
		.host: 'db.internal.example',
		.port: 5432,
		.critical
}

```

До запуска рантайм может определить:

- является ли `5432` корректным портом;

- присутствует ли `host`;

- допустим ли указанный таймаут;

- не передан ли HTTP-флаг TCP-ресурсу;

- не повторяется ли имя ресурса в одной области.

---

## 3.5 Опасные действия требуют явного намерения

ARS ориентирован прежде всего на диагностику, чтение и аудит.

Операции, изменяющие систему, должны быть заметны в коде.

```ars

path.remove(.confirm)

con.shell(command, .unsafe)

service.restart(.confirm)

```

Ни один декларативный `audit` не должен:

- перезапускать службы;

- удалять файлы;

- изменять firewall;

- выполнять деплой;

- модифицировать конфигурацию;

если это не указано отдельной явной операцией.

---

# 4. Фазы выполнения программы

ARS `0.0.3` определяет четыре основные фазы.

## 4.1 Parse

Парсер строит синтаксическое дерево.

На этой фазе проверяются:

- корректность синтаксиса;

- закрытие блоков;

- структура литералов;

- допустимость ключевых слов;

- корректность объявления констант.

Пример ошибки:

```text

ParseError: expected resource block after `service`

```

---

## 4.2 Validate

Валидатор проверяет смысл программы до выполнения I/O.

Для ресурса:

```ars

tcp 'Database' {
		.host: 'db.example.com',
		.port: 70000
}

```

возвращается:

```text

ValidationError:

TCP port must be between 1 and 65535

```

На фазе валидации не выполняются:

- DNS-запросы;

- HTTP-запросы;

- shell-команды;

- чтение произвольных файлов.

---

## 4.3 Plan

Рантайм строит план выполнения.

План содержит:

- ресурсы;

- зависимости;

- группы конкурентности;

- лимиты;

- таймауты;

- обязательность проверок;

- правила отмены;

- порядок публикации результатов.

Пример логического плана:

```text

Production infrastructure

├── services [limit=16]

│ ├── Public API

│ │ ├── ping [optional]

│ │ ├── tcp:443 [required]

│ │ └── http:/health [required]

│ └── Authentication

├── databases [limit=8]

├── systemd [limit=8]

├── disks [limit=4]

└── nginx log

```

План может быть просмотрен без запуска:

```bash

ars  plan  production_audit.ars

```

---

## 4.4 Execute

На фазе исполнения:

1. создаются области конкурентности;

2. задачи помещаются в ограниченные очереди;

3. выполняются сетевые и системные операции;

4. создаются `WARN`;

5. формируются `CheckResult`;

6. вычисляются статусы ресурсов;

7. строится `AuditReport`;

8. выполняется вывод и запись файлов;

9. возвращается exit code.

---

# 5. Система типов ресурсов

## 5.1 Общий тип `Resource`

Все декларативные проверки реализуют общий интерфейс:

```text

Resource {

		id

		name

		kind

		target

		critical

		enabled

		tags

		timeout

		retry

		dependencies

		policy

}

```

Каждый ресурс предоставляет операцию:

```ars

result: resource.check()

```

Возвращаемое значение:

```text

CheckResult

```

Список ресурсов также поддерживает:

```ars

results: resources.check(.limit: 16)

```

---

## 5.2 Идентификатор ресурса

Имя ресурса предназначено для людей:

```ars

service 'Public API' {

		...

}

```

Внутренний `id` генерируется автоматически:

```text

service.public_api

```

Явный идентификатор:

```ars

service 'Public API' {

		.id: 'api.public',

		...

}

```

Идентификатор должен быть уникальным внутри одного аудита.

---

## 5.3 Общие параметры ресурсов

```ars

service 'Public API' {

		.host: 'api.example.com',

		.critical,

		.enabled: true,

		.timeout: 3s,

		.tags: ['production', 'external']

}

```

Семантика:

- `.critical` — отказ ресурса считается критическим;

- `.enabled: false` — ресурс пропускается;

- `.timeout` — общий таймаут, если вложенная проверка не задала свой;

- `.tags` — произвольные метки для фильтрации и отчётов.

---

# 6. Ресурс `service`

`service` объединяет несколько проверок одного логического сервиса.

```ars

service 'Public API' {

		.host: 'api.example.com',

		.critical,



		ping {

				.optional,

				.timeout: 1s

		}



		ports [443] {

				.timeout: 750ms

		}



		http '/health' {

				.expect: 200,

				.timeout: 3s

		}

}

```

## 6.1 Внутренняя модель

`service` содержит дочерние проверки:

```text

ServiceResource {

		host

		checks[]

		aggregation_policy

}

```

Каждая дочерняя проверка создаёт собственный `CheckResult`.

После этого `service` создаёт агрегированный результат.

```text

ServiceCheckResult {

		name

		target

		status

		critical

		children[]

		message

		duration

}

```

---

## 6.2 Алгоритм проверки сервиса

Базовый алгоритм:

1. Проверить конфигурацию.

2. Создать дочерние задачи.

3. Запустить независимые проверки конкурентно.

4. Дождаться обязательных проверок.

5. Отменить оставшиеся проверки при критическом раннем отказе только при `.fail_fast`.

6. Собрать дочерние результаты.

7. Вычислить итоговый статус.

8. Создать агрегированный `CheckResult`.

Псевдокод:

```text

children = execute_checks_with_limit(service.checks)



if required child is down:
		service.status = down

elif required child is unknown:
		service.status = unknown

elif optional child is down or degraded:
		service.status = degraded

elif every enabled child is healthy:
		service.status = healthy

else:
		service.status = warning

```

---

## 6.3 Обязательные и необязательные проверки

По умолчанию дочерняя проверка обязательна.

```ars

ports [443]

```

Необязательная проверка:

```ars

ping {

		.optional

}

```

Если необязательный ICMP не работает, но HTTP и TCP доступны:

```text

service.status = degraded

```

Если обязательный порт закрыт:

```text

service.status = down

```

---

## 6.4 Политика агрегации

Стандартная политика:

```ars

service 'Public API' {

		.policy: .strict

}

```

Встроенные политики:

```text

.strict

.lenient

.any

.all

```

### `.strict`

Любая обязательная проверка `down` делает сервис `down`.

### `.lenient`

`down` одной проверки может дать `degraded`, если основная health-check прошла.

### `.any`

Сервис считается доступным, если успешна хотя бы одна обязательная проверка.

### `.all`

Все включённые проверки должны быть `healthy`.

Пользовательская политика:

```ars

service 'Public API' {

		.status:

				'down' when .children.any(

						.required and .status = 'down'

				)



				'degraded' when .children.any(

						.optional and .status != 'healthy'

				)



				'healthy' otherwise

	}

```

Пользовательские политики не должны выполнять I/O. Они работают только с уже собранными результатами.

---

# 7. Ресурс `tcp`

```ars

tcp 'PostgreSQL' {

		.host: 'db.internal.example',

		.port: 5432,

		.timeout: 1s,

		.critical

}

```

## 7.1 Алгоритм

1. Разрешить DNS, если передан hostname.

2. Создать TCP socket.

3. Установить deadline.

4. Выполнить connect.

5. Закрыть socket.

6. Вернуть результат.

Статусы:

```text

healthy — соединение установлено

down — connection refused

unknown — DNS, timeout, route или локальная системная ошибка

```

`connection refused` означает, что узел доступен, но порт закрыт. Это `down`, а не `WARN.Timeout`.

Операционный объект ошибки всё равно сохраняется в `result.error`.

---

## 7.2 Несколько портов

```ars

ports [22, 80, 443] {

		.timeout: 500ms,

		.limit: 8

}

```

Результатом является список дочерних `CheckResult`.

Порядок результатов соответствует порядку портов.

---

# 8. Ресурс `http`

```ars

http '/health' {

		.expect: 200,

		.timeout: 3s

}

```

Внутри `service` относительный URL объединяется с host.

По умолчанию:

```text

scheme = https, если обязательный порт содержит 443

scheme = http в остальных случаях

```

Однако неявное определение схемы должно быть видно в плане выполнения.

Рекомендуется явно указывать схему для неоднозначных случаев:

```ars

http 'https://api.example.com/health' {

		.expect: 200

}

```

## 8.1 Условия успеха

```ars

http '/health' {

		.expect: 200

}

```

Несколько допустимых статусов:

```ars

http '/health' {

		.expect: [200, 204]

}

```

Диапазон:

```ars

http '/health' {

		.expect: 200..299

}

```

Проверка JSON:

```ars

http '/health' {

		.expect: 200,

		.json: {

				.status = 'ok',

				.database = 'connected'

		}

}

```

Проверка времени ответа:

```ars

http '/health' {

		.expect: 200,

		.warning: .duration > 500ms,

		.down: .duration > 3s

}

```

---

## 8.2 HTTP-коды и ошибки

HTTP `404`, `500` и `503` являются корректно полученными HTTP-ответами.

Они не превращаются автоматически в `WARN`.

Их статус определяется через `.expect`.

Операционные ошибки:

- DNS failure;

- TCP timeout;

- TLS failure;

- invalid response;

- local socket error;

представляются через `WARN`.

---

# 9. Ресурс `ping`

```ars

ping {

		.timeout: 1s,

		.count: 3,

		.optional

}

```

`ping` использует ICMP, если это разрешено платформой.

Если ICMP недоступен из-за прав, рантайм возвращает:

```text

WARN.PermissionDenied

```

ARS не должен незаметно заменять ICMP на TCP.

Явный fallback:

```ars

ping {

		.timeout: 1s,

		.fallback: tcp(443)

}

```

---

# 10. Ресурс `systemd`

```ars

systemd 'Nginx' {

		.unit: 'nginx',

		.expect: 'active',

		.critical

}

```

## 10.1 Алгоритм

Предпочтительный backend:

1. D-Bus API systemd.

2. Если D-Bus недоступен и разрешён fallback — `systemctl`.

3. Получить `LoadState`, `ActiveState`, `SubState`.

4. Сопоставить состояние с `.expect`.

Fallback должен быть отражён в метаданных:

```text

result.data.backend = "systemctl"

```

ARS не должен всегда запускать shell-команду, если доступен структурированный системный API.

---

# 11. Ресурс `disk`

```ars

disk 'Root filesystem' {

		.path: '/',

		.warning: 80%,

		.critical: 92%

}

```

Вводится литерал процентов:

```ars

80%

92.5%

```

## 11.1 Алгоритм

1. Определить файловую систему пути.

2. Получить общее, занятое и свободное пространство через системный API.

3. Вычислить процент использования.

4. Сравнить с порогами.

```text

usage < warning -> healthy

usage >= warning -> warning

usage >= critical -> down

```

Порог `.critical` не означает критичность ресурса для аудита.

Критичность ресурса задаётся отдельно:

```ars

disk 'Root filesystem' {

		.path: '/',

		.warning: 80%,

		.down: 92%,

		.critical

}

```

Чтобы избежать двусмысленности, в финальном синтаксисе рекомендуется использовать `.down` для порога и `.critical` как флаг ресурса.

---

# 12. Ресурс `log`

```ars

log 'Nginx access log' {

		.file: '/var/log/nginx/access.log',

		.format: .nginx_combined,

		.tail: 250,



		.warning: .http_5xx >= 1,

		.down: .http_5xx >= 25,

		.samples: 10

}

```

## 12.1 Форматы

Встроенные форматы:

```text

.nginx_combined

.nginx_json

.apache_combined

.jsonl

.syslog

.raw

```

Пользовательский формат:

```ars

log 'Application log' {

		.file: '/srv/app/app.log',



		.parse: {

				'timestamp': .date,

				'level': word[.enum(

				'INFO',

				'WARN',

				'ERROR'

		)],

		'ip': line[.ip] ?? null

		}

}

```

---

## 12.2 Потоковая обработка

Лог не должен полностью загружаться в память без необходимости.

Алгоритм:

1. Открыть файл.

2. Получить последние `N` строк или поток.

3. Разбирать строки по одной.

4. Обновлять агрегаты.

5. Сохранять ограниченное количество примеров.

6. Закрыть файл.

Стандартные агрегаты:

```text

.lines

.unique_ips

.http_2xx

.http_3xx

.http_4xx

.http_5xx

.errors

.warnings

```

---

# 13. Коллекции ресурсов

Список декларативных ресурсов является `ResourceCollection`.

```ars

#databases: [

		tcp 'PostgreSQL' {

				.host: 'db.internal.example',

				.port: 5432,

				.critical

		},



		tcp 'Redis' {

				.host: 'cache.internal.example',

				.port: 6379

		}

]

```

Доступные операции:

```ars

results: databases.check(.limit: 8)



critical: databases.where(.critical)



production: resources.where(

		'production' in .tags

)

```

## 13.1 Выполнение коллекции

```ars

results: resources.check(

		.limit: 16

)

```

Алгоритм:

1. Отфильтровать отключённые ресурсы.

2. Проверить уникальность `id`.

3. Построить зависимости.

4. Проверить циклы зависимостей.

5. Поставить готовые ресурсы в очередь.

6. Выполнять не более `limit` ресурсов одновременно.

7. Сохранять результаты в исходном порядке.

8. Добавлять ошибки в контекст.

9. Завершить после выполнения или отмены всех ресурсов.

---

# 14. Зависимости ресурсов

```ars

service 'Public API' {

		.depends: ['database.primary', 'cache.redis'],

...

}

```

Или через ссылку:

```ars

#database: tcp 'PostgreSQL' {

		.id: 'database.primary',

...

}



#api: service 'Public API' {

		.depends: [database],

...

}

```

## 14.1 Алгоритм зависимостей

Рантайм строит ориентированный ациклический граф.

Если найден цикл:

```text

ValidationError:

dependency cycle detected:

api -> database -> api

```

Стандартное поведение:

```text

dependency down -> dependent skipped

```

Результат зависимого ресурса:

```text

status = unknown

message = "Dependency database.primary is down"

```

Настройка:

```ars

.depends_policy: .continue

```

Возможные политики:

```text

.skip

.continue

.degraded

```

---

# 15. Повторные попытки

```ars

http '/health' {

		.timeout: 2s,



		.retry: {

				'count': 3,

				'delay': 500ms,

				'backoff': 2,

				'jitter': 100ms

		}

}

```

## 15.1 Алгоритм retry

Для попытки `n`:

```text

delay_n = base_delay * backoff^(n - 1) + random_jitter

```

Повторяются только разрешённые категории ошибок.

По умолчанию:

```text

retry:

Timeout

ConnectionReset

TemporaryDnsFailure



do not retry:

PermissionDenied

InvalidConfiguration

TLSCertificateRejected

HTTP 4xx

```

HTTP-коды можно добавить явно:

```ars

.retry_on: [502, 503, 504]

```

Все попытки сохраняются:

```ars

result.attempts

```

---

# 16. Таймауты

В ARS существуют:

- таймаут операции;

- таймаут ресурса;

- таймаут раздела;

- таймаут аудита.

Пример:

```ars

report: audit 'Production',

		.timeout: 30s {



		'services': services.check(

					.timeout: 10s

		)

}

```

Правило:

```text

эффективный таймаут = минимальный активный deadline

```

Если родительский аудит имеет остаток 2 секунды, дочерняя операция с `.timeout: 10s` получает максимум 2 секунды.

---

# 17. Структурированная конкурентность

Каждая конкурентная задача принадлежит области.

```ars

parallel .limit: 8 {

		check_api()

		check_database()

}

```

После выхода из блока гарантируется:

- все задачи завершены;

- либо отменены;

- их ошибки собраны;

- открытые ресурсы закрыты.

Фоновая задача должна быть создана явно:

```ars

process: con.exec('backup-tool')

```

Даже фоновый процесс остаётся объектом, который можно:

```ars

process.wait

process.stop()

process.kill(.confirm)

```

---

# 18. Отмена

Отмена является отдельным системным сигналом, а не обычным `WARN`.

Причины:

```text

Cancelled.ParentFailed

Cancelled.Timeout

Cancelled.UserRequest

Cancelled.FailFast

```

Отменённая проверка получает:

```text

status = unknown

cancelled = true

```

При `.fail_fast`:

```ars

resources.check(

		.limit: 16,

		.fail_fast

)

```

первая критическая ошибка:

1. запрещает запуск новых задач;

2. отменяет выполняющиеся задачи;

3. сохраняет уже полученные результаты;

4. формирует неполный отчёт;

5. отмечает его `partial: true`.

---

# 19. Детерминированность результатов

По умолчанию результат коллекции сохраняет порядок входных ресурсов.

```ars

#resources: [A, B, C]

results: resources.check(.limit: 3)

```

Даже если `C` завершился первым:

```text

results = [result_A, result_B, result_C]

```

Порядок завершения:

```ars

results: resources.check(

		.limit: 3,

		.unordered

)

```

Детерминированный порядок важен для:

- стабильных тестов;

- сравнения отчётов;

- воспроизводимого JSON;

- понятного `git diff`;

- предсказуемого вывода.

---

# 20. `CheckResult` в версии 0.0.3

```text

CheckResult {

		id

		name

		kind

		target

		status

		critical

		required

		message

		data

		error

		warnings[]

		children[]

		attempts[]

		started_at

		finished_at

		duration

		cancelled

		skipped

		tags[]

}

```

Стандартные статусы:

```text

healthy

degraded

warning

down

unknown

```

`WARN` не является статусом. Это причина или дополнительная информация.

---

# 21. `AuditReport`

```text

AuditReport {

		id

		name

		status

		exit_code

		partial

		sections

		checks

		warnings

		errors

		summary

		meta

		started_at

		finished_at

		duration

}

```

## 21.1 Алгоритм статуса аудита

Стандартная политика:

```text

critical check down -> critical

noncritical down -> failed

warning/degraded -> warning

all healthy -> healthy

no completed checks -> unknown

```

Exit codes:

```text

0 — healthy

1 — warning

2 — failed

3 — critical

4 — unknown

130 — interrupted by user

```

---

# 22. Декларативный `audit`

```ars

report: audit 'Production infrastructure' {

		'services': services.check(.limit: 16),

		'databases': databases.check(.limit: 8),

		'systemd': units.check(.limit: 8),

		'filesystems': disks.check(.limit: 4),

		'nginx': nginx_log.check()

}

```

Разделы блока могут выполняться конкурентно, если не зависят друг от друга.

Стандарт:

```text

audit sections are concurrent by default

```

Последовательный раздел:

```ars

'deployment'.sync: inspect_deployment()

```

Зависимость раздела:

```ars

'applications': applications.check(

		.after: 'databases'

)

```

---

# 23. Декларативные политики вывода

```ars

report.print(.full)

report.print(.summary)

report.print(.checks)

report.print(.problems)

report.print(.warnings)

```

Стандартный `.full` включает:

- заголовок;

- время;

- итоговый статус;

- сводку;

- таблицу проверок;

- проблемы;

- предупреждения;

- длительность;

- exit code.

Пользовательская таблица остаётся доступной:

```ars

report.checks.print(

		.table,

		.columns: {

				'Name': .name,

				'Target': .target,

				'Status': .status,

				'Time': .duration

		}

)

```

---

# 24. Сохранение отчёта

```ars

report.write(

		'./reports/audit.json',

		.pretty

)

```

Поддерживаемые форматы:

```text

.json

.jsonl

.text

.yaml

```

Запись JSON использует атомарную замену.

История:

```ars

report.write(

		'./reports/history.jsonl',

		.append

)

```

Секретные значения автоматически маскируются, если они имеют тип `Secret`.

---

# 25. Тип `Secret`

```ars

token: secret.env('API_TOKEN')

```

При выводе:

```text

Secret(****)

```

Передача:

```ars

http '/health' {

		.headers: {

		'Authorization': f'Bearer {token}'

		}

}

```

`Secret` запрещено:

- случайно печатать;

- сериализовать в обычный отчёт;

- включать в текст `WARN`;

- вставлять в shell-команду без `.reveal`.

Явное раскрытие:

```ars

token.reveal(.unsafe)

```

---

# 26. Полный пример ARS 0.0.3

```ars

use ops




#services: [

		service 'Public API' {

.				id: 'service.public_api',

				.host: 'api.example.com',

				.critical,

				.tags: ['production', 'external'],



		ping {

				.optional,

				.timeout: 1s

		}



		ports [443] {

				.timeout: 750ms

		}



		http '/health' {

				.expect: 200,

				.timeout: 3s,

				.retry: {

						'count': 2,

						'delay': 250ms

				}

		}

},



service 'Authentication' {

		.id: 'service.auth',

		.host: 'auth.example.com',

		.critical,



		ports [443]



		http '/status' {

				.expect: [200, 204],

				.timeout: 3s

		}

},



service 'Grafana' {

		.id: 'service.grafana',

		.host: 'grafana.example.com',



		ping {

				.optional

		}



		ports [443]



		http '/api/health' {

				.expect: 200,

				.warning: .duration > 1s

		}

},



service 'Internal application' {

		.id: 'service.internal_app',

		.host: 'app.internal.example',

		.critical,



		ports [22, 8080]

		}

]




#databases: [

		tcp 'PostgreSQL' {

		.id: 'database.primary',

		.host: 'db.internal.example',

		.port: 5432,

		.timeout: 1s,

		.critical

		},



		tcp 'Redis' {

				.id: 'cache.redis',

				.host: 'cache.internal.example',

				.port: 6379,

				.timeout: 750ms

		}

]




#units: [

		systemd 'Nginx' {

				.unit: 'nginx',

				.expect: 'active',

				.critical

		},



		systemd 'Docker' {

				.unit: 'docker',

.				expect: 'active'

		},



		systemd 'SSH' {

				.unit: 'ssh',

				.expect: 'active',

				.critical

		}

]




#disks: [

		disk 'Root filesystem' {

				.path: '/',

				.warning: 80%,

				.down: 92%,

				.critical

		},



		disk 'Application data' {

				.path: '/srv',

				.warning: 75%,

				.down: 90%

		}

]




#nginx_log: log 'Nginx access log' {

		.file: '/var/log/nginx/access.log',

		.format: .nginx_combined,

		.tail: 250,

		.warning: .http_5xx >= 1,

		.down: .http_5xx >= 25,

		.samples: 10

}




func main():

		report: audit 'Production infrastructure',

		.timeout: 30s {

				'services': services.check(

				.limit: 16

				),



				'databases': databases.check(

						.limit: 8

				),



				'systemd': units.check(

						.limit: 8

				),



				'filesystems': disks.check(

						.limit: 4

				),



				'nginx': nginx_log.check()

		}



		report.meta: {

				'environment': 'production',

				'version': '0.0.3'

		}



		report.print(.full)



		report.write(

				'./reports/production-audit.json',

				.pretty

		)



		report.write(

				'./reports/production-history.jsonl',

				.append

		)



		report.exit()




main()

```

---

# 27. Во что разворачивается декларативный ресурс

Код:

```ars

tcp 'PostgreSQL' {

		.host: 'db.internal.example',

		.port: 5432,

		.critical

}

```

Логически эквивалентен:

```ars

check(

		.name: 'PostgreSQL',

		.kind: 'tcp',

		.target: 'db.internal.example:5432',

		.critical: true,



		.run: func():

				opened: 'db.internal.example'

				.tcp(5432)

				.open(.timeout: 1s)

				except:

						return {

								'status': 'unknown',

								'error': warn

						}



				if opened:

						return {

								'status': 'healthy',

								'message': 'TCP port 5432 is open'

						}



		return {

				'status': 'down',

				'message': 'TCP port 5432 is closed'

		}

)

```

Декларативный синтаксис не создаёт новое непредсказуемое поведение. Он сокращает стандартный алгоритм.

---

# 28. Совместимость с 0.0.2

Код `0.0.2` остаётся допустимым:

```ars

collect ops.tcp(

		.name: database.name,

		.host: database.host,

		.port: database.port

)

```

Но предпочтительный синтаксис `0.0.3`:

```ars

tcp 'PostgreSQL' {

		.host: 'db.internal.example',

		.port: 5432

}

```

Миграция может выполняться постепенно.

---

# 29. Что не входит в 0.0.3

Версия не включает:

- полноценное управление конфигурацией;

- автоматический деплой;

- SSH inventory;

- удалённое выполнение произвольных команд на парке машин;

- классы и наследование;

- макросы;

- ORM;

- web framework;

- GUI;

- пользовательские драйверы рантайма;

- распределённый scheduler;

- автоматическое исправление обнаруженных проблем.

ARS `0.0.3` остаётся языком диагностики, аудита и сбора состояния.

---

# 30. Требования к реализации

Минимальный рантайм должен реализовать:

## Парсер

```text

service blocks

tcp resources

systemd resources

disk resources

log resources

nested checks

percentage literals

resource collections

```

## Валидатор

```text

required fields

port ranges

timeout validation

duplicate ids

dependency cycles

resource-specific flags

```

## Планировщик

```text

bounded queues

deterministic ordering

dependency graph

timeouts

cancellation

retry scheduling

```

## Результаты

```text

CheckResult

AuditReport

WARN

Cancelled

```

## Вывод

```text

summary

checks table

problems table

JSON

JSONL

exit codes

```

---

# 31. Критерии готовности версии

ARS `0.0.3` считается реализованным, если:

1. Декларативный `tcp` проходит валидацию и выполняется.

2. `service` агрегирует ICMP, TCP и HTTP.

3. Необязательная проверка не делает сервис `down`.

4. Обязательная проверка делает сервис `down`.

5. Критический сервис влияет на exit code.

6. Ресурсы выполняются конкурентно с лимитом.

7. Результаты сохраняют исходный порядок.

8. Таймаут родителя ограничивает дочерние операции.

9. Retry не повторяет постоянные ошибки.

10. Зависимости выполняются в правильном порядке.

11. Циклы зависимостей обнаруживаются до запуска.

12. Необработанные `WARN` попадают в отчёт.

13. Отмена не теряет уже завершённые результаты.

14. JSON не содержит значения `Secret`.

15. `report.exit()` возвращает правильный код.

16. Аудит из примера выполняется без пользовательских функций `inspect_*`.

---

# 32. Основная формула версии

ARS `0.0.1`:

```text

выполни много I/O-операций

и продолжи работу при частичных отказах

```

ARS `0.0.2`:

```text

собери стандартные результаты,

проанализируй их

и создай отчёт

```

ARS `0.0.3`:

```text

опиши инфраструктурные ресурсы,

их зависимости

и правила здоровья;



язык сам построит безопасный план,

выполнит проверки,

соберёт причины отказов

и сформирует детерминированный отчёт

```

Главное нововведение версии:

> Инфраструктурная проверка становится типизированным исполняемым ресурсом, а не набором вручную связанных функций.

---

# 33. Направление после 0.0.3

Следующие версии не должны сразу добавлять десятки новых ресурсов.

Приоритеты после реализации:

1. Стабилизация грамматики.

2. Тесты детерминированности.

3. Отладчик плана выполнения.

4. Трассировка `WARN`.

5. Совместимость Linux/macOS/Windows.

6. Форматтер `ars fmt`.

7. Линтер `ars check`.

8. Language Server Protocol.

9. Документация стандартных ресурсов.

10. Публичный набор реальных примеров.

Возможная тема `0.0.4`:

```text

модули, импорты, типизированные пользовательские ресурсы

и стабильная система расширения языка

```

До этого момента нельзя создавать пакетный менеджер или сложную систему плагинов: сначала необходимо доказать стабильность ядра `0.0.3`.

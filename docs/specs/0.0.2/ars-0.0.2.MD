# ARS 0.0.2

**Asynchronous Resilient Scripting**

Версия `0.0.2` расширяет базовый синтаксис ARS операциями над коллекциями, стандартной моделью инфраструктурной проверки и встроенным созданием отчётов.

Статус версии:

```text
Pre-alpha
Language design draft
Backward compatibility is not guaranteed
```

---

# 1. Назначение версии

ARS `0.0.1` определил фундамент языка:

- переменные и константы;
- функции;
- конкурентные циклы;
- `collect`;
- тип `WARN`;
- оператор `except`;
- сетевые примитивы;
- работу с файлами;
- запуск системных процессов.

ARS `0.0.2` добавляет высокоуровневые конструкции для реальных операционных сценариев:

- обработку коллекций без ручных циклов;
- стандартный тип результата проверки;
- блок `audit`;
- автоматическое построение сводки;
- определение статуса аудита;
- табличный вывод;
- экспорт отчётов;
- стандартные коды завершения.

Главная цель версии:

> Типичный инфраструктурный аудит должен занимать 100–180 строк, а не 300–500 строк ручной обработки.

---

# 2. Основная философия

ARS не пытается заменить:

- Python как универсальный язык;
- Bash как оболочку командной строки;
- Go как язык системных сервисов;
- Ansible как систему управления состоянием серверов.

ARS предназначен для задач вида:

```text
много независимых I/O-операций
+ контролируемая конкурентность
+ таймауты
+ частичные отказы
+ структурированные результаты
+ автоматическая сводка
```

Типичный сценарий:

1. Проверить набор серверов.
2. Проверить обязательные порты.
3. Выполнить HTTP health-check.
4. Продолжить работу при недоступности отдельных узлов.
5. Сохранить все ошибки.
6. Сформировать итоговый статус.
7. Записать JSON-отчёт.
8. Вернуть корректный exit code.

---

# 3. Совместимость с ARS 0.0.1

Весь основной синтаксис `0.0.1` сохраняется:

```ars
#servers: [
    'node1.example.com',
    'node2.example.com'
]

func inspect(servers) for server in servers, .limit: 16:
    response: server.fetch('/health', .json) except:
        collect {
            'server': server,
            'online': false,
            'error': warn
        }

        continue

    collect {
        'server': server,
        'online': true,
        'data': response.data
    }
```

ARS `0.0.2` позволяет сократить дальнейшую обработку:

```ars
results: inspect(servers)

failed: results.where(.online = false)

summary: results.group(.online).count()
```

---

# 4. Селекторы полей

Символ точки без имени переменной используется как селектор текущего элемента коллекции.

```ars
.state
.name
.host
.critical
.http.status
```

Выражение:

```ars
results.where(.state = 'down')
```

эквивалентно:

```ars
func filter_down(results) for item in results:
    collect item if item.state = 'down'
```

Селектор может обращаться к вложенным полям:

```ars
results.where(.http.status >= 500)
```

## 4.1 Отсутствующее поле

Если поле отсутствует, селектор возвращает `null`, а не `WARN`.

```ars
item.unknown
-- null
```

Строгий доступ:

```ars
item!unknown
```

возвращает:

```text
WARN.KeyMissing
```

Пример:

```ars
status: item!http!status except 0
```

---

# 5. Операции над коллекциями

Коллекцией считается:

- список;
- диапазон;
- результат `collect`;
- группа;
- поток результатов аудита.

---

## 5.1 `where`

Фильтрует элементы по условию.

```ars
failed: results.where(.state = 'down')
```

Несколько условий:

```ars
critical_failed: results.where(
    .critical and .state = 'down'
)
```

Проверка вложенного значения:

```ars
slow_requests: results.where(
    .http.response_time > 1s
)
```

`where` всегда возвращает список.

Если элементы не найдены:

```ars
[]
```

Пустой результат не является `WARN`.

---

## 5.2 `select`

Оставляет только указанные поля.

```ars
compact: results.select(
    .name,
    .host,
    .state
)
```

Результат:

```ars
[
    {
        'name': 'Public API',
        'host': 'api.example.com',
        'state': 'healthy'
    }
]
```

Поля можно переименовывать:

```ars
compact: results.select({
    'service': .name,
    'address': .host,
    'status': .state
})
```

---

## 5.3 `map`

Преобразует каждый элемент.

```ars
hosts: results.map(.host)
```

Результат:

```ars
[
    'api.example.com',
    'auth.example.com',
    'db.example.com'
]
```

Можно создавать новые структуры:

```ars
labels: results.map({
    'label': f'{.name} ({.host})',
    'online': .state != 'down'
})
```

`map` сохраняет порядок элементов.

---

## 5.4 `count`

Подсчитывает элементы.

```ars
total: results.count()
```

С условием:

```ars
failed_count: results.count(.state = 'down')
```

Эквивалент:

```ars
failed_count: results
    .where(.state = 'down')
    .count()
```

---

## 5.5 `any`

Возвращает `true`, если хотя бы один элемент соответствует условию.

```ars
has_failures: results.any(.state = 'down')
```

Без условия проверяет логические значения:

```ars
flags: [false, false, true]

print(flags.any())
-- true
```

---

## 5.6 `all`

Возвращает `true`, если все элементы соответствуют условию.

```ars
all_healthy: results.all(.state = 'healthy')
```

Для пустого списка:

```ars
[].all(.state = 'healthy')
-- true
```

Это соответствует логике универсального условия.

---

## 5.7 `none`

Возвращает `true`, если ни один элемент не соответствует условию.

```ars
no_critical_failures: results.none(
    .critical and .state = 'down'
)
```

---

## 5.8 `first`

Возвращает первый элемент.

```ars
first_failed: results.first(.state = 'down')
```

Если элемент отсутствует:

```text
null
```

Строгий вариант:

```ars
first_failed: results.first!(
    .state = 'down'
)
```

возвращает:

```text
WARN.ItemNotFound
```

---

## 5.9 `last`

```ars
last_result: results.last()
last_failed: results.last(.state = 'down')
```

Если ничего не найдено, возвращается `null`.

---

## 5.10 `unique`

Удаляет повторяющиеся значения.

```ars
unique_hosts: results.map(.host).unique()
```

По указанному полю:

```ars
unique_states: results.unique(.state)
```

При использовании селектора сохраняется первый элемент каждой группы.

---

## 5.11 `sort`

Сортировка по возрастанию:

```ars
sorted: results.sort(.name)
```

По убыванию:

```ars
sorted: results.sort(.http.response_time, .desc)
```

Несколько правил:

```ars
sorted: results.sort(
    .critical: .desc,
    .state: .asc,
    .name: .asc
)
```

Исходная коллекция не изменяется.

---

## 5.12 `take`

Возвращает первые `N` элементов.

```ars
top_five: results.take(5)
```

---

## 5.13 `skip`

Пропускает первые `N` элементов.

```ars
remaining: results.skip(5)
```

Пагинация:

```ars
page: results
    .skip(page_number * page_size)
    .take(page_size)
```

---

## 5.14 `flatten`

Объединяет вложенные списки.

```ars
ports: results
    .map(.ports)
    .flatten()
```

До:

```ars
[
    [80, 443],
    [5432],
    [6379]
]
```

После:

```ars
[80, 443, 5432, 6379]
```

---

## 5.15 `group`

Группирует элементы по значению поля.

```ars
groups: results.group(.state)
```

Результат является объектом `GroupCollection`:

```ars
{
    'healthy': [...],
    'degraded': [...],
    'down': [...]
}
```

Доступ к группе:

```ars
failed: groups['down'] ?? []
```

---

## 5.16 `group(...).count()`

Подсчитывает количество элементов в каждой группе.

```ars
summary: results.group(.state).count()
```

Результат:

```ars
{
    'healthy': 4,
    'degraded': 1,
    'down': 2
}
```

Если определён порядок статусов, отсутствующие группы можно добавить:

```ars
summary: results
    .group(.state)
    .count(
        .include: [
            'healthy',
            'degraded',
            'down'
        ]
    )
```

Результат:

```ars
{
    'healthy': 4,
    'degraded': 0,
    'down': 2
}
```

---

## 5.17 `sum`

```ars
total_time: results.sum(.response_time)
```

Если поле равно `null`, оно пропускается.

`WARN` не пропускается автоматически:

```ars
total: results.sum(.value) except log.warn(warn)
```

---

## 5.18 `min` и `max`

```ars
fastest: results.min(.response_time)
slowest: results.max(.response_time)
```

Возвращается исходный элемент, а не только значение поля.

```ars
print(slowest.host)
```

---

## 5.19 `average`

```ars
average_time: results.average(.response_time)
```

Для пустой коллекции возвращается `null`.

---

# 6. Цепочки операций

Операции над коллекциями могут объединяться в цепочки.

```ars
critical_failed: results
    .where(.critical)
    .where(.state = 'down')
    .sort(.name)
    .select(
        .name,
        .host,
        .state
    )
```

Каждая операция возвращает новое значение.

Исходная коллекция не изменяется.

---

# 7. Стандартный результат проверки

ARS `0.0.2` вводит стандартную функцию `check`.

Она создаёт объект `CheckResult`.

```ars
result: check(
    .name: 'Public API',
    .target: 'api.example.com',
    .status: 'healthy'
)
```

Полная структура:

```ars
CheckResult {
    name
    target
    status
    critical
    message
    data
    error
    started_at
    finished_at
    duration
}
```

Допустимые стандартные статусы:

```text
healthy
degraded
warning
down
unknown
```

## 7.1 Создание успешной проверки

```ars
return check(
    .name: service.name,
    .target: service.host,
    .status: 'healthy',
    .critical: service.critical,
    .data: {
        'port': 443,
        'http_status': 200
    }
)
```

## 7.2 Создание неуспешной проверки

```ars
return check(
    .name: service.name,
    .target: service.host,
    .status: 'down',
    .critical: service.critical,
    .message: 'TCP port is closed',
    .error: warn
)
```

## 7.3 Автоматическое измерение времени

Если `check` используется как блок, ARS автоматически измеряет длительность.

```ars
result: check 'Public API':
    response: url.fetch(
        .json,
        .timeout: 3s
    )

    return {
        'status': 'healthy',
        'data': response.data
    }
```

Рантайм автоматически добавляет:

```ars
started_at
finished_at
duration
```

---

# 8. Блок `audit`

`audit` объединяет несколько проверок в один инфраструктурный отчёт.

```ars
report: audit {
    'services': inspect_services(services),
    'system': inspect_local()
}
```

Результатом является объект `AuditReport`.

```ars
AuditReport {
    name
    started_at
    finished_at
    duration
    sections
    checks
    warnings
    summary
    status
    exit_code
}
```

---

## 8.1 Именованный аудит

```ars
report: audit 'Production infrastructure' {
    'services': inspect_services(services),
    'system': inspect_local()
}
```

Название попадает в отчёт:

```ars
print(report.name)
```

---

## 8.2 Разделы аудита

Каждая запись внутри блока становится разделом.

```ars
report: audit 'Daily infrastructure audit' {
    'external': inspect_external_services(),
    'internal': inspect_internal_services(),
    'systemd': inspect_systemd(),
    'disk': inspect_disks()
}
```

Раздел может содержать:

- один `CheckResult`;
- список `CheckResult`;
- другой `AuditReport`;
- обычный объект;
- `WARN`.

---

## 8.3 Автоматическое объединение проверок

```ars
report: audit {
    'services': [
        check(...),
        check(...),
        check(...)
    ],

    'disk': check(...)
}
```

Все объекты `CheckResult` автоматически попадают в:

```ars
report.checks
```

Оригинальная структура сохраняется:

```ars
report.sections.services
report.sections.disk
```

---

## 8.4 Обработка `WARN` внутри аудита

Необработанный `WARN` внутри раздела не разрушает аудит.

```ars
report: audit {
    'services': inspect_services(),
    'logs': inspect_logs()
}
```

Если `inspect_logs()` вернул `WARN.FileNotFound`, отчёт получает:

```ars
report.warnings
```

и автоматически добавляет проверку:

```ars
CheckResult {
    name: 'logs'
    status: 'unknown'
    critical: false
    error: WARN.FileNotFound
}
```

Строгий раздел:

```ars
report: audit {
    'services': inspect_services(),
    'database'!: inspect_database()
}
```

Символ `!` означает, что ошибка раздела считается критической.

---

# 9. Автоматическая сводка

Объект аудита автоматически строит сводку:

```ars
report.summary
```

Пример:

```ars
{
    'total': 8,
    'healthy': 5,
    'degraded': 1,
    'warning': 0,
    'down': 2,
    'unknown': 0,
    'critical_down': 1,
    'warnings': 3
}
```

Ручная сводка всё ещё возможна:

```ars
custom_summary: report.checks
    .group(.status)
    .count()
```

---

# 10. Статус аудита

ARS автоматически определяет `report.status`.

Правила по умолчанию:

```text
critical  — есть критическая проверка со статусом down
failed    — есть некритическая проверка со статусом down
warning   — есть degraded, warning или необработанный WARN
healthy   — все проверки healthy
unknown   — аудит не содержит успешных проверок
```

Пример:

```ars
print(report.status)
-- critical
```

---

# 11. Коды завершения

Стандартные exit codes:

```text
0 — healthy
1 — warning
2 — failed
3 — critical
4 — unknown
```

Доступ:

```ars
report.exit_code
```

Завершение программы:

```ars
sys.exit(report.exit_code)
```

Короткая форма:

```ars
report.exit()
```

Эквивалент:

```ars
sys.exit(report.exit_code)
```

---

# 12. Настройка правил статуса

Правила можно переопределить:

```ars
report: audit 'Production audit',
    .policy: {
        'degraded': 0,
        'warning': 1,
        'down': 2,
        'critical_down': 3,
        'unknown': 1
    } {

    'services': inspect_services()
}
```

Значения обозначают exit code.

Можно запретить считать HTTP 5xx некритичным:

```ars
#production_policy: {
    'healthy': 0,
    'degraded': 1,
    'warning': 1,
    'down': 2,
    'critical_down': 3,
    'unknown': 2
}
```

---

# 13. Табличный вывод

Любая коллекция объектов может быть выведена таблицей.

```ars
results.print(
    .table,
    .columns: [
        'name',
        'host',
        'state'
    ]
)
```

Пример вывода:

```text
NAME             HOST                       STATE
Public API       api.example.com            healthy
Authentication   auth.example.com           down
PostgreSQL       db.internal.example        healthy
Redis            cache.internal.example     degraded
```

---

## 13.1 Заголовки столбцов

```ars
results.print(
    .table,
    .columns: {
        'Service': .name,
        'Host': .host,
        'Status': .state,
        'Time': .http.response_time
    }
)
```

---

## 13.2 Автоматические цвета

```ars
results.print(
    .table,
    .color: .status
)
```

Стандартные цвета:

```text
healthy  — green
degraded — yellow
warning  — yellow
down     — red
unknown  — gray
```

Если вывод перенаправлен в файл, ANSI-коды отключаются автоматически.

---

## 13.3 Сортировка перед выводом

```ars
results
    .sort(
        .critical: .desc,
        .state: .asc
    )
    .print(
        .table,
        .columns: [
            'name',
            'host',
            'state'
        ]
    )
```

---

# 14. Вывод отчёта

## 14.1 Краткая сводка

```ars
report.print(.summary)
```

Пример:

```text
Production infrastructure

Checks: 8
Healthy: 5
Degraded: 1
Down: 2
Critical failures: 1
Warnings: 3

Status: CRITICAL
Exit code: 3
Duration: 1.82s
```

---

## 14.2 Полный вывод

```ars
report.print(.full)
```

Выводит:

- заголовок;
- сводку;
- разделы;
- таблицу проверок;
- предупреждения;
- длительность;
- exit code.

---

## 14.3 Только ошибки

```ars
report.print(.failures)
```

Эквивалентно:

```ars
report.checks
    .where(.status != 'healthy')
    .print(.table)
```

---

# 15. Сохранение отчётов

## 15.1 JSON

```ars
report.write('report.json')
```

Формат определяется по расширению файла.

Явный формат:

```ars
report.write(
    'report.data',
    .json
)
```

Красивое форматирование:

```ars
report.write(
    'report.json',
    .pretty
)
```

---

## 15.2 YAML

```ars
report.write(
    'report.yaml',
    .yaml
)
```

Поддержка YAML может быть необязательным модулем рантайма.

---

## 15.3 Текстовый отчёт

```ars
report.write(
    'report.txt',
    .text
)
```

---

## 15.4 Перезапись

Отчёты используют атомарную замену по умолчанию.

```ars
report.write('report.json')
```

Эквивалент:

```ars
report
    .to_json(.pretty)
    .write(
        'report.json',
        .replace
    )
```

Добавление в журнал:

```ars
report.write(
    'history.jsonl',
    .jsonl,
    .append
)
```

---

# 16. Стандартные функции аудита

ARS `0.0.2` может предоставить минимальную стандартную библиотеку `ops`.

Подключение:

```ars
use ops
```

---

## 16.1 HTTP-проверка

```ars
result: ops.http(
    .name: 'Public API',
    .url: 'https://api.example.com/health',
    .expect: 200,
    .timeout: 3s,
    .critical
)
```

Результат:

```ars
CheckResult
```

---

## 16.2 TCP-проверка

```ars
result: ops.tcp(
    .name: 'PostgreSQL',
    .host: 'db.internal.example',
    .port: 5432,
    .timeout: 1s,
    .critical
)
```

---

## 16.3 ICMP-проверка

```ars
result: ops.ping(
    .name: 'Gateway',
    .host: '192.168.1.1',
    .timeout: 1s
)
```

---

## 16.4 systemd

```ars
result: ops.systemd(
    .unit: 'nginx',
    .expect: 'active',
    .critical
)
```

---

## 16.5 Диск

```ars
result: ops.disk(
    .path: '/',
    .warning: 80,
    .critical: 92
)
```

---

## 16.6 Несколько портов

```ars
results: ops.ports(
    .name: 'Application server',
    .host: 'app.internal.example',
    .ports: [22, 80, 443],
    .timeout: 500ms,
    .limit: 16
)
```

---

# 17. Конкурентность стандартных проверок

Операции внутри списка аудита могут запускаться конкурентно.

```ars
results: [
    ops.http(...),
    ops.tcp(...),
    ops.ping(...)
]
```

Однако обычный литерал списка вычисляется последовательно.

Для конкурентного набора используется `parallel`.

```ars
results: parallel .limit: 16 {
    ops.http(
        .name: 'API',
        .url: 'https://api.example.com/health'
    )

    ops.tcp(
        .name: 'Database',
        .host: 'db.example.com',
        .port: 5432
    )

    ops.ping(
        .name: 'Gateway',
        .host: '192.168.1.1'
    )
}
```

Результатом становится список в порядке объявления.

Порядок завершения:

```ars
results: parallel .limit: 16, .unordered {
    ...
}
```

---

# 18. Полный пример ARS 0.0.2

Файл:

```text
examples/production_audit.ars
```

```ars
use ops


-- ============================================================================
-- КОНФИГУРАЦИЯ
-- ============================================================================

#services: [
    {
        'name': 'Public API',
        'host': 'api.example.com',
        'url': 'https://api.example.com/health',
        'ports': [443],
        'critical': true
    },

    {
        'name': 'Authentication',
        'host': 'auth.example.com',
        'url': 'https://auth.example.com/status',
        'ports': [443],
        'critical': true
    },

    {
        'name': 'Grafana',
        'host': 'grafana.example.com',
        'url': 'https://grafana.example.com/api/health',
        'ports': [443],
        'critical': false
    }
]


#databases: [
    {
        'name': 'PostgreSQL',
        'host': 'db.internal.example',
        'port': 5432,
        'critical': true
    },

    {
        'name': 'Redis',
        'host': 'cache.internal.example',
        'port': 6379,
        'critical': false
    }
]


#systemd_units: [
    {
        'name': 'Nginx',
        'unit': 'nginx',
        'critical': true
    },

    {
        'name': 'Docker',
        'unit': 'docker',
        'critical': false
    },

    {
        'name': 'SSH',
        'unit': 'ssh',
        'critical': true
    }
]


-- ============================================================================
-- УДАЛЁННЫЕ HTTP-СЕРВИСЫ
-- ============================================================================

func inspect_http_services(services) for service in services, .limit: 16:
    http: ops.http(
        .name: service.name,
        .url: service.url,
        .expect: 200,
        .timeout: 3s,
        .critical: service.critical
    )

    ports: ops.ports(
        .name: f'{service.name} ports',
        .host: service.host,
        .ports: service.ports,
        .timeout: 750ms,
        .limit: 8,
        .critical: service.critical
    )

    if ports.any(.status = 'down'):
        http.status: 'down'
        http.message: 'One or more required ports are closed'

    collect http
    collect ports


-- ============================================================================
-- БАЗЫ ДАННЫХ
-- ============================================================================

func inspect_databases(databases) for database in databases, .limit: 8:
    collect ops.tcp(
        .name: database.name,
        .host: database.host,
        .port: database.port,
        .timeout: 1s,
        .critical: database.critical
    )


-- ============================================================================
-- ЛОКАЛЬНЫЕ СЛУЖБЫ
-- ============================================================================

func inspect_systemd(units) for unit in units, .limit: 8:
    collect ops.systemd(
        .name: unit.name,
        .unit: unit.unit,
        .expect: 'active',
        .critical: unit.critical
    )


-- ============================================================================
-- ЛОКАЛЬНАЯ СИСТЕМА
-- ============================================================================

func inspect_local_system():
    return parallel .limit: 4 {
        ops.disk(
            .name: 'Root filesystem',
            .path: '/',
            .warning: 80,
            .critical: 92
        )

        ops.disk(
            .name: 'Application data',
            .path: '/srv',
            .warning: 75,
            .critical: 90
        )

        inspect_systemd(systemd_units)
    }


-- ============================================================================
-- ОСНОВНОЙ АУДИТ
-- ============================================================================

func main():
    report: audit 'Production infrastructure' {
        'http_services': inspect_http_services(services),
        'databases': inspect_databases(databases),
        'local_system': inspect_local_system()
    }

    -- Все неуспешные проверки.

    failed: report.checks.where(
        .status != 'healthy'
    )

    -- Только критические отказы.

    critical_failed: report.checks.where(
        .critical and .status = 'down'
    )

    -- Статистика по состояниям.

    status_summary: report.checks
        .group(.status)
        .count(
            .include: [
                'healthy',
                'degraded',
                'warning',
                'down',
                'unknown'
            ]
        )

    -- Среднее время проверок.

    average_duration: report.checks.average(
        .duration
    )

    -- Добавляем пользовательские метрики.

    report.meta: {
        'environment': 'production',
        'failed_checks': failed.count(),
        'critical_failures': critical_failed.count(),
        'average_check_duration': average_duration,
        'status_groups': status_summary
    }

    -- Полная сводка.

    report.print(.summary)

    print('')
    print('Checks')
    print('------')

    report.checks
        .sort(
            .critical: .desc,
            .status: .asc,
            .name: .asc
        )
        .print(
            .table,
            .columns: {
                'Service': .name,
                'Target': .target,
                'Status': .status,
                'Critical': .critical,
                'Time': .duration
            },
            .color: .status
        )

    if failed.count() > 0:
        print('')
        print('Failures')
        print('--------')

        failed.print(
            .table,
            .columns: {
                'Service': .name,
                'Target': .target,
                'Status': .status,
                'Message': .message
            },
            .color: .status
        )

    report.write(
        './reports/production-audit.json',
        .pretty
    )

    report.write(
        './reports/production-history.jsonl',
        .jsonl,
        .append
    )

    report.exit()


main()
```

---

# 19. Пример вывода

```text
Production infrastructure

Checks: 10
Healthy: 7
Degraded: 1
Warning: 0
Down: 2
Unknown: 0
Critical failures: 1
Warnings: 2

Status: CRITICAL
Exit code: 3
Duration: 1.47s

Checks
------

SERVICE             TARGET                         STATUS      CRITICAL   TIME
Authentication      auth.example.com               down        true       3.00s
Public API           api.example.com                healthy     true       84ms
PostgreSQL           db.internal.example            healthy     true       31ms
SSH                  ssh                            healthy     true       12ms
Nginx                nginx                          healthy     true       14ms
Grafana              grafana.example.com            degraded    false      214ms
Redis                cache.internal.example         down        false      1.00s
Docker               docker                         healthy     false      11ms
Root filesystem      /                              healthy     false      8ms
Application data     /srv                           healthy     false      9ms

Failures
--------

SERVICE          TARGET                    STATUS      MESSAGE
Authentication   auth.example.com          down        Request timed out
Grafana          grafana.example.com       degraded    ICMP unavailable
Redis            cache.internal.example    down        TCP connection refused
```

---

# 20. Сокращение кода относительно ARS 0.0.1

В ARS `0.0.1` разработчик должен был самостоятельно:

- считать успешные проверки;
- считать неуспешные проверки;
- определять критические отказы;
- создавать итоговый status;
- определять exit code;
- форматировать таблицу;
- преобразовывать ошибки;
- собирать JSON;
- писать файл;
- формировать текстовую сводку.

Пример ручного подсчёта:

```ars
func summarize(results):
    healthy: 0
    degraded: 0
    down: 0

    for.sync result in results:
        if result.state = 'healthy':
            healthy: healthy + 1
        elif result.state = 'degraded':
            degraded: degraded + 1
        elif result.state = 'down':
            down: down + 1

    return {
        'healthy': healthy,
        'degraded': degraded,
        'down': down
    }
```

В ARS `0.0.2`:

```ars
summary: results.group(.status).count()
```

Ручная фильтрация:

```ars
func critical_failed(results) for result in results:
    if result.critical and result.status = 'down':
        collect result
```

В ARS `0.0.2`:

```ars
critical_failed: results.where(
    .critical and .status = 'down'
)
```

Ручной отчёт:

```ars
summary: summarize(results)
exit_code: determine_exit_code(summary)
json: create_json(results, summary)
json.write('report.json', .replace)
sys.exit(exit_code)
```

В ARS `0.0.2`:

```ars
report: audit {
    'services': results
}

report.write('report.json')
report.exit()
```

---

# 21. Что не входит в ARS 0.0.2

Версия всё ещё не должна включать:

- классы;
- наследование;
- пользовательские макросы;
- ручное управление потоками;
- полноценную систему статических типов;
- генераторы общего назначения;
- веб-фреймворк;
- ORM;
- собственный SSH inventory;
- управление конфигурацией как в Ansible;
- систему плагинов;
- пакетный менеджер;
- распределённое выполнение.

Эти возможности нельзя добавлять до появления рабочего ядра.

---

# 22. Минимальная реализация версии

Для рабочего прототипа `0.0.2` достаточно реализовать:

## Синтаксис

```text
where
select
map
count
any
all
none
first
unique
sort
group
audit
parallel
```

## Стандартные типы

```text
WARN
CheckResult
AuditReport
GroupCollection
```

## Стандартные проверки

```text
ops.http
ops.tcp
ops.ping
ops.systemd
ops.disk
ops.ports
```

## Вывод

```text
.print(.table)
.print(.summary)
.write(.json)
.exit()
```

---

# 23. Критерии готовности ARS 0.0.2

Версия считается реализованной, если следующий код выполняется полностью:

```ars
use ops

#services: [
    {
        'name': 'API',
        'url': 'https://api.example.com/health'
    }
]

func inspect(services) for service in services:
    collect ops.http(
        .name: service.name,
        .url: service.url,
        .expect: 200
    )

report: audit 'Example audit' {
    'services': inspect(services)
}

failed: report.checks.where(
    .status = 'down'
)

summary: report.checks
    .group(.status)
    .count()

report.checks.print(
    .table,
    .columns: [
        'name',
        'target',
        'status'
    ]
)

report.write('report.json')
report.exit()
```

Обязательные результаты:

1. HTTP-проверки выполняются.
2. Ошибка одного узла не завершает аудит.
3. Все проверки представлены как `CheckResult`.
4. `where` корректно фильтрует результаты.
5. `group().count()` создаёт сводку.
6. `audit` определяет общий status.
7. Таблица выводится в терминал.
8. JSON записывается атомарно.
9. Процесс возвращает правильный exit code.

---

# 24. Краткая формула версии

ARS `0.0.1`:

```text
выполни операции конкурентно
и не упади при частичном отказе
```

ARS `0.0.2`:

```text
выполни операции конкурентно,
собери стандартные результаты,
автоматически проанализируй их,
создай отчёт
и верни правильный статус
```

Главное изменение версии:

> ARS перестаёт только упрощать написание циклов и начинает понимать смысл инфраструктурного аудита.

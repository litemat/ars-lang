# ARS 0.1 — черновик базового синтаксиса

**ARS — Asynchronous Resilient Scripting**

Скриптовый язык для сетевых операций, системного администрирования, автоматизации и обработки данных.

## 1. Основные принципы

1. Сетевые и системные операции являются частью языка.
2. I/O-задачи выполняются конкурентно по умолчанию.
3. Конкурентность всегда ограничена безопасным лимитом.
4. Ошибка операции становится значением `WARN`, а не немедленно завершает программу.
5. Опасные действия требуют явного флага.
6. Для одной операции существует один основной синтаксис.
7. Код должен оставаться коротким, но не двусмысленным.

---

# 2. Базовый синтаксис

## Комментарии

```ars
-- Однострочный комментарий
```

## Переменные

Присваивание выполняется через `:`.

```ars
host: 'node1.example.com'
port: 443
timeout: 500ms
```

Повторное присваивание разрешено:

```ars
page: 1
page: page + 1
```

## Константы

Символ `#` используется только при объявлении.

```ars
#servers: [
    'node1.example.com',
    'node2.example.com'
]

#default_timeout: 2s
```

После объявления константа используется как обычное имя:

```ars
print(servers)
print(default_timeout)
```

Попытка изменить ее считается ошибкой компиляции:

```ars
servers: [] -- CompileError: constant reassignment
```

## Базовые значения

```ars
enabled: true
disabled: false
nothing: null

integer: 100
decimal: 0.5

name: 'node1'
message: f'{name} is online'

ports: [22, 80, 443]
range: 1..1000
```

Диапазон `1..1000` включает оба значения.

Шаг указывается через `by`:

```ars
even_ports: 2..1000 by 2
```

## Время и размеры

В язык встроены литералы длительности:

```ars
delay: 500ms
timeout: 3s
interval: 5m
retention: 24h
```

Допустимые единицы:

```text
ms, s, m, h, d
```

---

# 3. Сравнения и логические операции

Одинарный знак `=` используется для сравнения, поскольку присваивание выполняется через `:`.

```ars
if status = 200:
    print('OK')
```

Другие операторы:

```ars
a != b
a < b
a <= b
a > b
a >= b

value in values
value not in values

condition and other
condition or other
not condition
```

Булевы значения не считаются ошибками:

```ars
online: false
```

`false`, `null`, пустой список и `WARN` — разные значения.

---

# 4. Функции

## Обычная функция

```ars
func add(a, b):
    return a + b
```

Вызов:

```ars
result: add(10, 20)
```

## Функция без явного `return`

Если функция ничего не возвращает, результатом становится `null`.

```ars
func announce(message):
    print(message)
```

## Защищенная функция

Условие после `when` является защитой функции.

```ars
func get_status(target) when target.ping():
    return target.status
```

Если условие не выполнено, функция существует, но возвращает:

```text
WARN.GuardRejected
```

Это заменяет идею `funcNotCreated`. Функция никогда не исчезает из программы в зависимости от входных данных.

Обработка:

```ars
status: get_status(target) except 'offline'
```

---

# 5. Условные конструкции

```ars
if status = 200:
    print('available')
elif status = 404:
    print('not found')
else:
    print('unexpected response')
```

Для одной короткой операции разрешена постфиксная форма:

```ars
print('online') if online
collect port if open
continue if response = null
```

Постфиксная форма не должна содержать несколько действий.

---

# 6. Циклы

## Конкурентный `for`

Обычный `for` конкурентен для I/O-операций по умолчанию.

```ars
for server in servers:
    print(server.ping())
```

Рантайм не запускает все операции одновременно. Стандартный лимит:

```text
32 конкурентные операции
```

Изменение лимита:

```ars
for server in servers, .limit: 64:
    print(server.ping())
```

Результаты `collect` по умолчанию сохраняют исходный порядок элементов.

```ars
func statuses(servers) for server in servers, .limit: 32:
    collect server.ping()
```

Даже если третий сервер ответил первым, его результат останется третьим.

Для порядка фактического завершения используется `.unordered`:

```ars
func statuses(servers) for server in servers, .limit: 32, .unordered:
    collect server.ping()
```

## Последовательный цикл

```ars
for.sync server in servers:
    print(server.ping())
```

`for.sync` используется, когда следующая итерация зависит от предыдущей или важен порядок побочных эффектов.

## Безымянный цикл

`loop` всегда последовательный.

```ars
loop 100:
    print('iteration')
```

Остановка:

```ars
break
```

Пропуск текущей итерации:

```ars
continue
```

---

# 7. Аккумулятор `collect`

Вместо `return.cycle` используется отдельное ключевое слово `collect`.

```ars
func even_numbers(numbers) for number in numbers:
    collect number if number % 2 = 0
```

Результат:

```ars
print(even_numbers(1..6))
-- [2, 4, 6]
```

`collect` добавляет значение во внутренний аккумулятор функции.

По завершении функции аккумулятор возвращается как список.

```ars
func scan(target, ports) for port in ports:
    open: target.tcp(port).open()
    collect port if open
```

Обычный `return` завершает всю функцию и отменяет незавершенные итерации:

```ars
func find_first(target, ports) for port in ports:
    return port if target.tcp(port).open()
```

При конкурентном выполнении результатом станет первый успешно завершившийся подходящий порт, а оставшиеся задачи будут отменены.

Для гарантированного поиска по порядку используется `for.sync`.

---

# 8. Модель ошибок `WARN`

`WARN` является системным значением, содержащим описание операционного сбоя.

Пример структуры:

```text
WARN {
    kind: Timeout
    operation: fetch
    target: 'api.example.com'
    message: 'Request exceeded 2s'
    cause: null
}
```

Типичные категории:

```text
WARN.Timeout
WARN.ConnectionRefused
WARN.HostNotFound
WARN.PermissionDenied
WARN.FileNotFound
WARN.KeyMissing
WARN.InvalidData
WARN.GuardRejected
WARN.ProcessFailed
```

## Распространение `WARN`

Операция над `WARN` возвращает тот же `WARN`.

```ars
response: url.fetch(.json)
users: response.data
first: users[0]
```

Если `fetch` вернул `WARN.Timeout`, следующие две строки также получат этот же `WARN`.

Программа продолжит выполнение.

## Оператор `except`

`except` перехватывает только `WARN`.

Он не реагирует на:

```text
false
null
0
''
[]
{}
```

### Значение по умолчанию

```ars
response: url.fetch(.json) except {}
status: target.ping() except false
```

### Управление циклом

```ars
response: url.fetch(.json) except continue
response: url.fetch(.json) except break
```

### Логирование

```ars
response: url.fetch(.json) except log.warn(warn)
```

Внутри правой части доступна переменная `warn`.

```ars
response: url.fetch(.json) except log.warn(
    f'{warn.kind}: {warn.target}'
)
```

### Многострочная обработка

Это не полноценный `try-catch`. Блок относится только к одной операции.

```ars
response: url.fetch(.json) except:
    log.warn(f'{url}: {warn.message}')
    continue
```

### Проверка значения

```ars
if response is WARN:
    print(response.message)
```

## Необработанные предупреждения

Необработанный `WARN` не завершает скрипт немедленно.

В конце выполнения ARS:

1. выводит сводку необработанных предупреждений;
2. возвращает ненулевой код процесса.

Пример:

```text
Completed with 3 unhandled warnings
Exit code: 1
```

Таким образом, скрипт продолжает работу, но система мониторинга не получает ложный успешный результат.

## Обработка `null`

Для `null` используется отдельный оператор `??`.

```ars
name: user.name ?? 'unknown'
```

`??` не перехватывает `WARN` или `false`.

---

# 9. Сетевые примитивы

Строка может использовать сетевые методы, если ее содержимое является допустимым адресом.

## ICMP

```ars
online: target.ping()
online: target.ping(.timeout: 1s)
```

`ping` проверяет доступность узла через ICMP. Он не проверяет TCP-порты.

## TCP

```ars
open: target.tcp(443).open()
open: target.tcp(443).open(.timeout: 500ms)
```

## UDP

```ars
response: target.udp(25565).probe(.timeout: 1s)
```

Поскольку UDP не имеет обычного состояния соединения, используется `probe`, а не `open`.

## HTTP

```ars
response: url.fetch()
response: url.fetch(.json)
response: url.fetch(.text)
response: url.fetch(.bytes)
```

Параметры:

```ars
response: url.fetch(
    .json,
    .timeout: 3s,
    .headers: {
        'Authorization': token
    }
)
```

Другие методы:

```ars
response: url.fetch(.post, .json, .body: data)
response: url.fetch(.put, .json, .body: data)
response: url.fetch(.delete)
```

HTTP-ответ является объектом:

```ars
response.status
response.headers
response.data
response.time
response.url
```

HTTP-код `404` сам по себе не является `WARN`.

```ars
response: url.fetch()

if response.status = 404:
    print('not found')
```

`WARN` возвращается только при операционном сбое:

- не найден хост;
- отказано в соединении;
- таймаут;
- ошибка TLS;
- некорректный ответ.

Для превращения HTTP-кодов ошибок в `WARN` используется `.strict`:

```ars
response: url.fetch(.json, .strict)
```

---

# 10. Маски и извлечение данных

Встроенные маски:

```text
.ip
.ipv4
.ipv6
.email
.url
.date
.num
.uuid
.mac
.domain
```

## Проверка значения

```ars
if value = .ip:
    print('valid IP')
```

Когда справа от `=` находится маска, выполняется проверка соответствия.

```ars
'192.168.1.1' = .ip
-- true

'hello' = .ip
-- false
```

## Первое совпадение

```ars
first_ip: raw_log[.ip]
```

Если совпадение отсутствует, возвращается:

```text
WARN.PatternNotFound
```

Обработка:

```ars
first_ip: raw_log[.ip] except log.warn('IP not found')
```

## Все совпадения

```ars
ips: raw_log[.ip, .all]
```

Результат:

```ars
[
    '192.168.1.15',
    '10.0.0.5'
]
```

Найденные значения являются типизированными объектами.

```ars
ip: raw_log[.ip]

print(ip.version)
print(ip.private)
print(ip.loopback)
```

## Токены строки

Обычный цикл по строке перебирает символы, а не слова.

Для слов используется `.tokens`:

```ars
func get_ips(text) for token in text.tokens:
    collect token if token = .ip
```

Но предпочтительный короткий вариант:

```ars
func get_ips(text):
    return text[.ip, .all]
```

---

# 11. Файловая система

В ARS нет восьми способов записать один файл. Используется один основной объектный синтаксис.

## Чтение

```ars
content: file_path.read(.text)
data: file_path.read(.json)
raw: file_path.read(.bytes)
```

## Создание нового файла

```ars
data.write(file_path)
```

Если файл уже существует:

```text
WARN.FileExists
```

Это защищает данные от случайного стирания.

## Добавление в конец

```ars
data.append(file_path)
```

## Атомарная замена

```ars
data.write(file_path, .replace)
```

При `.replace` данные сначала записываются во временный файл, после чего файл атомарно заменяется.

## Создание директорий

```ars
path.mkdir()
path.mkdir(.parents)
```

## Удаление

Удаление всегда требует явного флага:

```ars
path.remove(.confirm)
```

Рекурсивное удаление:

```ars
path.remove(.recursive, .confirm)
```

Без `.confirm` операция не выполнится.

---

# 12. Взаимодействие с операционной системой

## Безопасный запуск процесса

```ars
process: con.exec('ls', '-la', target)
result: process.wait
```

`con.exec` передает аргументы напрямую процессу и не использует командную оболочку.

Результат:

```ars
result.stdout
result.stderr
result.code
result.time
```

Короткая функция:

```ars
func ls(target):
    return con.exec('ls', '-la', target).wait.stdout
```

## Фоновое выполнение

Без `.wait` возвращается объект процесса:

```ars
backup: con.exec('backup-tool', target)

print('backup started')

result: backup.wait
```

Проверка состояния:

```ars
backup.running
backup.pid
backup.code
```

Остановка:

```ars
backup.stop()
backup.kill(.confirm)
```

## Использование shell

Командная оболочка допускается только явно:

```ars
result: con.shell(command, .unsafe).wait
```

Без `.unsafe`:

```text
WARN.UnsafeShellDenied
```

Пример:

```ars
command: f'ls -la {target}'
result: con.shell(command, .unsafe).wait
```

Предпочтительный вариант:

```ars
result: con.exec('ls', '-la', target).wait
```

---

# 13. Флаги и системные аргументы

Аргументы с точкой принадлежат языку или стандартной библиотеке.

Флаг без значения:

```ars
.json
.strict
.replace
.unordered
.confirm
```

Именованный аргумент:

```ars
.timeout: 2s
.limit: 32
.headers: headers
.body: data
```

Пример:

```ars
response: url.fetch(
    .post,
    .json,
    .body: payload,
    .timeout: 5s,
    .strict
)
```

Пользовательская переменная не может начинаться с точки.

---

# 14. Полные примеры

## 14.1 Проверка нескольких серверов

```ars
#servers: [
    'node1.dev.com',
    'node2.dev.com',
    'node3.dev.com'
]

func responses(targets) for url in targets, .limit: 16:
    online: url.ping(.timeout: 1s) except false

    if not online:
        log.warn(f'{url} is not available')
        continue

    response: url.fetch(.json, .timeout: 3s) except:
        log.warn(f'{url}: {warn.message}')
        continue

    collect response.data

print(responses(servers))
```

## 14.2 Проверка TCP-портов

```ars
#target: 'bad-host.com'
#ports: 1..1000

func open_ports(target, ports) for port in ports, .limit: 64:
    open: target.tcp(port).open(.timeout: 500ms) except false
    collect port if open

print(open_ports(target, ports))
```

## 14.3 Пагинация API

```ars
func vacuum(url, page_key):
    loop 100:
        response: url.fetch(.json) except break

        collect response.data

        url: response.data[page_key] except break
```

Использование:

```ars
users: vacuum(
    'https://api.example.com/users',
    'next'
)

slides: vacuum(
    'https://other.example.com/data',
    'next_slide'
)
```

Зависимые итерации используют `loop`, поэтому запросы выполняются последовательно.

## 14.4 Запись результатов

```ars
data: '192.168.1.1 - ALIVE'
file_path: 'results.txt'

data.append(file_path)
```

Создание нового файла:

```ars
data.write(file_path)
```

Атомарная перезапись:

```ars
data.write(file_path, .replace)
```

## 14.5 Получение содержимого директории

```ars
func ls(target):
    result: con.exec('ls', '-la', target).wait

    if result.code != 0:
        return WARN.ProcessFailed(
            result.stderr
        )

    return result.stdout

folder_content: ls('../') except:
    log.error(warn.message)
    return
```

## 14.6 Извлечение IP-адресов

```ars
raw_log: '''
User admin logged in from 192.168.1.15.
Failed attempt from 10.0.0.5.
'''

func get_ips(text):
    return text[.ip, .all]

print(get_ips(raw_log))
```

Первый адрес:

```ars
first_ip: raw_log[.ip] except log.warn('IP not found')
```

---

# 15. Что не входит в ARS 0.1

Первая версия не должна содержать:

- классы;
- наследование;
- макросы;
- ручные потоки;
- указатели;
- перегрузку операторов;
- GUI;
- встроенный веб-фреймворк;
- сложные обобщенные типы;
- несколько вариантов синтаксиса одной операции;
- автоматическое выполнение произвольного shell-кода.

ARS 0.1 должен уметь хорошо выполнять небольшой набор задач:

1. Проверять узлы и порты.
2. Отправлять HTTP-запросы.
3. Обходить API.
4. Парсить текст и логи.
5. Работать с файлами.
6. Запускать системные процессы.
7. Выполнять I/O-задачи конкурентно.
8. Продолжать работу после контролируемых сбоев.
9. Возвращать понятный итоговый статус процесса.

---

# 16. Короткий пример философии ARS

```ars
#nodes: [
    'node1.example.com',
    'node2.example.com',
    'node3.example.com'
]

func inspect(nodes) for node in nodes, .limit: 16:
    online: node.ping(.timeout: 1s) except false

    if not online:
        log.warn(f'{node}: offline')
        continue

    status: node
        .tcp(443)
        .open(.timeout: 500ms)
        except false

    collect {
        'node': node,
        'online': online,
        'https': status
    }

result: inspect(nodes)

result
    .to_json(.pretty)
    .write('network-report.json', .replace)
```

Главный принцип языка:

> Скрипт должен продолжать работу при ожидаемых сбоях, но никогда не должен скрывать факт их возникновения.

# Docker и Docker Compose

Практикум по FastAPI • Занятия 2, 4, 5, 6 и 10 • Команды для PowerShell

## 1. Шпаргалка на занятие

**Начните здесь.** Распакуйте архив. Откройте PowerShell в папке выбранной практики рядом с `compose.yaml`. Все команды Docker выполняйте на компьютере. Блоки ниже — отдельные операции. Не запускайте весь документ подряд.

### Первый запуск

```powershell
docker version
docker compose version
docker compose config --quiet
docker compose up --build -d
docker compose ps -a
docker compose port api 8000
```

В последней строке вы увидите адрес, например `127.0.0.1:8004`. Откройте в браузере `http://127.0.0.1:8004/docs`, подставив свой порт. Выполните GET /feeds и убедитесь, что получен каталог.

### Частые действия

| Задача | Команда |
|---|---|
| Узнать имена сервисов | `docker compose config --services` |
| Посмотреть все состояния | `docker compose ps -a` |
| Прочитать последние ошибки | `docker compose logs --tail 50` |
| Следить за API до Ctrl+C | `docker compose logs -f --tail 20 api` |
| Применить изменения Python | `docker compose up -d --build` |
| Открыть оболочку API | `docker compose exec api sh` |
| Приостановить обработку в № 2, 5, 10 | `docker compose stop worker` |
| Возобновить обработку | `docker compose start worker` |
| Проверить загрузку реальной RSS | `docker compose exec api python -m tests.smoke` |
| Остановить проект с сохранением томов | `docker compose down` |

**Важно.** Проверка tests.smoke загружает статьи. Выполняйте её после замеров. Обычный `down` оставляет именованные тома с базой. Флаг `-v` удаляет данные проекта.

### Где искать подробности

Раздел 2 — подготовка и порты. Раздел 3 — сборка и управление. Раздел 4 — журналы, терминал и тесты. Раздел 5 — FastAPI и RSS. Раздел 6 — RabbitMQ и Redis. Раздел 7 — Kafka. Раздел 8 — Prometheus и ETL. Раздел 9 — данные и резервная копия. Раздел 10 — диагностика.

## 2. Подготовка и карта сервисов

Для Windows запустите Docker Desktop в режиме Linux-контейнеров. В Linux подойдёт Docker Engine с плагином Compose. Для сборки образов и загрузки RSS нужен интернет. Python и клиенты брокеров уже есть в контейнерах. На macOS и Linux команды `docker` те же. Примеры с переменными и обработкой JSON рассчитаны на PowerShell.

### Проверка установки

```powershell
docker version
docker compose version
docker info --format '{{.OSType}}'
docker context ls
```

В первом выводе нужны разделы Client и Server. Во втором — версия Compose v2 или новее. Третья команда должна вывести `linux`. Звёздочка указывает текущий контекст Docker. Если сервер недоступен, перейдите к разделу 10.

### Как выбрать папку

В примере терминал открыт в корне распакованного архива. Замените pract_4 на нужную папку. Если уже видите compose.yaml, переход пропустите.

```powershell
Get-Location
Get-ChildItem -Name
Set-Location .\pract_4
docker compose config --services
```

Из корня можно выполнить одну команду без перехода, например `docker compose -f pract_4/compose.yaml ps -a`. В таком режиме указывайте `-f` при каждом вызове. Вернуться на уровень выше можно через `Set-Location ..`.

| Папка | API на компьютере | Сервисы кроме api | Веб-панели |
|---|---|---|---|
| pract_2 | 8002 | rabbitmq, worker | RabbitMQ 15672 |
| pract_4 | 8004 | redis | — |
| pract_5 | 8005 | kafka, topic, worker | — |
| pract_6 | 8006 | prometheus | Prometheus 9096 |
| pract_10 | 8010 | rabbitmq, extractor, kafka, topic, worker, redis, prometheus | RabbitMQ 15680, Prometheus 9100 |

На компьютере используйте `http://127.0.0.1:ПОРТ`. Внутри сети Compose действуют имена сервисов и внутренние порты, например `api:8000`, `redis:6379` и `kafka:9092`. Для контейнера адрес 127.0.0.1 указывает на него самого.

**Пример.** Запись `127.0.0.1:8004:8000` в compose.yaml направляет запрос с порта 8004 компьютера к порту 8000 контейнера API. Внешний порт можно менять независимо от внутреннего.

## 3. Сборка и управление проектом

**Образ** содержит Python, библиотеки и копию кода. **Контейнер** запускает процесс из образа. **Сервис** описывает роль контейнера в compose.yaml. **Проект Compose** объединяет сервисы одной практики, их сеть и тома. В командах Compose используйте имя сервиса, например api.

### До запуска

| Команда | Что произойдёт |
|---|---|
| `docker compose config --quiet` | Проверка YAML и связей. При успехе обычно нет вывода |
| `docker compose config` | Показ итоговых настроек. Вывод может содержать пароли |
| `docker compose pull --ignore-buildable` | Предварительная загрузка готовых образов брокеров и других зависимостей |
| `docker compose build` | Сборка локальных образов без запуска |
| `docker compose up -d --build` | Сборка, создание и запуск в фоне |
| `docker compose up` | Запуск с выводом журналов. Ctrl+C остановит сервисы |

### После изменений

Исходники копируются в образ командой COPY. Выберите строку по типу изменения.

| Что изменили | Действие |
|---|---|
| Python, каталог feeds.json, Dockerfile или requirements.txt | `docker compose up --build -d` |
| Только код worker | `docker compose up -d --build worker` |
| Порты или environment в compose.yaml | `docker compose up -d` |
| prometheus.yml после проверки синтаксиса | `docker compose restart prometheus` |
| Нужно заново создать контейнер API из текущего образа | `docker compose up -d --force-recreate api` |

Если обычная сборка не помогла, выполните `docker compose build --no-cache api`, затем `docker compose up -d api`. Это дольше. При изменении общих файлов пересоберите все Python-сервисы.

### Остановка и продолжение

- `docker compose stop` останавливает контейнеры. Команда `docker compose start` запускает их снова. К обеим командам можно добавить имя сервиса.
- `docker compose restart api` перезапускает существующий API со старым образом и настройками.
- `docker compose down` убирает контейнеры и сеть проекта. Для следующего запуска нужен `docker compose up -d`. Именованные тома сохраняются.

## 4. Журналы, терминал и тесты

### Найти ошибку

```powershell
docker compose ps -a
docker compose logs --tail 50 api
docker compose logs --since 10m --timestamps
docker compose logs -f --tail 20
```

`ps -a` показывает также завершившиеся контейнеры. Состояние running означает работающий процесс. Метка healthy появляется у сервисов с успешной проверкой здоровья. В № 5 и 10 сервис topic создаёт топик и штатно завершается с кодом 0. Для API дополнительно проверьте /health.

Команда `logs -f` продолжает выводить новые строки. Ctrl+C завершает просмотр, сервисы продолжают работать. Для наблюдения за несколькими сервисами в № 10 используйте отдельное окно в той же папке.

```powershell
docker compose logs -f --tail 30 extractor worker
```

### Выполнить команду внутри API

```powershell
docker compose exec api python --version
docker compose exec api python -m pip list
docker compose exec api python -m json.tool app/feeds.json
docker compose exec api sh
```

После последней команды вы внутри Linux-контейнера. Выполните `pwd`, `ls -la` или `ls /app/data`. Вернитесь в PowerShell командой `exit`. Правки сохраняйте на компьютере, иначе при пересоздании контейнера они исчезнут.

### Выбрать проверку

| Сценарий | Команда из PowerShell |
|---|---|
| Любая практика, RSS PostgreSQL | `docker compose exec api python -m tests.smoke` |
| Любая практика, RSS Kotlin | `docker compose exec -e FEED=kotlin api python -m tests.smoke` |
| № 4 после загрузки статей | `docker compose exec api python -m scripts.benchmark` |
| № 5, модульные тесты | `docker compose exec api python -m unittest -v` |

Успешная сквозная проверка выводит OK, ключ, число записей и ссылку. `-e` действует только для этой команды. `exec` требует работающий сервис. Для модульных тестов № 5 без запуска брокера можно создать временный контейнер из папки pract_5.

```powershell
docker compose run --rm --build --no-deps api python -m unittest -v
```

Флаг `--rm` убирает временный контейнер после завершения. `--no-deps` пропускает запуск зависимостей. Для tests.smoke нужен работающий стенд.

## 5. Проверка FastAPI и реальной RSS

**Входные данные.** Нужны запущенный проект, имя сервиса api и ключ из GET /feeds. Пример использует PostgreSQL. В PowerShell выполните блоки по порядку в одном окне. Порт определяется автоматически для текущей практики.

### Шаг 1. Найти адрес и проверить готовность

```powershell
$address = docker compose port api 8000
$api = "http://$address"
Invoke-RestMethod "$api/health"
Invoke-RestMethod "$api/feeds"
```

Если адрес пуст, проверьте состояние api. В № 4 ожидаются db и redis со значением true, а redis_fake — false. В остальных практиках /health показывает число статей. Доступность брокера проверяйте отдельно.

### Шаг 2. Запустить сбор один раз

```powershell
$feed = "postgres"
$job = Invoke-RestMethod -Method Post "$api/feeds/refresh?feed=$feed"
$job | ConvertTo-Json -Depth 6
```

| Практика | Как прочитать ответ |
|---|---|
| 2 и 10 | HTTP 202 и id задания RabbitMQ. Проверьте результат ниже |
| 4 | total_new показывает число новых строк в SQLite |
| 5 | published и records показывают число событий и координаты Kafka |
| 6 | received равно сумме saved и duplicate |

Только для № 2 и 10 выполните следующий запрос. Кратковременный 404 возможен, пока результат ещё не записан. Повторите GET через несколько секунд. При failed изучите error. В № 10 done подтверждает отправку в Kafka, запись в SQLite может ещё продолжаться.

```powershell
Invoke-RestMethod "$api/jobs/$($job.id)"
```

### Шаг 3. Сверить выходные данные

```powershell
$page = Invoke-RestMethod "$api/articles?source=$feed"
$page.items | Format-Table id, source, title
$page.items | Select-Object -First 1 | Format-List
```

Проверьте ссылку и заголовок. Если обработка ещё идёт, повторяйте чтение страницы. Новый POST поставит ещё одно задание или снова загрузит ленту. В № 5 и 10 проверьте kafka_partition и kafka_offset.

## 6. RabbitMQ и Redis

### RabbitMQ • занятия 2 и 10

Проверьте брокер и очередь из папки соответствующей практики. До первой публикации или подключения обработчика очередь может отсутствовать.

```powershell
docker compose exec rabbitmq rabbitmq-diagnostics -q ping
docker compose exec rabbitmq rabbitmqctl list_queues name messages_ready messages_unacknowledged consumers
```

Для очереди rss.refresh поле messages_ready показывает ожидающие задания, messages_unacknowledged — полученные без подтверждения, consumers — число потребителей. Те же значения доступны в RabbitMQ на порту 15672 или 15680. Логин и пароль учебного стенда — student.

**Опыт.** Выберите одну строку. Остановите потребителя, отправьте один POST из раздела 5, повторите просмотр очереди, запустите потребителя и проверьте журнал.

| Практика | Остановить | Продолжить |
|---|---|---|
| 2 | `docker compose stop worker` | `docker compose start worker` |
| 10 | `docker compose stop extractor` | `docker compose start extractor` |

В № 2 смотрите `docker compose logs --tail 30 worker`. В № 10 используйте `docker compose logs --tail 30 extractor`. При одном задании и пустой очереди Ready меняется с 0 на 1, затем возвращается к 0. Сверьте id с записью ack или failed.

### Redis • занятия 4 и 10

```powershell
docker compose exec redis redis-cli PING
docker compose exec redis redis-cli DBSIZE
docker compose exec redis redis-cli GET cache:version
docker compose exec redis redis-cli --scan --pattern 'articles:*'
```

Ожидайте PONG. DBSIZE считает все ключи текущей базы Redis. Версия может отсутствовать до первого обновления. Список ключей страниц появится после GET /articles. В № 4 получите реальный id статьи и проверьте карточку, используя переменные из раздела 5.

```powershell
$id = $page.items[0].id
Invoke-RestMethod "$api/articles/$id"
docker compose exec redis redis-cli TTL "article:$id"
```

TTL возвращает оставшиеся секунды, −1 для бессрочного ключа и −2 для отсутствующего. В № 4 и 10 дважды выполните следующую команду без обновления RSS. Новая страница обычно даёт MISS, затем HIT.

```powershell
curl.exe -sS -D - -o NUL "$api/articles?source=$feed"
```

## 7. Apache Kafka и отставание группы

Занятия 5 и 10 используют брокер kafka:9092, топик rss.articles.v1 и группу rss-writers. Клиентские программы находятся в контейнере kafka. Каждую длинную команду копируйте целиком одной строкой.

### Посмотреть топики и разделы

```powershell
docker compose logs --tail 20 topic
docker compose exec kafka /opt/kafka/bin/kafka-topics.sh --bootstrap-server kafka:9092 --list
docker compose exec kafka /opt/kafka/bin/kafka-topics.sh --bootstrap-server kafka:9092 --describe --topic rss.articles.v1
```

Найдите имя топика и PartitionCount, равный 3. Если topic завершился с ошибкой, проверьте `docker compose logs --tail 50 kafka topic`. После устранения причины повторите `docker compose up -d`.

### Проверить сообщения и позиции

После загрузки RSS следующая команда прочитает до двух записей с начала доступного журнала. Она не использует группу rss-writers. Если данных мало, чтение завершится по тайм-ауту. В журнале могут находиться статьи прошлых запусков.

```powershell
docker compose exec kafka /opt/kafka/bin/kafka-console-consumer.sh --bootstrap-server kafka:9092 --topic rss.articles.v1 --from-beginning --max-messages 2 --timeout-ms 10000 --property print.partition=true --property print.offset=true
```

Состояние основной группы проверяйте отдельной командой.

```powershell
docker compose exec kafka /opt/kafka/bin/kafka-consumer-groups.sh --bootstrap-server kafka:9092 --describe --group rss-writers
```

CURRENT-OFFSET — следующая подтверждённая позиция. LOG-END-OFFSET — позиция конца журнала. Их разность даёт LAG. Прочерк возможен до первого подтверждения в разделе.

### Опыт с накоплением событий

1. Загрузите ленту и дождитесь обработки. Запишите позиции по разделам.
2. Выполните `docker compose stop worker`. В № 10 оставьте extractor запущенным.
3. Отправьте ещё один POST. В № 10 дождитесь done. Снова посмотрите группу. Даже для уже сохранённых ссылок в Kafka появятся новые события.
4. Выполните `docker compose start worker`. Дождитесь присоединения к группе. Сверьте LAG и `docker compose logs --tail 30 worker`.

В № 5 команда `docker compose exec api python -m app.poll` один раз обходит весь каталог RSS. Добавьте `--interval 900` для паузы в 900 секунд между обходами. Завершите через Ctrl+C. Не запускайте опрос во время измерения LAG.

Только в № 5 можно исследовать распределение разделов командой `docker compose up -d --scale worker=2`. Для возврата к исходному режиму выполните `docker compose up -d --scale worker=1`.

## 8. Prometheus и итоговый ETL

### Проверка мониторинга • занятия 6 и 10

```powershell
docker compose exec prometheus promtool check config /etc/prometheus/prometheus.yml
docker compose logs --tail 30 prometheus
$promAddress = docker compose port prometheus 9090
$prom = "http://$promAddress"
$targets = Invoke-RestMethod "$prom/api/v1/targets"
$targets.data.activeTargets | Format-Table scrapeUrl, health, lastError
```

После запуска дождитесь хотя бы одного сбора. В № 6 ожидается одна цель api:8000, в № 10 — api:8000 и worker:9101. Состояние исправной цели — up. Если down, изучите lastError и журналы указанного сервиса.

После правки prometheus.yml проверьте конфигурацию командой promtool выше. При успехе выполните `docker compose restart prometheus` и проверьте цели повторно.

### Запросить измерения

Используйте переменную $api из раздела 5. Выполните запрос к /articles и подождите около пяти секунд. Первая команда читает текущие данные приложения, вторая — результаты последнего опроса Prometheus.

```powershell
curl.exe -sS "$api/metrics" | Select-String 'news_'
(Invoke-RestMethod "$prom/api/v1/query?query=up").data.result
```

В браузере откройте `http://127.0.0.1:9096/query` для № 6 или `http://127.0.0.1:9100/query` для № 10. Выражения из таблицы вводите в поле PromQL по одному.

| Где | Выражение | Что показывает |
|---|---|---|
| 6 и 10 | `sum by (status) (news_http_requests_total)` | Ответы API по коду |
| 6 после задания | `sum by (result) (news_refresh_total)` | Итоги записи статей |
| 10 | `sum by (result) (news_events_total)` | Обработанные события |
| 10 | `sum by (result) (news_cache_total)` | Попадания и промахи кеша |

### Где задержалась статья в № 10

В отдельном окне запустите `docker compose logs -f --tail 20 api extractor worker`. Отправьте один запрос из раздела 5. Сопоставьте id задания с журналом extractor, затем partition и offset публикации со строкой worker. Проверьте ссылку в GET /articles. Если записи нет, последовательно проверьте очередь, LAG и версию кеша. Счётчики после рестарта процесса начинают отсчёт заново.

## 9. Данные и резервное копирование

### Где хранятся результаты

Том articles подключён к /app/data. В № 4 файл называется rss.db, в остальных практиках — news.db. В зависимости от занятия также есть тома queue для RabbitMQ, journal для Kafka и metrics для Prometheus. Redis в этих проектах не имеет отдельного именованного тома. После пересоздания контейнера кеш может быть пустым.

```powershell
docker compose config --volumes
docker compose exec api ls -lh /app/data
docker volume ls
docker network ls
docker system df
```

Первая команда показывает логические имена томов проекта. Следующие команды со списками томов и сетей охватывают весь текущий Docker. Для подробностей подставьте имя из вывода, например `docker volume inspect pract_4_articles`.

### Сохранить копию SQLite на компьютер

Выполняйте в PowerShell при работающем api. Встроенный модуль sqlite3 создаст снимок базы. Вы получите отдельный файл с датой и временем. Команда не меняет исходные статьи.

```powershell
@'
import os, sqlite3
from pathlib import Path
src = Path(os.getenv("DATABASE_FILE", "/app/data/news.db"))
db = sqlite3.connect(src.as_uri() + "?mode=ro", uri=True)
print(db.execute("SELECT COUNT(*) FROM articles").fetchone())
out = sqlite3.connect("/tmp/articles-copy.db")
db.backup(out)
print(out.execute("PRAGMA integrity_check").fetchone())
out.close()
db.close()
'@ | docker compose exec -T api python -
```

После вывода `('ok',)` скопируйте снимок. Флаг `-T` выше отключает псевдотерминал для передачи программы через стандартный ввод. Строка с закрывающим маркером должна начинаться у левого края.

```powershell
$stamp = Get-Date -Format yyyyMMdd-HHmmss
docker compose cp api:/tmp/articles-copy.db "./articles-$stamp.db"
```

Снимок содержит SQLite. Журнал Kafka, очередь и история Prometheus в него не входят.

### Начать заново без потери работы

Остановите исходный стенд через `docker compose down`. Для нового опыта выполните `docker compose -p trial4 up -d --build`. Имя trial4 — пример для № 4. Используйте уникальное имя для каждой группы и практики. Далее повторяйте `-p trial4` во всех командах, в том числе `docker compose -p trial4 down`. Команда `docker compose up -d` без этого параметра вернёт исходный проект.

**Полный сброс.** Только если данные больше не нужны, проверьте папку, имя проекта и тома. Команда `docker compose down -v` удалит контейнеры и тома этого проекта вместе с базой. Для обычного завершения занятия используйте `docker compose down`.

## 10. Диагностика и отчёт

### С чего начать

```powershell
docker compose ls -a
docker compose ps -a
docker compose logs --tail 60
docker ps -a
docker image ls
docker stats --no-stream
```

Команды с compose ps и compose logs относятся к выбранному проекту. Остальные помогают увидеть соседние стенды, занятые порты и расход ресурсов. Для подробной справки используйте `docker compose --help` и `docker compose up --help`.

| Симптом | Что проверить и как действовать |
|---|---|
| docker не найден | Проверьте установку Docker. После установки откройте новое окно терминала |
| Cannot connect или ошибка docker_engine | Запустите Docker Desktop, дождитесь готовности и проверьте `docker version` и `docker context ls` |
| no configuration file | Проверьте `Get-Location` и наличие compose.yaml. Перейдите в папку практики |
| no such service | Сверьте имя с `docker compose config --services`. В № 4 и 6 нет worker |
| port is already allocated | Проверьте `docker ps`. В Windows найдите владельца порта через `Get-NetTCPConnection -LocalPort 8004`. Остановите свой старый стенд или смените внешний порт |
| Сервис unhealthy или restarting | Изучите журнал сервиса и зависимостей. При нехватке памяти остановите свои лишние проекты |
| API работает по старому коду | Проверьте сохранение файла и папку. Выполните `docker compose up --build -d` |
| Ошибка RSS или 502 | Проверьте URL в GET /feeds и журналы. Попробуйте kotlin. Ошибка сайта возможна и при исправном Docker |
| 202, но список пуст | В № 2 и 10 проверьте результат задания. В № 5 и 10 посмотрите LAG и логи worker |
| После запуска видны старые данные | Том сохранился. Используйте фильтр source или отдельный проект по разделу 9 |

### Собрать материалы для отчёта

```powershell
docker compose ps -a | Out-File -Encoding utf8 status.txt
docker compose logs --no-color --tail 100 | Out-File -Encoding utf8 logs.txt
```

Приложите команду, ожидаемый результат, фактическое наблюдение и короткий вывод. Проверьте файлы на наличие паролей и личных данных. После сохранения отчёта выполните `docker compose down`.

### Официальная справка Docker

[Compose CLI](https://docs.docker.com/reference/cli/docker/compose/) • [Запуск](https://docs.docker.com/reference/cli/docker/compose/up/) • [Выполнение команд](https://docs.docker.com/reference/cli/docker/compose/exec/) • [Перезапуск](https://docs.docker.com/reference/cli/docker/compose/restart/) • [Остановка и тома](https://docs.docker.com/reference/cli/docker/compose/down/)

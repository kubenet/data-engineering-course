# Подключение интернет-источников

Для занятия запустите [стенд](README.md#запуск) и перейдите в каталог pract_5. Внешние ленты требуют доступа в интернет из контейнера api. Локальная лента demo работает отдельно. Общая лента BBC исключена из списка. Идентификатор bbc теперь вернёт 422.

## Попробуйте один источник

Откройте [каталог](http://127.0.0.1:8005/feeds). В [Swagger UI](http://127.0.0.1:8005/docs) выберите POST /feeds/refresh → Try it out → feed → postgres → Execute. Сравните ссылку в records с [выборкой PostgreSQL](http://127.0.0.1:8005/articles?source=postgres). Если потребитель ещё работает, обновите выборку через несколько секунд.

То же действие в PowerShell

```powershell
$api = "http://127.0.0.1:8005"
Invoke-RestMethod "$api/feeds"
$result = Invoke-RestMethod -Method Post "$api/feeds/refresh?feed=postgres"
$result.records | Format-Table
(Invoke-RestMethod "$api/articles?source=postgres").items | Format-Table id,title,word_count
```

## 20 готовых лент

В последнем столбце можно открыть XML. Ленты подобраны по специализации без политических рубрик. Программа не классифицирует тексты по содержанию. Отдельные публикации могут пересекаться с политикой. Для строгого отбора используйте заранее просмотренные материалы.

| feed | Тема | Адрес источника |
|---|---|---|
| astronomy | Астрономия | [www.sciencedaily.com](https://www.sciencedaily.com/rss/space_time/astronomy.xml) |
| biology | Биология | [www.sciencedaily.com](https://www.sciencedaily.com/rss/plants_animals/biology.xml) |
| ocean | Океанография | [www.sciencedaily.com](https://www.sciencedaily.com/rss/earth_climate/oceanography.xml) |
| brains | Нейробиология | [www.sciencedaily.com](https://www.sciencedaily.com/rss/mind_brain/neuroscience.xml) |
| fossils | Палеонтология | [www.sciencedaily.com](https://www.sciencedaily.com/rss/fossils_ruins/paleontology.xml) |
| physics | Физика | [www.sciencedaily.com](https://www.sciencedaily.com/rss/matter_energy/physics.xml) |
| chemistry | Химия | [www.sciencedaily.com](https://www.sciencedaily.com/rss/matter_energy/chemistry.xml) |
| plants | Ботаника | [www.sciencedaily.com](https://www.sciencedaily.com/rss/plants_animals/botany.xml) |
| animals | Зоология | [www.sciencedaily.com](https://www.sciencedaily.com/rss/plants_animals/animals.xml) |
| photo | Фотография | [petapixel.com](https://petapixel.com/feed/) |
| art | Искусство | [www.thisiscolossal.com](https://www.thisiscolossal.com/feed/) |
| music | Музыкальные технологии | [cdm.link](https://cdm.link/feed/) |
| web | Веб-разработка | [www.smashingmagazine.com](https://www.smashingmagazine.com/feed/) |
| linux | Linux | [www.omgubuntu.co.uk](https://www.omgubuntu.co.uk/feed) |
| architecture | Архитектура | [www.archdaily.com](https://www.archdaily.com/rss) |
| space_news | Космические исследования | [www.sciencedaily.com](https://www.sciencedaily.com/rss/space_time/space_exploration.xml) |
| science | Наука | [nplus1.ru](https://nplus1.ru/rss) |
| postgres | PostgreSQL | [www.postgresql.org](https://www.postgresql.org/news.rss) |
| python | Python | [blog.python.org](https://blog.python.org/feeds/posts/default) |
| kotlin | Kotlin | [blog.jetbrains.com](https://blog.jetbrains.com/kotlin/feed/) |

## Добавьте 21-ю ленту

1. На сайте издателя найдите адрес RSS или Atom. При открытии должен загружаться XML с элементами item или entry. Страница со списком новостей в HTML не подойдёт.
2. Откройте [app/feeds.json](app/feeds.json). В качестве образца возьмите существующую запись space_news, показанную ниже. Вставьте её копию сразу после открывающей фигурной скобки и замените ключ, тему и URL своими значениями. Запятая в конце отделит её от следующей записи.

```text
  "space_news": {"topic": "Космические исследования", "url": "https://www.sciencedaily.com/rss/space_time/space_exploration.xml"},
```

3. Используйте уникальный короткий ключ из латинских букв, цифр и подчёркиваний, начиная с буквы. Имя demo зарезервировано. Сохраните JSON в UTF-8. Используйте доверенные публичные HTTPS-адреса. Клиент API выбирает только имя из каталога.
4. Выполните `docker compose up --build -d`. Каталог копируется в образ, поэтому одного рестарта недостаточно. Обновите Swagger и найдите новый ключ в списке.
5. Вызовите POST /feeds/refresh?feed=space_news и GET /articles?source=space_news, подставив свой ключ вместо space_news. При 422 проверьте ключ и пересборку. При 502 проверьте доступность XML и наличие записей с заголовком и абсолютной ссылкой. Смена topic меняет подпись в каталоге. В Kafka все эти статьи попадают в один топик rss.articles.v1.

## Опрос всех интернет-лент

Один проход, затем завершение

```sh
docker compose exec api python -m app.poll
```

Опрос в текущем терминале с паузой в один час после завершения каждого прохода

```sh
docker compose exec api python -m app.poll --interval 3600
```

Остановите цикл клавишами Ctrl+C. После пересоздания контейнера запустите его заново. Не запускайте несколько циклов одновременно. Учитывайте ограничения издателей на частоту запросов.

[Скрипт](app/poll.py) последовательно вызывает тот же API изнутри контейнера. Он продолжает обход после ошибки HTTP и выводит список проблемных источников. Однократный запуск при ошибках возвращает код 1. Для повторной попытки вызовите маршрут только для нужной ленты.

При исходном каталоге за проход рассматривается максимум 20 × 20 = 400 статей. published показывает число подтверждённых публикаций в Kafka, skipped — число записей из рассматриваемой части ленты, не прошедших проверку модели. Записи за пределами первых двадцати в skipped не входят. Повторный запуск снова публикует доступные записи. Уникальность ссылок проверяется при записи в SQLite.

Далее изучите [проектирование ETL](KAFKA_ETL.md).

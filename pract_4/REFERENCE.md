# Дополнительный опыт. Новая лента в Redis

1. Откройте [RSS Ars Technica](https://feeds.arstechnica.com/arstechnica/index). В документе найдите item, title и link.
2. Добавьте в [каталог](app/feeds.json) ещё одну пару ключа и объекта. Пример ниже показывает только новую пару. Отделите её запятой от соседней.

```text
"ars": {"topic": "Технологии", "url": "https://feeds.arstechnica.com/arstechnica/index"}
```

3. Выполните `docker compose up --build -d api`. Проверьте появление ars в GET /feeds.
4. Дважды запросите GET /articles?source=ars и зафиксируйте X-Cache. Затем выполните POST /feeds/refresh?feed=ars и сравните total_new с feeds[0].entries_received.
5. Снова прочитайте страницу. При добавлении новых строк версия кеша увеличилась. Запросите карточку по id из списка и сравните body_html, body_text и images. Некоторые издатели передают только краткое описание.

При ошибке 502 откройте detail и проверьте доступность адреса. Ограничение количества записей задаёт MAX_ENTRIES_PER_FEED в compose.yaml.

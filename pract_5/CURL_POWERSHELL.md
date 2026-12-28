# PowerShell. Загрузка RSS и повтор одного события

Выполняйте блоки в одном окне PowerShell. Для разобранного примера оставьте postgres. При переходе к самостоятельной части задайте science и повторите блоки с начала. Если ленту уже загрузили в Swagger, пропустите POST в первом блоке.

## 1. Загрузите ленту

```powershell
$api = "http://127.0.0.1:8005"
$feed = "postgres"
Invoke-RestMethod "$api/feeds"
$result = Invoke-RestMethod -Method Post "$api/feeds/refresh?feed=$feed"
$result.records | Format-Table link,partition,offset
```

Команда curl.exe для того же POST при необходимости

```powershell
curl.exe -i -X POST "$api/feeds/refresh?feed=$feed"
```

Используйте один способ. Каждый POST создаёт новый пакет событий.

## 2. Прочитайте выдачу

```powershell
$page = Invoke-RestMethod "$api/articles?source=$feed&limit=20&offset=0"
$page.items | Format-Table id,title,word_count,kafka_partition,kafka_offset
Invoke-RestMethod "$api/stats"
```

Если список ещё пуст, дождитесь обработки и повторите только этот блок. Параметр limit ограничивает размер страницы, offset пропускает строки в порядке убывания id. Поле count показывает размер текущей страницы.

## 3. Сформируйте повтор из реальной записи

```powershell
$row = $page.items[0]
if (-not $row.link) { throw "Сначала дождитесь загрузки статьи" }
$event = $row | Select-Object source,title,link | ConvertTo-Json -Compress
$event
$body = [System.Text.Encoding]::UTF8.GetBytes($event)
```

Для Swagger скопируйте значение $event в тело POST /events. В PowerShell используйте байты UTF-8. Ссылка уже есть в SQLite, поэтому описание при повторе можно опустить. Не пересылайте id, word_count или координаты Kafka. Модель Article отклоняет лишние поля.

## 4. Отправьте два повтора

Запишите исходное состояние группы и остановите worker по [методичке](PRACTICE.md). После остановки выполните следующий блок один раз.

```powershell
1..2 | ForEach-Object {
    Invoke-RestMethod -Method Post "$api/events" -ContentType "application/json; charset=utf-8" -Body $body
}
```

Проверьте LAG, запустите worker и сравните ответы с журналом. Для проверки исходной строки выполните `Invoke-RestMethod "$api/articles/$($row.id)"`.

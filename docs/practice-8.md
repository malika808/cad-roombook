# Practice 8 — Observability (2 балла, неделя 13)

**Задание (слайд 32):** custom metric, Logs Insights query, alarm with SNS, dashboard, tracing, budget alert.

| # | Шаг | Как сделано у нас | Что сдать |
|---|---|---|---|
| 1 | Custom metric (≤ 2 dimensions) | `RoomBook/BookingsCreated` (PutMetricData из контейнера) и EMF-метрики из Lambda (`BookingRequests`, `NotificationsSent`, `DuplicatesSkipped`), одна dimension `Service` | скрин графика |
| 2 | Logs Insights query | структурные JSON-логи везде; 2 сохранённых запроса: `RoomBook/errors-by-type` и `RoomBook/p95-latency-by-route` | текст запроса в README |
| 3 | Alarm + SNS | 4 alarm на **симптомы**: ALB 5xx, p95 latency, DLQ depth, ошибки Lambda → SNS e-mail | скрин alarm в ALARM |
| 4 | Dashboard | трафик, ошибки, задержка, насыщение + alarm widget сверху + бизнес-метрики + таблица ошибок | `observability/dashboard.json` в репо |
| 5 | Tracing | X-Ray `Tracing: Active` у всех Lambda и у state machine | скрин trace map ≥ 3 узлов |
| 6 | Budget | `roombook-baseline` (50 %, 100 %, forecast 80 %) | скрин |

## Развёртывание
Нужны стеки `roombook-prod-app` (SIS 3), `roombook-prod-messaging` (P5), `roombook-prod-serverless` (SIS 2).
```bash
cd ~/cad-roombook && git pull
./scripts/p8-deploy.sh твой@email.com      # подтверди письмо SNS!
./scripts/p8-traffic.sh                    # 60 итераций запросов в оба API + несколько ошибок
```
Подожди 3–5 минут, пока метрики дойдут. Метрику сначала публикуем, потом строим alarm (лекция: обратный
порядок — главная ошибка практики). Здесь alarm создаётся шаблоном и ждёт данных в состоянии INSUFFICIENT_DATA — это нормально.

**Dashboard JSON** экспортируется в `observability/dashboard.json`. Закоммить его:
```bash
git add observability/dashboard.json && git commit -m "Practice 8: dashboard JSON" && git push
```

## Alarm в состоянии ALARM
```bash
./scripts/p8-alarm-test.sh
```
Две вещи: (1) отправляет отравленное событие — через ~15 минут DLQ-alarm перейдёт в ALARM **по-настоящему**;
(2) сразу переводит alarm в ALARM через `set-alarm-state` — так проверяют, что уведомление доходит.
Для скриншота лучше дождаться настоящего (1).

## Скриншоты
📸 **P8-1**: CloudWatch → Dashboards → `roombook-prod-observability-roombook` (весь экран, после трафика).
📸 **P8-2**: CloudWatch → All metrics → **RoomBook** → Service → график `BookingsCreated` / `BookingRequests`.
📸 **P8-3**: Logs Insights → Saved queries → `RoomBook/p95-latency-by-route` → Run → таблица результата.
📸 **P8-4**: Alarms → DLQ alarm **In alarm** (история состояний) + письмо «ALARM: ...» в почте.
📸 **P8-5**: X-Ray / CloudWatch → **Trace map** (Client → API Lambda → DynamoDB / Step Functions) и одна трасса (timeline сегментов).
📸 **P8-6**: Budgets → `roombook-baseline-monthly` → Alerts.

## Очистка (слайд 32, шаг 8)
- Лишние дашборды не создавались; у всех наших лог-групп retention 14 дней (проверь: Log groups → колонка Retention, «Never expire» быть не должно).
- Сообщение из DLQ: SQS → DLQ → **Purge**. Alarm вернётся в OK.

## Logs Insights запросы (для README / отчёта)
```
fields @timestamp, level, errorType, msg, correlationId
| filter level in ["ERROR", "WARN"]
| stats count(*) as errors by errorType
| sort errors desc
```
```
filter msg = "request"
| stats count(*) as requests, pct(latencyMs, 95) as p95_ms, avg(latencyMs) as avg_ms by method, route
| sort p95_ms desc
```

## Вопросы на защите
- **Почему alarm на симптомы, а не на CPU?** Пользователю важны ошибки и задержка. CPU 90 % при нормальной задержке — не проблема; DLQ > 0 — всегда потерянная работа.
- **Почему dimension только Service, а не bookingId/route?** Каждая уникальная комбинация dimensions = отдельная метрика 0.30 $/мес. 500 сырых путей = 150 $/мес.
- **Зачем структурные логи?** Logs Insights фильтрует по полям (`errorType`, `route`, `correlationId`) без регулярок; correlationId связывает запросы.
- **Почему нельзя `print(event)`?** В событии API Gateway — заголовок Authorization (токен). Плюс в 10 раз больше логов и счёт.
- **EMF vs PutMetricData?** EMF — метрика из строки лога, без вызова API (в Lambda). PutMetricData — API-вызов (в контейнере проще).
- **Сколько стоит трейсинг?** 5 $ за миллион трасс, первые 100 000 в месяц бесплатно.

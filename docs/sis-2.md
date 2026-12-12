# SIS 2 — S3/CloudFront + БД + Lambda за API Gateway + Step Functions (6 баллов, неделя 8)

**Задание (силлабус в заметках к лекции 7):** S3 + CloudFront static content, RDS or DynamoDB with sensible
keys and backups, at least one part reimplemented as Lambda functions behind API Gateway, and one multi-step
operation in Step Functions. Lambda: least-privilege role, published version and alias.

## Архитектура (`diagrams/sis2-architecture.png`)
Браузер → **CloudFront** (OAC) → private **S3** (front end из Practice 3)
Браузер → **HTTP API** (API Gateway, CORS только для домена CloudFront, throttling 10 rps)
→ **Lambda `api`** (alias `live`) →
- `GET /rooms`, `GET /bookings?room=&date=`, `GET /bookings?user=`, `GET /bookings/{roomId}/{slot}` → **DynamoDB Query/GetItem**
- `POST /bookings` → запускает **Step Functions** `BookingWorkflow` (Standard):
  1. **Validate** — Lambda `validate_task` (Retry на сбои Lambda, Catch `ValidationError` → Rejected)
  2. **Reserve** — прямая интеграция `dynamodb:putItem` с `attribute_not_exists(slot)` (Catch → AlreadyBooked)
  3. **Publish** — прямая интеграция `events:putEvents`, событие `BookingCreated` (пригодится в Practice 5)

Идемпотентность: имя выполнения = `bookingId`. Если клиент повторит POST после таймаута, второй брони
не будет (`ExecutionAlreadyExists`).

## Развёртывание
```bash
cd ~/cad-roombook && git pull
./scripts/sis2-deploy.sh
./scripts/sis2-test.sh
```
`sis2-deploy.sh` упаковывает код Lambda (`aws cloudformation package` → приватный artifacts bucket),
разворачивает `roombook-prod-serverless` (`infra/serverless.yaml`, AWS SAM) и загружает front end с
настоящим URL API в `config.js`.

## Скриншоты
📸 **SIS2-1**: сайт `https://dxxx.cloudfront.net` — форма брони → «Booked ✔ ...», затем «My bookings».
📸 **SIS2-2**: вывод `sis2-test.sh` (202, повтор 202, 400, чтение брони, список выполнений, версии и alias, PITR).
📸 **SIS2-3**: Step Functions → `BookingWorkflow...` → успешное выполнение → **Graph view** (все шаги зелёные).
📸 **SIS2-4**: ещё одно выполнение, где тот же слот бронируют второй раз → путь в `AlreadyBooked`
(в форме выбери уже занятый час с другим e-mail).
📸 **SIS2-5**: Lambda → функция `...ApiFunction...` → **Aliases** → `live` → версия N; вкладка Versions.
📸 **SIS2-6**: Lambda → Configuration → Permissions → роль → её политика (только `dynamodb:GetItem/Query/...` на одну таблицу и `states:StartExecution` на одну state machine).
📸 **SIS2-7**: API Gateway → HTTP API → Routes (4 маршрута) и CORS.
📸 **SIS2-8**: DynamoDB → Bookings → Backups → Point-in-time recovery **On** (+ таблица access patterns в отчёте).

## Удаление
Почти бесплатно (всё serverless, плата только за запросы). Оставляем до конца семестра — пригодится в SIS 4.

## Вопросы на защите
- **Почему HTTP API, а не REST API?** Дешевле (1 $ / млн против 3.5 $), проще; REST-фичи (API keys, usage plans, request validation) нам не нужны.
- **Зачем version + alias?** Версия неизменяема. API вызывает alias `live`; откат = переключить alias на прошлую версию, без нового деплоя. Это основа canary-деплоя (неделя 12).
- **Почему Step Functions, а не Lambda вызывает Lambda?** Повторы, catch, видимый граф, нет оплаты за ожидание, нет двойной оплаты двух функций. Reserve и Publish вообще без кода — прямые интеграции.
- **Почему ответ 202, а не 201?** Работа идёт асинхронно в workflow; клиент опрашивает `GET /bookings/{roomId}/{slot}`.
- **Least privilege у Lambda?** У `api` — только чтение одной таблицы и старт одной state machine. Писать в таблицу может только state machine.
- **Почему Lambda здесь, а EC2 там?** Трафик маленький и неравномерный, запросы короткие, состояния нет — Lambda стоит центы и масштабируется сама. Тяжёлое долгое приложение с постоянным трафиком дешевле на EC2/Fargate.
- **Бэкапы?** DynamoDB PITR: восстановление на любую секунду за 35 дней.

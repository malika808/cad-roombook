# Practice 5 — SQS + DLQ + доменное событие + идемпотентный consumer (2 балла, неделя 9)

**Задание:** an SQS queue with a DLQ, a domain event via SNS or EventBridge, and an idempotent consumer.
**Graded against slide 22** (настройки Lambda + SQS).

## Архитектура (`diagrams/p5-messaging.png`)
Продюсеры (Step Functions из SIS 2, контейнерное API из SIS 3, или `aws events put-events`)
→ событие `BookingCreated` на default **EventBridge** bus
→ правило `source prefix "roombook." + detail-type BookingCreated` (у цели свой DLQ и retry policy)
→ **SQS** `NotificationsQueue` (DLQ после 5 попыток)
→ **Lambda consumer** → «отправляет подтверждение» ровно один раз на `bookingId`.

## Как выполнен чек-лист слайда 22
| # | Правило | Наше значение (`infra/messaging.yaml`) |
|---|---|---|
| 1 | Visibility timeout ≥ 6 × timeout функции + окно | 190 с ≥ 6 × 30 + 5 = 185 |
| 2 | maxReceiveCount ≥ 5 | 5 |
| 3 | DLQ хранит дольше источника | DLQ 14 дней, очередь 4 дня |
| 4 | ReportBatchItemFailures | включено; код возвращает `batchItemFailures` |
| 5 | Batch size и окно | 10 сообщений, окно 5 с |
| 6 | Maximum concurrency | 2 |
| + | Каждой асинхронной стрелке — DLQ и alarm | DLQ у очереди и у цели правила, 2 alarm → SNS |

**Идемпотентность** (`lambdas/src/consumer.py`): ключ дедупликации — `bookingId`. Перед действием
consumer делает conditional write в таблицу `ProcessedEvents` (`attribute_not_exists`). Если ключ уже
есть — это дубль, пропускаем. Если действие упало — удаляем ключ, чтобы повтор смог выполнить работу.
TTL удаляет ключи через 7 дней.

## Развёртывание
```bash
cd ~/cad-roombook && git pull
./scripts/p5-deploy.sh твой@email.com
```
Подтверди подписку в письме «AWS Notification - Subscription Confirmation».
📸 **P5-1**: SQS → `NotificationsQueue` → вкладка Dead-letter queue (maxReceiveCount 5) и Details (Visibility timeout 3 min 10 s).
📸 **P5-2**: Lambda → consumer → Configuration → **Triggers** → SQS: batch size 10, window 5, **Report batch item failures: Yes**, maximum concurrency 2.
📸 **P5-3**: EventBridge → Rules → правило → Event pattern и Targets (видно DLQ цели и retry policy).

## Демонстрация
```bash
./scripts/p5-demo.sh
```
**A. Дубль.** Одно и то же событие отправляется дважды. В логах consumer:
`confirmation sent` один раз и `duplicate skipped` один раз.
📸 **P5-4**: вывод части A (или CloudWatch Logs → лог-группа consumer → эти 2 строки).

**B. Отравленное сообщение** (`userId = fail@test.kz`, consumer специально падает). Через ~15 минут
(5 попыток × 190 с) сообщение в DLQ, alarm `DlqNotEmpty` → ALARM, приходит письмо.
📸 **P5-5**: SQS → DLQ → **Send and receive messages → Poll for messages** — видно сообщение.
📸 **P5-6**: CloudWatch → Alarms → DLQ alarm в состоянии **In alarm** + письмо на почте.

**Redrive:** в коде «чиним» причину (в реальности — исправление бага), затем:
SQS → DLQ → **Start DLQ redrive** (или команда из вывода скрипта). Наше тестовое сообщение снова упадёт
(fail@test.kz падает всегда) — это нормально, покажи просто, что redrive есть.

## Цена
Практически 0 (миллион запросов SQS = 0.40 $, Lambda в free tier).

## Вопросы на защите
- **Почему одно и то же событие может прийти дважды?** SQS и EventBridge дают доставку at-least-once; Lambda-ретраи; retry в Step Functions.
- **Что будет, если visibility timeout меньше времени обработки?** Сообщение снова станет видимым посреди работы, второй экземпляр обработает его повторно — дубль.
- **Зачем ReportBatchItemFailures?** Без него одно плохое сообщение возвращает в очередь весь батч, и 9 хороших обработаются снова.
- **SQS vs SNS vs EventBridge?** SQS — очередь (один потребитель тянет, буфер). SNS — push fan-out подписчикам. EventBridge — шина событий с правилами-фильтрами по содержимому, много источников/целей. У нас: EventBridge для маршрутизации, SQS для буфера и ретраев.
- **Зачем maximum concurrency?** Чтобы большой хвост очереди не открыл сотни одновременных вызовов и не «положил» базу или внешний сервис.

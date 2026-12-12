# Practice 4 — RDS Multi-AZ + DynamoDB (2 балла, неделя 6)

**Задание (слайд 34):**
1. Multi-AZ RDS instance in private subnets, through a DB subnet group and an SG-to-SG rule
2. Connect the application using an endpoint and a secret — no IPs, no passwords in code
3. One DynamoDB table with a GSI, populated and queried with Query — no Scan
4. Delete the RDS instance before you leave

**Нужно:** SIS 1 развёрнута (`./scripts/sis1-deploy.sh`), потому что приложение на EC2 будет подключаться к RDS.

## Развёртывание (~15–20 минут, Multi-AZ создаётся медленно)
```bash
cd ~/cad-roombook && git pull
./scripts/sis1-deploy.sh        # если SIS 1 была на паузе
./scripts/p4-deploy.sh
```
Что происходит:
1. Стек `roombook-prod-data` (`infra/data.yaml`):
   - DynamoDB `Bookings`: PK `roomId`, SK `slot`, GSI `ByUser` (`userId` + `slot`), on-demand, PITR включён;
   - DB subnet group из **двух private** подсетей; SG базы: 5432 **только от SG приложения**;
   - RDS PostgreSQL `db.t4g.micro`, **MultiAZ: true**, `ManageMasterUserPassword: true` — пароль создаёт
     сам RDS и хранит в Secrets Manager; шифрование, бэкапы 7 дней, `PubliclyAccessible: false`.
2. Стек приложения обновляется: `STORAGE=postgres`, `DB_HOST=<endpoint>`, `DB_SECRET_ARN=<arn>`.
   Роль инстанса получает `secretsmanager:GetSecretValue` **только на этот секрет**. ASG по одному заменяет
   инстансы (rolling update). Пароля нет ни в коде, ни в шаблоне, ни в переменных окружения.

Через ~5 минут после окончания:
```bash
./scripts/p4-evidence.sh
```
Скрипт показывает: MultiAZ=True, Standby AZ, Public=False, subnet group, правило SG с источником
`sg-...`, и что все инстансы видят одну и ту же бронь (`storage: postgres`).

📸 **P4-1**: RDS → Databases → `...` → Connectivity & security: Endpoint (DNS-имя), **Publicly accessible: No**, subnet group, VPC security group.
📸 **P4-2**: RDS → вкладка **Configuration**: Multi-AZ **Yes**; и Maintenance & backups: retention 7 days.
📸 **P4-3**: Security group базы → Inbound: TCP 5432, Source **sg-... (SG приложения)**.
📸 **P4-4**: Secrets Manager → секрет `rds!db-...` (создан RDS, Rotation включена RDS).
📸 **P4-5**: вывод `p4-evidence.sh` (особенно `"storage": "postgres"` и одинаковый список броней 4 раза).

## DynamoDB
```bash
python3 scripts/p4-dynamodb-demo.py $(aws cloudformation describe-stacks --stack-name roombook-prod-data \
  --query "Stacks[0].Outputs[?OutputKey=='BookingsTableName'].OutputValue" --output text)
```
Записывает 5 броней, показывает, что повторная бронь на тот же слот отклоняется
(`ConditionalCheckFailedException`), затем 3 шаблона доступа — все через **Query/GetItem, без Scan**,
с потреблённой ёмкостью.
📸 **P4-6**: DynamoDB → Tables → Bookings → вкладка **Indexes** (GSI `ByUser`) и **Backups** (PITR On).
📸 **P4-7**: вывод скрипта.
📸 **P4-8** (по желанию): DynamoDB → Explore items → **Query** (не Scan!) по `roomId = LIB-101`.

### Таблица шаблонов доступа (access patterns) — она же нужна в SIS 2
| # | Вопрос | Операция | Ключ |
|---|---|---|---|
| 1 | Брони комнаты на день | Query (таблица) | `roomId = X AND begins_with(slot, "2026-12-10")` |
| 2 | Все брони студента | Query (GSI `ByUser`) | `userId = X` |
| 3 | Одна бронь | GetItem | `roomId + slot` |
| 4 | Не дать забронировать занятый слот | PutItem с условием | `attribute_not_exists(slot)` |

## Удаление RDS (обязательно, лекция предупреждает)
```bash
./scripts/p4-cleanup.sh
```
Приложение возвращается на `STORAGE=memory`, затем RDS удаляется (`CreateRds=false`). Таблица DynamoDB
остаётся — она нужна для SIS 2 и SIS 3. «Stopped» RDS сам включается через 7 дней, поэтому только удаление.
Потом: `./scripts/sis1-pause.sh`.

## Цена
Multi-AZ `db.t4g.micro` ≈ 0.032 $/ч → за 3 часа ≈ 0.10 $. Оставленная на месяц ≈ 25 $ + хранилище.

## Вопросы на защите
- **Multi-AZ instance — что это?** Синхронная копия (standby) в другой AZ. При сбое RDS переключает DNS endpoint на standby за 1–2 минуты. Standby не читается.
- **Почему endpoint, а не IP?** После failover IP меняется, DNS-имя — нет.
- **Multi-AZ — это бэкап?** Нет! `DELETE` реплицируется так же, как `INSERT`. Для отката нужны automated backups / PITR.
- **Как приложение получает пароль?** Роль инстанса → `GetSecretValue` на один ARN → boto3 при старте. В коде и шаблоне пароля нет.
- **Почему DynamoDB с PK roomId / SK slot?** Ключи выбраны от вопросов (access patterns). Двойную бронь не допускает сама база условием `attribute_not_exists`.
- **Почему не Scan?** Scan читает всю таблицу и платит за каждый прочитанный элемент; Query читает только один раздел.

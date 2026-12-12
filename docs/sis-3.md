# SIS 3 — асинхронность + контейнеры + всё как код (6 баллов, неделя 11)

**Задание (слайд 32 недели 11):**

| Messaging (неделя 9) | Container (неделя 10) | As code (неделя 11) |
|---|---|---|
| SQS с DLQ и maxReceiveCount | Образ в ECR: immutable теги, lifecycle | Всё это в CloudFormation/SAM/CDK, в git |
| Доменное событие через SNS или EventBridge | ECS Fargate за ALB, **две** роли | Параметры для окружения; **нет секретов** в шаблоне |
| Идемпотентный consumer — покажи ключ дедупликации | Логи в CloudWatch с retention | README с **одной** командой деплоя |

**Тест на защите:** из чистого клона развернуть **вторую копию** под новым именем стека. Если нужен хоть
один клик в консоли — не воспроизводимо. Частые потери баллов: захардкоженные имена ресурсов; тег latest;
пароль в шаблоне; лог-группа без retention; одна роль вместо двух; ресурсы, созданные руками.

## Как это закрыто у нас
- **5 стеков, связанных через Exports/ImportValue**: `network` → `data` → `messaging` → `ecr` → `app`.
  (лекция: «two or three stacks — network, data, app — linked by exports is the sweet spot»).
- Имена стеков: `roombook-<ENV>-<часть>`. В шаблонах **нет фиксированных имён ресурсов** — CloudFormation
  генерирует уникальные, поэтому вторая копия не ломается на «already exists».
- ECS-задачи в **private**-подсетях (через NAT), ALB в public.
- Сервис публикует `BookingCreated` в EventBridge (`PUBLISH_EVENTS=1`) → очередь → идемпотентный consumer.
- Секретов нет вообще: DynamoDB и EventBridge — через task role. `cfn-lint` проходит без ошибок.

## Одна команда
```bash
cd ~/cad-roombook && git pull
ENV=prod ./scripts/sis3-deploy.sh
```
(если стеки уже есть с прошлых практик — они просто обновятся; если `roombook-prod-app` был в режиме
Practice 6 с public-подсетями, он переедет в private).

## Скриншоты
📸 **SIS3-1**: CloudFormation → список стеков `roombook-prod-*` (все *_COMPLETE).
📸 **SIS3-2**: стек `roombook-prod-network` → вкладка **Exports** (или CloudFormation → Exports).
📸 **SIS3-3**: ECS → сервис → Networking: подсети **private-a/private-b**, Public IP **Turned off**.
📸 **SIS3-4**: Task definition → две роли (execution + task) и лог-группа; Log group → Retention **2 weeks**.
📸 **SIS3-5**: ECR → immutable + lifecycle policy (вкладка Lifecycle policy).
📸 **SIS3-6**: логи consumer: бронь через сайт контейнера → `confirmation sent` с тем же `bookingId`.
📸 **SIS3-7**: GitHub-репозиторий: папка `infra/`, README с командой.

## Тест воспроизводимости (репетиция перед защитой)
```bash
cd /tmp && rm -rf rb && git clone https://github.com/GITHUB_LOGIN/cad-roombook.git rb && cd rb
ENV=defence ./scripts/sis3-deploy.sh          # ~10 минут, NAT и ALB создаются дольше всего
```
📸 **SIS3-8**: две копии стеков рядом (`roombook-prod-*` и `roombook-defence-*`) + `curl` на URL копии.
**Сразу удали копию** (две копии с NAT и ALB = двойной счёт):
```bash
ENV=defence ./scripts/sis3-destroy.sh
```
На защите начни деплой копии **в начале**, пока он идёт — отвечай на вопросы.

## Пауза между занятиями
Самое дорогое — NAT и ALB. Можно удалить только app и NAT:
```bash
aws cloudformation delete-stack --stack-name roombook-prod-app
ENV=prod bash -c 'source scripts/common.sh; deploy $P-network $INFRA/network.yaml NatMode=none'
```
Вернуть: `ENV=prod ./scripts/sis3-deploy.sh`.

## Вопросы на защите
- **Почему деплой починили в шаблоне, а не в консоли?** Ручная правка = drift: следующий деплой её перезапишет или упадёт. Правило: fix the template, not the resource.
- **Что такое change set?** Предпросмотр изменений перед применением — видно, какие ресурсы будут заменены (replacement) и удалены. `aws cloudformation deploy` создаёт и выполняет change set.
- **Почему несколько стеков, а не один?** Разный жизненный цикл: сеть меняется редко, приложение — при каждом коммите. Маленький стек = быстрый и безопасный деплой.
- **Где ключ дедупликации?** `bookingId` в `ProcessedEvents` (conditional write). Покажи `consumer.py`.
- **Почему CloudFormation, а не Terraform?** Курс разрешает CloudFormation/SAM/CDK; встроен в AWS, хранит состояние сам, умеет rollback.
- **Что с данными при удалении стека?** DynamoDB с `DeletionPolicy: Delete` (учебный режим); в production ставят `Retain`/`Snapshot`.

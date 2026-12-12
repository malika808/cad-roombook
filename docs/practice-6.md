# Practice 6 — Docker → ECR → ECS Fargate за ALB (2 балла, неделя 10)

**Задание:** image → ECR → ECS Fargate service behind an ALB. Submit the service URL, the task definition
JSON and a screenshot of healthy targets.
**Что проверяют (заметки к слайду 33):** (1) URL отвечает; (2) в task definition образ из ECR с тегом-хэшем,
**не latest**; (3) есть execution role и **отдельная** task role; (4) логи в CloudWatch; (5) скриншот target
group со статусом healthy. Дополнительно: задачи в приватных подсетях (это сделаем в SIS 3).

## Что есть в проекте
- `app/Dockerfile` — `python:3.12-slim` из **public.ecr.aws** (не Docker Hub: у всего класса один IP, лимит
  100 анонимных pull), не-root пользователь, healthcheck, gunicorn на 8080.
- `infra/ecr.yaml` — репозиторий: **IMMUTABLE** теги, scan on push, lifecycle (untagged — 1 день, хранить 10 образов).
- `infra/ecs-app.yaml` — кластер, task definition (0.25 vCPU / 0.5 ГБ), **ExecutionRole** (тянет образ,
  пишет логи) и **TaskRole** (DynamoDB, EventBridge, свои метрики), лог-группа с retention 14 дней, ALB,
  target group типа `ip`, сервис с deployment circuit breaker + rollback, авто-масштабирование по CPU.

## Развёртывание
```bash
cd ~/cad-roombook && git pull
./scripts/p6-deploy.sh
```
Скрипт: VPC (если нет — без NAT) → таблица → ECR-стек → `docker build --platform linux/amd64` →
`docker push` с тегом = **короткий SHA коммита** → сервис ECS. Режим практики (разрешён лекцией):
задачи в **public**-подсетях с публичным IP — NAT не нужен.
Сохранить task definition JSON: скрипт кладёт его в `evidence-p6-taskdef.json`
(в CloudShell: Actions → Download file → `cad-roombook/evidence-p6-taskdef.json`).

## Скриншоты
📸 **P6-1**: ECR → репозиторий → Images: тег вида `a1b2c3d4e5f6`, scan status, и Summary: Tag immutability **Immutable**.
📸 **P6-2**: ECS → Clusters → кластер → Services → сервис: 2/2 tasks Running, Deployments **Completed**.
📸 **P6-3**: Task definitions → ревизия → JSON (видно `image: ...dkr.ecr...:a1b2c3...`, `executionRoleArn`, `taskRoleArn` — разные).
📸 **P6-4**: EC2 → Target groups → Targets: 2 IP **healthy**.
📸 **P6-5**: CloudWatch → Log groups → группа сервиса → поток `api/api/...` — JSON-логи запросов.
📸 **P6-6**: браузер `http://<ALB-DNS>` (внизу «version a1b2c3...») + `curl .../api/info`.

## Удаление (лекция: забытая лаба стоит ~93 $/мес)
```bash
aws cloudformation delete-stack --stack-name roombook-prod-app
```
ECR-репозиторий оставь (хранение копеечное) — он нужен для SIS 3.

## Вопросы на защите
- **Execution role vs task role?** Execution role использует сам ECS-агент: pull из ECR, логи в CloudWatch. Task role — права нашего кода внутри контейнера (DynamoDB и т.д.). Это как instance profile у EC2, но отдельно для каждой задачи.
- **Почему не latest?** latest меняется; невозможно понять, какой код запущен, и нельзя откатиться. Тег = SHA коммита + immutable репозиторий = каждый тег навсегда один и тот же код.
- **CannotPullContainerError с timeout — что это?** Сеть, не права: задача в private-подсети без NAT/VPC endpoints. AccessDenied — это права.
- **Почему target type ip?** У Fargate задач нет инстансов: каждая задача получает свой ENI и IP в подсети (режим awsvpc).
- **Что делает circuit breaker?** Если новая ревизия не становится healthy, ECS сам откатывает сервис на прошлую рабочую.
- **Почему ECS на Fargate, а не Kubernetes (EKS)?** Control plane EKS сам стоит ~73 $/мес; Fargate не требует управлять серверами.

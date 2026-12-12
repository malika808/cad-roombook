# SIS 4 — Production discipline: pipeline + наблюдаемость + логи + стоимость (6 баллов, неделя 14)

**Требования (лекции 12–13):** automated pipeline (Practice 7); dashboards, alarms, X-Ray tracing,
structured logging and a **documented cost estimate** are graded items. Cost estimate — методом слайда 28:
каждый сервис на пути запроса → единиц на запрос → цена единицы → умножить; плюс постоянные месячные
расходы. В **своём регионе** (us-east-1). Теги `Project / Environment / Owner` → cost allocation tags →
стоимость по окружениям в Cost Explorer.
**Неделя 15:** живая демонстрация дашборда, alarm и прогон пайплайна.

## Что переиспользуем
| Требование | Откуда |
|---|---|
| Пайплайн | Practice 7 (`.github/workflows/deploy.yml`) |
| Dashboard, alarms, SNS | Practice 8 (`infra/observability.yaml`) |
| X-Ray | SIS 2 и P5 (`Tracing: Active`) |
| Структурные логи | `app/app.py` (`log()`), `lambdas/src/common.py` — JSON, correlationId, без `print(event)` |
| Оценка стоимости | `docs/cost-estimate.md` (полный расчёт), в отчёте SIS 4 |

## Новое для SIS 4
**1. Cost allocation tags.** Все стеки деплоятся с тегами `Project=RoomBook`, `Environment=prod|defence`, `Owner=malika`
(см. функцию `deploy` в `scripts/common.sh`). Активировать (один раз, под админом):
Billing and Cost Management → **Cost allocation tags** → User-defined → выбрать `Project`, `Environment`, `Owner` → **Activate**.
Теги появляются в Cost Explorer через ~24 часа.
📸 **SIS4-1**: страница Cost allocation tags (Active).
📸 **SIS4-2** (через сутки): Cost Explorer → Group by **Tag: Environment** → столбцы prod / defence.

**2. Pricing Calculator.** https://calculator.aws → Create estimate → регион **US East (N. Virginia)** →
добавь строки из `docs/cost-estimate.md` (Fargate, ALB, NAT Gateway, Lambda, API Gateway HTTP, DynamoDB
on-demand, CloudWatch, X-Ray, S3, CloudFront) → **Share** → ссылку вставь в отчёт.
📸 **SIS4-3**: итог калькулятора.

**3. Живой прогон для демонстрации (неделя 15).**
```bash
git commit --allow-empty -m "SIS 4 demo run" && git push      # пайплайн
./scripts/p8-traffic.sh                                       # трафик на дашборд
./scripts/p8-alarm-test.sh                                    # alarm
```
📸 **SIS4-4**: GitHub Actions — 2–3 зелёных run подряд.
📸 **SIS4-5**: Dashboard после трафика.
📸 **SIS4-6**: Logs Insights — по `correlationId` из заголовка `X-Correlation-Id` найти все строки одного запроса:
```
fields @timestamp, msg, route, status, latencyMs | filter correlationId = "ВСТАВЬ-ID" | sort @timestamp
```
Как получить ID: `curl -si http://<ALB>/api/rooms | grep -i x-correlation-id`.

**4. Откат (вопрос почти наверняка будет).** Сломай нарочно в ветке: в `app/app.py` route `/health` верни 500 →
push → ECS circuit breaker не дождётся healthy → откатит на прошлую ревизию; pipeline станет красным.
📸 **SIS4-7** (по желанию): ECS → Deployments → `Rollback ... circuit breaker`. Затем `git revert HEAD && git push`.

## Вопросы на защите
- **Сколько стоит система в месяц?** ~**83 $** при 100 000 запросов, из них ~79 $ — постоянные (NAT, ALB, Fargate, публичные IPv4); переменная часть ~4 $ (в основном Step Functions). Самая дорогая строка — NAT Gateway.
- **Как удешевить?** VPC endpoints вместо NAT для ECR/логов или задачи в public-подсетях; Fargate Spot; одна среда вместо двух; удалять defence-копию; Graviton (ARM).
- **Как узнаёшь о проблеме раньше пользователей?** Alarm на 5xx / p95 / DLQ → SNS e-mail; dashboard с alarm-виджетом сверху.
- **Как найти причину ошибки?** Dashboard → время → Logs Insights `errors-by-type` → correlationId → X-Ray трасса.
- **Как пайплайн защищает от плохого релиза?** Тесты и lint до деплоя; immutable SHA-тег; change set; circuit breaker с rollback; smoke test.

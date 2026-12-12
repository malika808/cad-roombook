# Cloud Application Development: что где лежит и порядок работы

## Порядок
1. `docs/00-setup.md`: аккаунт AWS, MFA, админ-пользователь, регион, GitHub, CloudShell, бюджет.
2. Дальше по неделям, каждая инструкция самодостаточна:

| # | Инструкция | Отчёт (Word) | Время | Стоимость, если сразу удалить |
|---|---|---|---|---|
| P1 | `practice-1.md` | `Practice1_IAM_...docx` | 30 мин | 0 |
| P2 | `practice-2.md` | `Practice2_EC2_AutoScaling_...docx` | 1 ч | ~0.10 $ |
| SIS 1 | `sis-1.md` | `SIS1_VPC_EC2_Architecture_...docx` | 1 ч | ~0.20 $ |
| P3 | `practice-3.md` | `Practice3_S3_CloudFront_...docx` | 30 мин | ~0 |
| P4 | `practice-4.md` | `Practice4_RDS_DynamoDB_...docx` | 1 ч | ~0.30 $ |
| SIS 2 | `sis-2.md` | `SIS2_Serverless_API_StepFunctions_...docx` | 40 мин | ~0 |
| P5 | `practice-5.md` | `Practice5_SQS_EventBridge_...docx` | 40 мин | ~0 |
| P6 | `practice-6.md` | `Practice6_ECS_Fargate_...docx` | 40 мин | ~0.10 $ |
| SIS 3 | `sis-3.md` | `SIS3_Infrastructure_as_Code_...docx` | 1 ч | ~0.30 $ |
| P7 | `practice-7.md` | `Practice7_CICD_GitHub_Actions_OIDC_...docx` | 40 мин | ~0.10 $ |
| P8 | `practice-8.md` | `Practice8_Observability_...docx` | 40 мин | ~0.10 $ |
| SIS 4 | `sis-4.md` + `cost-estimate.md` | `SIS4_Production_Discipline_...docx` | 1 ч | ~0.20 $ |

Совет по экономии времени: P5 → P6 → SIS 3 → P7 → P8 → SIS 4 удобно делать подряд за один-два вечера
и удалить всё только в конце (`ENV=prod ./scripts/sis3-destroy.sh`). Сутки работы этой связки ≈ 3 $.

## Как заполнить отчёты
В каждом отчёте стоят строки `[Insert screenshot P2-5: ...]`. Номер совпадает с 📸 в инструкции.
Вставь скриншот на место строки (Вставка → Рисунок), саму строку удали.
Проверь в отчётах: имя `Malika Rakhym`, строка «Checked by» — впиши преподавателя.
Если сделаешь что-то иначе, чем в инструкции (другой регион, не получилось HTTPS и т.п.), поправь фразу в отчёте.

## Если что-то не работает
- `ROLLBACK_COMPLETE` у стека: CloudFormation → стек → Events → первая красная строка = причина. Удали стек и запусти скрипт снова.
- Сайт на ALB не открывается сразу: подожди 3–4 минуты (установка приложения), смотри Target group → health.
- CloudFront 403: подожди 5 минут после создания; bucket публичным не делай.
- `AccessDenied` в GitHub Actions: проверь формат `sub` (practice-7.md, шаг 2).
- Счёт растёт: Billing → Bills → по сервисам; чаще всего это NAT Gateway / ALB / RDS, которые забыли удалить.

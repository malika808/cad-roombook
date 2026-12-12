# SIS 1 — Account baseline + VPC + EC2/ASG/ALB + диаграмма (6 баллов, неделя 4)

**Задание:** a documented AWS account baseline with IAM roles, MFA and a budget alert; a custom VPC with
public and private subnets across two availability zones; the application on EC2 in an Auto Scaling group
behind a load balancer; and an architecture diagram explaining every component and why it is there.
*The diagram is graded as heavily as the infrastructure.*

Диаграмма уже готова: `diagrams/sis1-architecture.png` (вставлена в отчёт).

## Что уже сделано раньше (baseline)
- MFA на root и на `malika-admin` → скриншот P1-1
- IAM роли (Practice 1) → скриншоты P1-3, P1-4
- Бюджет → скриншот SIS1-1 (`00-setup.md`, шаг 8)

## Развёртывание
```bash
cd ~/cad-roombook && git pull
./scripts/sis1-deploy.sh
```
Создаются два стека:
- `roombook-prod-network` — VPC `10.0.0.0/16`, 2 public (`10.0.0.0/24`, `10.0.1.0/24`) и 2 private
  (`10.0.10.0/24`, `10.0.11.0/24`) подсети в двух AZ, Internet Gateway, **один** NAT Gateway,
  бесплатные gateway endpoints для S3 и DynamoDB, VPC Flow Logs (только REJECT).
- `roombook-prod-app-ec2` — ALB в public-подсетях, ASG (2–4 × t3.micro) в **private**-подсетях,
  SG-to-SG правило, роль инстанса (SSM), launch template с user data.

Подожди 3–4 минуты (инстансы ставят приложение через NAT), затем:
```bash
./scripts/sis1-check.sh
```

## Скриншоты
📸 **SIS1-2**: VPC → **Resource map** твоего VPC (видно 4 подсети, 3 route tables, IGW, NAT) — самый наглядный скрин.
📸 **SIS1-3**: Route tables → public-rt → Routes: `0.0.0.0/0 → igw-...`; private-rt-a → Routes: `0.0.0.0/0 → nat-...`.
📸 **SIS1-4**: Subnets — 4 подсети, у каждой AZ (us-east-1a / us-east-1b) и CIDR.
📸 **SIS1-5**: EC2 → Instances — 2 инстанса в **разных AZ**, колонка **Public IPv4 = пусто**.
📸 **SIS1-6**: Target group → Targets: 2 healthy, разные AZ.
📸 **SIS1-7**: Security groups → SG инстансов → Inbound rules: 8080 от `sg-...` (SG ALB), а не от 0.0.0.0/0.
📸 **SIS1-8**: браузер `http://<ALB-DNS>` + вывод `sis1-check.sh` (hostname чередуется).
📸 **SIS1-9**: CloudWatch → Log groups → flow log → строки `REJECT` (появятся через ~10 минут:
это боты из интернета стучатся в ALB/NAT на закрытые порты).

## HTTPS (необязательно)
В лекции ALB с ACM-сертификатом и Route 53 требует свой домен. Если домена нет, сдаём на HTTP и
объясняем это в отчёте. Если домен есть: ACM → Request certificate → DNS validation → затем
`deploy ... CertificateArn=arn:aws:acm:...` (шаблон уже умеет HTTPS + редирект 80→443).

## Пауза / удаление
Вся SIS 1 стоит ~**77 $ в месяц**, если её оставить. После скриншотов:
```bash
./scripts/sis1-pause.sh     # удаляет ASG/ALB и NAT; VPC остаётся (бесплатно) для следующих практик
```
Вернуть всё: `./scripts/sis1-deploy.sh` (5 минут).
Перед сдачей проверь: EC2 → Elastic IPs — пусто (иначе 3.65 $/мес за каждый).

## Вопросы на защите (объясни каждую стрелку диаграммы)
- **Что делает подсеть публичной?** Только маршрут `0.0.0.0/0 → Internet Gateway` в её route table. Не название и не галочка.
- **Как инстансы в private подсети ставят пакеты?** Через NAT Gateway: исходящие соединения можно, входящие из интернета — нет.
- **Почему один NAT, а не два?** Экономия ~33 $/мес. Минус: если AZ-a упадёт, private-подсеть AZ-b потеряет выход в интернет (но ALB и уже работающее приложение продолжат работать). В production — по NAT на AZ (`NatMode=per-az`).
- **Зачем 2 AZ?** Если одна зона упадёт, ALB отправит трафик в инстанс в другой зоне, а ASG поднимет замену.
- **Зачем S3/DynamoDB gateway endpoints?** Бесплатны; трафик к S3/DynamoDB не идёт через NAT (который берёт 0.045 $/ГБ).
- **Security group vs NACL?** SG — stateful, на уровне ENI, только allow. NACL — stateless, на уровне подсети, allow+deny. Мы используем SG, NACL по умолчанию.
- **Путь запроса:** пользователь → DNS ALB → ALB (public subnets, SG 80) → target group → инстанс в private subnet (SG 8080 только от ALB) → приложение. Инстанс сам ходит в AWS API с правами своей IAM-роли.

# Practice 2 — EC2, AMI, Launch template, Auto Scaling, ALB (2 балла, неделя 3)

**Задание:** launch an EC2 instance whose user data installs your application, create a custom AMI and a
launch template from it, and place the instance into an Auto Scaling group behind an Application Load
Balancer. Prove the self-healing works: terminate an instance manually, watch the group replace it.

Работаем в **default VPC** (свой VPC будет в SIS 1). Шаблон: `infra/ec2-practice2.yaml`, один стек в два шага.

## Шаг 1. Инстанс с user data
```bash
cd ~/cad-roombook && git pull
./scripts/p2-step1.sh
```
User data (смотри в шаблоне `BuilderInstance`) делает: `dnf install git python3-pip` → `git clone` твоего
репозитория → venv + `pip install` → systemd-сервис `roombook` (gunicorn на порту 8080) → ждёт `/health`.

📸 **P2-1**: EC2 → Instances → `roombook-builder` → Status checks **2/2 passed**.
📸 **P2-2**: выдели инстанс → **Actions → Instance settings → Edit user data** (видно скрипт).

Проверка изнутри (по желанию, для понимания): EC2 → инстанс → **Connect → Session Manager** →
```bash
curl localhost:8080/api/info
sudo journalctl -u roombook --no-pager | tail
```
SSH и ключи не нужны: роль инстанса имеет `AmazonSSMManagedInstanceCore`.

## Шаг 2. Custom AMI
```bash
./scripts/p2-create-ami.sh
```
Скопируй `ami-...` из вывода (создание 3–5 минут).
📸 **P2-3**: EC2 → **AMIs** → `roombook-2026...` Status **Available**.

## Шаг 3. Launch template + Auto Scaling group + ALB
```bash
./scripts/p2-step2.sh ami-0123456789abcdef0
```
Стек обновляется: builder-инстанс удаляется, появляются Launch template (с твоим AMI), ASG (min 2, max 4,
health check type **ELB**, target tracking CPU 50 %) и ALB. В конце скрипт 6 раз вызывает `/api/info` —
**hostname чередуется**: ALB раскидывает запросы по двум инстансам.

📸 **P2-4**: EC2 → Launch templates → шаблон → вкладка Details (видно AMI ID = твой AMI).
📸 **P2-5**: Auto Scaling groups → группа → Details (Desired 2 / Min 2 / Max 4) и вкладка Instance management.
📸 **P2-6**: Target groups → Targets: **2 healthy**.
📸 **P2-7**: браузер с `http://<ALB-DNS>` (страница RoomBook, внизу «Served by ip-...») и вывод 6 вызовов `/api/info`.

## Шаг 4. Self-healing
```bash
./scripts/p2-selfheal.sh
```
Скрипт показывает инстансы, убивает один, и каждые 30 с показывает таблицу, пока ASG не поднимет замену.
📸 **P2-8**: таблица «before» и последняя «after» (новый InstanceId).
📸 **P2-9**: ASG → вкладка **Activity** — строки «Terminating ... because an instance was taken out of service» и «Launching a new EC2 instance».

## Удаление (порядок важен!)
```bash
./scripts/p2-teardown.sh
```
CloudFormation сам удаляет ASG раньше ALB. Скрипт ещё снимает регистрацию AMI и удаляет снапшот.
Если удалять руками: сначала ASG, потом ALB, потом target group, потом AMI + snapshot.

## Цена
2 × t3.micro (0.0104 $/ч) + ALB (0.0225 $/ч + LCU) ≈ **0.05 $ в час**. За 3 часа практики ~0.15 $.

## Вопросы на защите
- **Зачем AMI, если есть user data?** User data при каждом запуске ставит всё заново (минуты, зависимость от интернета и GitHub). AMI уже содержит приложение — новый инстанс готов быстрее, scale-out быстрее.
- **Health check type EC2 vs ELB?** EC2 видит только «машина жива». ELB видит «приложение отвечает на /health». С ELB группа заменит инстанс, где упал gunicorn.
- **Почему security group инстансов разрешает 8080 только от SG балансировщика?** Это SG-to-SG правило: никто из интернета не может обойти ALB.
- **Почему нет SSH и ключевой пары?** Доступ через Session Manager по IAM-роли, порт 22 закрыт.
- **Что значит stateless?** Сейчас бронирования хранятся в памяти инстанса — при замене инстанса они теряются, и два инстанса видят разные данные. Это исправляем в Practice 4 (RDS).

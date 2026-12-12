# 00. Подготовка: AWS-аккаунт, GitHub, CloudShell

Это делается **один раз** перед всеми практиками. Займёт около 40 минут.

## Что такое RoomBook

Это наш сквозной проект на весь курс: сервис бронирования учебных комнат в KBTU на один час
(комнаты `LIB-101`, `LIB-102`, `MAIN-305`, `TOLE-BI-420`, с 8:00 до 22:00).
Каждая практика добавляет к нему один слой AWS: IAM → EC2 → VPC → S3/CloudFront → RDS/DynamoDB →
Lambda/API Gateway/Step Functions → SQS/EventBridge → контейнеры → IaC → CI/CD → мониторинг.

## Шаг 1. Создать AWS-аккаунт

1. Открой https://aws.amazon.com → **Create an AWS Account**.
2. Email, имя аккаунта `malika-cad`, пароль. Нужна банковская карта (спишут и вернут ~1 $ для проверки).
3. Выбери план. Новые аккаунты (после 15.07.2025) получают **Free plan с кредитами $100–200 на 6 месяцев**.
   Этого хватит на весь курс, **если удалять ресурсы после каждой практики** (команды удаления есть в каждой инструкции).
4. Support plan: **Basic (free)**.

## Шаг 2. MFA на root-пользователя (это часть Practice 1 и SIS 1)

Root-пользователь может всё, даже закрыть аккаунт. Поэтому:

1. Войди как root → справа вверху имя аккаунта → **Security credentials**.
2. **Multi-factor authentication (MFA)** → **Assign MFA device** → имя `root-phone` → **Authenticator app**.
3. Отсканируй QR-код в Google Authenticator / Microsoft Authenticator, введи два кода подряд.
4. 📸 **Скриншот P1-1**: страница Security credentials, где видно, что MFA назначен root.

## Шаг 3. Админ-пользователь для ежедневной работы

Под root мы больше не работаем.

1. Консоль → **IAM** → **Users** → **Create user** → имя `malika-admin`.
2. Поставь галочку **Provide user access to the AWS Management Console** → **I want to create an IAM user** → свой пароль.
3. **Attach policies directly** → `AdministratorAccess` → Create.
4. Скопируй **Console sign-in URL** (вида `https://123456789012.signin.aws.amazon.com/console`).
5. Выйди из root, войди по этой ссылке как `malika-admin`.
6. Включи MFA и для `malika-admin` (IAM → Users → malika-admin → Security credentials → Assign MFA).
7. Чтобы видеть счета не под root: под root → Account → **IAM user and role access to Billing information** → Activate.

## Шаг 4. Выбрать регион

Справа вверху выбери **US East (N. Virginia) us-east-1** и **не меняй его весь семестр**.
Все цены в лекциях даны для us-east-1. Ресурсы в другом регионе «не видно», но они платные.

## Шаг 5. CloudShell — наш терминал

Все команды мы запускаем в **AWS CloudShell** (значок `>_` в верхней панели консоли).
Это бесплатный Linux в браузере, где уже есть `aws`, `git`, `python3`, `docker`.
Плюс: не нужно создавать access keys на ноутбуке — CloudShell использует права того, кто вошёл.

Проверка:
```bash
aws sts get-caller-identity
aws configure get region     # должно быть us-east-1
```

## Шаг 6. Код проекта на GitHub

Репозиторий должен быть **public**: EC2-инстансы скачивают код через `git clone` (Practice 2, SIS 1).
В репозитории нет ни одного пароля или ключа, это проверено.

На своём компьютере (нужен git):
```bash
# распакуй архив cad-roombook.zip, затем:
cd cad-roombook
git init
git add .
git commit -m "RoomBook: course project for Cloud Application Development"
git branch -M main
```
На github.com → **New repository** → имя `cad-roombook` → Public → **без** README → Create. Затем:
```bash
git remote add origin https://github.com/GITHUB_LOGIN/cad-roombook.git
git push -u origin main
```
Перед `git push` один раз выполни `./scripts/set-github-login.sh ТВОЙ_ЛОГИН`: скрипт впишет твой GitHub-логин во все шаблоны и скрипты.

## Шаг 7. Проект в CloudShell

```bash
git clone https://github.com/GITHUB_LOGIN/cad-roombook.git
cd cad-roombook
chmod +x scripts/*.sh
pip3 install --user boto3 >/dev/null     # для python-скриптов
```
Если CloudShell перезапустится, папка `~/cad-roombook` сохранится (1 ГБ домашней папки хранится).
После изменения кода на GitHub: `git pull`.

## Шаг 8. Бюджет (Week 1 + SIS 1)

```bash
./scripts/p0-baseline.sh твой@email.com
```
Бюджет присылает письма напрямую, подтверждать подписку не нужно. Проверь:
консоль → **Billing and Cost Management → Budgets** → `roombook-baseline-monthly` (10 $).
📸 **Скриншот SIS1-1**: страница бюджета с порогами 50 %, 100 % и 80 % (forecast).

## Главное правило курса

**Сделал → снял скриншоты → удалил.** Каждая инструкция заканчивается разделом «Удаление».
Дороже всего: NAT Gateway (~33 $/мес), ALB (~16 $/мес), RDS Multi-AZ (~25 $/мес). Остальное почти бесплатно.

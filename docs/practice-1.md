# Practice 1 — IAM (2 балла, неделя 2)

**Задание из лекции:** create an IAM group, user and role with least-privilege policies, enable MFA on the
root account, assume the role from the AWS CLI, and store an application secret in Secrets Manager.

## Что создаём (`infra/iam-practice1.yaml`)

| Ресурс | Имя | Что может (least privilege) |
|---|---|---|
| Группа | `roombook-p1-iam-developers` | только `sts:AssumeRole` на одну роль + CloudShell + настройка своего MFA |
| Пользователь | `malika-dev` | состоит в группе, своих политик нет |
| Роль | `roombook-p1-iam-secret-reader` | только `GetSecretValue`/`DescribeSecret` на **один** секрет. Доверяет только `malika-dev` |
| Секрет | `roombook/dev/app-secret` | пароль сгенерирован AWS, человек его не видел |

Идея: у пользователя нет прав на данные. Права живут в роли, роль выдаёт **временные** ключи на 15 минут.

## Шаги

**1.** MFA на root — уже сделано в `00-setup.md` (скриншот P1-1).

**2.** В CloudShell под `malika-admin`:
```bash
cd ~/cad-roombook
./scripts/p1-deploy.sh
```
Скопируй `Role ARN` из вывода.
📸 **P1-2**: CloudFormation → стек `roombook-p1-iam` → вкладка **Resources** (все 5 ресурсов CREATE_COMPLETE).

**3.** 📸 **P1-3**: IAM → User groups → `...-developers` → Permissions → открой inline-политику (JSON с одним `sts:AssumeRole`).
📸 **P1-4**: IAM → Roles → `...-secret-reader` → вкладки **Trust relationships** и **Permissions** (JSON).

**4.** Дай `malika-dev` пароль для консоли:
```bash
aws iam create-login-profile --user-name malika-dev --password 'Придумай-Сложный-1!' --password-reset-required
```

**5.** Открой Console sign-in URL в режиме инкогнито, войди как `malika-dev`, смени пароль.
(По желанию включи ему MFA: правой кнопкой по имени → Security credentials.)

**6.** Под `malika-dev` открой CloudShell и запусти демо (вставь свой ARN):
```bash
git clone https://github.com/GITHUB_LOGIN/cad-roombook.git && cd cad-roombook
bash scripts/p1-demo.sh arn:aws:iam::123456789012:role/roombook-p1-iam-secret-reader
```
Что увидишь по пунктам:
1. `get-caller-identity` → `...:user/malika-dev`
2. чтение секрета **AccessDenied** — у пользователя нет прав
3. после `assume-role` → `...:assumed-role/roombook-p1-iam-secret-reader/malika-practice1`
4. секрет прочитан (пароль скрыт звёздочками)
5. `aws s3 ls` → **AccessDenied** — роль умеет только одно

📸 **P1-5**: весь вывод `p1-demo.sh` (можно 2 скриншота).

**7.** 📸 **P1-6**: Secrets Manager → `roombook/dev/app-secret` → Overview (без нажатия Retrieve secret value).

**8.** (По желанию) CloudTrail → Event history → фильтр Event name = `AssumeRole` — видно session name `malika-practice1`.

## Удаление
Ничего из этого не тарифицируется почасово. Секрет стоит 0.40 $/мес. После оценки:
```bash
aws iam delete-login-profile --user-name malika-dev
aws cloudformation delete-stack --stack-name roombook-p1-iam
```
(если включала MFA для malika-dev, сначала удали MFA-устройство в консоли)

## Вопросы на защите
- **Чем роль отличается от пользователя?** У пользователя постоянная личность и (возможно) долгоживущие ключи. Роль не имеет пароля и ключей; кто её принимает, получает временные ключи через STS.
- **Где здесь least privilege?** Пользователь может только принять одну роль; роль может только прочитать один секрет. Проверено двумя AccessDenied.
- **Зачем Secrets Manager, а не .env?** Пароль не попадает в код и git, доступ к нему управляется IAM и пишется в CloudTrail, его можно ротировать.
- **Зачем MFA на root?** Root нельзя ограничить политиками; украденный пароль root = потеря аккаунта.
- **Почему мы работаем в CloudShell?** Не создаём access keys на ноутбуке — по правилу курса никаких долгоживущих ключей.

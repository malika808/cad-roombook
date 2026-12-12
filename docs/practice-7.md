# Practice 7 — CI/CD: GitHub Actions + OIDC (2 балла, неделя 12)

**Задание:** a pipeline that builds, tests and deploys your application on every push (CodePipeline +
CodeBuild, or GitHub Actions with OIDC). Submit: repo link, a green run, and your trust policy or buildspec.
**Слайд 32:** target — твой SIS 3 ECS-стек через его CloudFormation-шаблон; evidence — зелёный run от push
и **новая ревизия task definition с тегом образа = SHA коммита**.

## Как устроено
`.github/workflows/deploy.yml`:
1. **test** (на каждый push и pull request): `pytest` приложения и Lambda + `cfn-lint` всех шаблонов.
   Тесты идут **до** получения AWS-доступа: упавший тест не трогает аккаунт.
2. **deploy** (только push в main, environment `production`):
   OIDC-токен GitHub → `sts:AssumeRoleWithWebIdentity` → временные ключи на 1 час →
   `docker build` + `push` с тегом `${{ github.sha }}` → `aws cloudformation deploy` шаблона `infra/ecs-app.yaml`
   с `ImageTag=<sha>` через CloudFormation execution role → smoke test: ждёт, пока `/api/info` вернёт новый `version`.

`infra/github-oidc.yaml`:
- OIDC provider `token.actions.githubusercontent.com`, audience `sts.amazonaws.com` (thumbprint больше не нужен);
- **DeployRole**: trust policy проверяет `aud` и `sub = repo:GITHUB_LOGIN/cad-roombook:environment:production`.
  Права: push только в `roombook-*` ECR, change sets только на стеки `roombook-*`, `iam:PassRole` только на exec role;
- **CfnExecutionRole**: её использует сам CloudFormation (PowerUser + IAM только для ролей `roombook-*`).

**Никаких access keys в GitHub.** В GitHub хранятся только *variables* (ARN и имена — не секреты).

## Шаги
**1.** SIS 3 должна быть развёрнута (`ENV=prod ./scripts/sis3-deploy.sh`).

**2.** Узнай формат `sub` своего репозитория. Лекция: репозитории, созданные **после 15 июля 2026**,
используют неизменяемый формат `repo:owner@ID/repo@ID`. Твой репозиторий новый, так что проверь:
```bash
curl -s https://api.github.com/users/GITHUB_LOGIN | grep '"id"'          # OWNER_ID
curl -s https://api.github.com/repos/GITHUB_LOGIN/cad-roombook | grep -m1 '"id"'   # REPO_ID
```
**3.** Создай роли:
```bash
./scripts/p7-setup.sh OWNER_ID REPO_ID     # для нового формата
# ./scripts/p7-setup.sh                    # если GitHub шлёт классический формат
```
Скрипт выведет 5 значений.

**4.** GitHub → репозиторий → **Settings → Environments → New environment** → `production`.
**Settings → Secrets and variables → Actions → вкладка Variables → New repository variable** — 5 штук:
`AWS_REGION`, `DEPLOY_ROLE_ARN`, `CFN_EXEC_ROLE_ARN`, `ECR_REPO_URI`, `STACK_PREFIX`.

**5.** Сделай любое изменение и push, например в `app/app.py` поменяй текст `Book a study room for one hour.`:
```bash
git commit -am "Practice 7: first pipeline run" && git push
```
**6.** GitHub → **Actions** → run → test ✅ → deploy ✅ (5–8 минут: ECS ждёт, пока новая ревизия станет healthy).

Если deploy падает на `Not authorized to perform sts:AssumeRoleWithWebIdentity` — неверный `sub`.
Лекция: *check your real sub before debugging anything else*. Перезапусти `p7-setup.sh` с другим форматом.

## Скриншоты
📸 **P7-1**: GitHub Actions — зелёный run (оба job), видно commit message и что запущен событием **push**.
📸 **P7-2**: лог шага «Build and push» (тег = полный SHA) и «Smoke test» (`version=<sha>`).
📸 **P7-3**: ECS → Task definitions → новая ревизия → image `...:<тот же SHA>`.
📸 **P7-4**: IAM → Roles → `roombook-github-deploy` → **Trust relationships** (JSON с aud и sub).
📸 **P7-5**: GitHub Settings → Variables (видно, что секретов нет).
Ссылка на репозиторий: `https://github.com/GITHUB_LOGIN/cad-roombook`.

## Вопросы на защите
- **Почему OIDC лучше access keys в GitHub Secrets?** Ключи живут вечно, их можно украсть из логов/форка. OIDC-ключи временные (1 час), выдаются только конкретному repo + environment.
- **Что проверяет trust policy?** `aud` = sts.amazonaws.com (токен предназначен AWS), `sub` = наш репозиторий и environment production. Без `sub` любой репозиторий GitHub мог бы принять роль — IAM теперь запрещает такую роль создать.
- **Зачем отдельная CloudFormation execution role?** Пайплайну не нужны права на все ресурсы — только «запустить change set». Сами изменения делает CloudFormation от своей роли.
- **Как откатиться?** ECS circuit breaker откатит неудачный деплой сам; ручной откат = git revert → push (образ старого SHA уже лежит в ECR).
- **Почему тесты до AWS-доступа?** Упавший тест не должен ничего трогать в аккаунте; PR из форка вообще не получает доступ.

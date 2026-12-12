# Practice 3 — S3 + CloudFront (2 балла, неделя 5)

**Задание:** private bucket; front end published through CloudFront with OAC, HTTPS only; Block Public
Access stays on. A presigned URL for a private object: show it working, then show it expired.

**Как оценивают (из заметок к слайдам):** 0.5 — versioning + lifecycle JSON; 1.0 — CloudFront отдаёт
сайт по HTTPS с OAC, bucket приватный (в bucket policy есть условие `AWS:SourceArn`, BPA включён);
0.5 — presigned URL. **Публичный bucket = 0 баллов**, даже если сайт работает.

## Развёртывание
```bash
cd ~/cad-roombook && git pull
./scripts/p3-deploy.sh
```
Стек `roombook-prod-site` (`infra/static-site.yaml`):
- `SiteBucket` — private, BPA все 4 галочки, versioning, SSE-S3, lifecycle (старые версии → Standard-IA
  через 30 дней, удаление через 90, незавершённые multipart-загрузки — через 7);
- `FilesBucket` — второй private bucket для файлов, которые отдаются только presigned-ссылками;
- CloudFront с **OAC** (SigV4), `redirect-to-https`, кэш-политика CachingOptimized, security headers;
- bucket policy: читать может **только** `cloudfront.amazonaws.com` с `AWS:SourceArn` = этот distribution,
  плюс запрет любых запросов без TLS.

Создание CloudFront занимает 3–5 минут. Скрипт загружает `frontend/` и проверяет:
1. `http://` → 301 на `https://`
2. второй запрос того же файла → заголовок `x-cache: Hit from cloudfront`
3. прямой запрос в S3 → **403**
4. BPA, versioning, lifecycle (lifecycle сохраняется в `evidence-p3-lifecycle.json`)

📸 **P3-1**: S3 → SiteBucket → Permissions: Block public access **On** (все 4) и Bucket policy (видно `AWS:SourceArn`).
📸 **P3-2**: S3 → SiteBucket → Properties: Bucket Versioning **Enabled**; Management → Lifecycle rule.
📸 **P3-3**: CloudFront → distribution → Origins: Origin access = **Origin access control** + вкладка Behaviors (Redirect HTTP to HTTPS).
📸 **P3-4**: браузер `https://dxxxx.cloudfront.net` — страница RoomBook (замок в адресной строке).
📸 **P3-5**: вывод скрипта: 301, `Hit from cloudfront`, 403 напрямую из S3.

## Presigned URL
```bash
python3 scripts/p3-presigned.py $(aws cloudformation describe-stacks --stack-name roombook-prod-site \
  --query "Stacks[0].Outputs[?OutputKey=='FilesBucketName'].OutputValue" --output text) 60
```
Скрипт кладёт `private/room-rules.txt`, показывает: обычная ссылка → **403**; presigned → **200** и текст;
ждёт 65 с; та же presigned → **403 Request has expired**.
📸 **P3-6**: весь вывод скрипта. Можно дополнительно открыть presigned-ссылку в браузере до и после истечения.

> Ловушка из лекции: ссылка, подписанная временными ключами роли, умирает вместе с сессией, даже если
> `ExpiresIn` больше. В CloudShell под своим пользователем этого не будет.

## Удаление
**Не удалять!** Лекция: «SIS 2 builds on today's bucket and distribution. Keep them». Стоимость ~0.
Удаление в конце семестра — `scripts/sis3-destroy.sh` (сначала очищает все версии объектов).

## Вопросы на защите
- **OAC vs публичный bucket website?** Website endpoint требует публичный bucket и не умеет HTTPS. С OAC bucket закрыт, CloudFront подписывает запросы SigV4, а bucket policy пускает только наш distribution.
- **Почему CloudFront даёт 403, как чинить?** По чек-листу: ключ (имя файла / default root object), origin (правильный bucket, OAC привязан), bucket policy (ARN distribution). Никогда — делать bucket публичным.
- **Зачем versioning?** Можно восстановить перезаписанный/удалённый файл. Lifecycle не даёт старым версиям копиться бесконечно.
- **Почему config.js не кэшируется?** В нём URL API; после деплоя он должен обновиться сразу. Остальные файлы кэшируются, а после деплоя делаем invalidation.
- **Presigned URL — кто его подписал?** Мои IAM-права. Ссылка даёт ровно один `GetObject` на один ключ до истечения срока.

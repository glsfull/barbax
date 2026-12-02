# Пакет внедрения SEO для barbax.ru (issue #3)

Всё, что меняет сайт, собрано в этой папке и применяется одной командой `deploy.py`. Ядро ocStore не меняется:
только событие (`oc_event` + один контроллер), SQL к таблицам описаний, `robots.txt` и блок в `.htaccess`.
Перед любыми изменениями скрипт **сам делает полный бэкап** (файлы + БД) в `backup/YYYY-MM-DD/` — без
завершённого бэкапа он ничего не меняет.

> Состояние на 01.12.2026: пакет проверен на копии ocStore 3.0.3.7 + MySQL 5.7 (`tests/`), но на barbax.ru
> **не применён** — FTP-логин из задачи отвечает `530 Login incorrect` (проверено и после комментария владельца:
> данные совпадают со скриншотом, аккаунт, видимо, не создан). Владелец разрешил обойтись без бэкапа, но скрипт
> всё равно снимает его сам: из бэкапа работает `rollback`. Подробности — в `SEO_REPORT_FINAL.md`.

## Состав

| Файл | Что делает |
|---|---|
| `upload/catalog/controller/extension/barbax/seo.php` | Обработчики событий: canonical (категории, пагинация, бренды, статьи), `noindex,follow` для поиска/сравнения/списка производителей, «— страница N» в title, текст категории только на 1-й странице, alt (= H1) для картинок без alt в тексте категорий и статей, мета и H1 для «Контактов» и «Акций», мета-шаблон Title/Description для новых товаров и разделов с пустыми мета-полями, текущие цена и наличие во фразе «Цена N ₽, …» мета товаров, JSON-LD (Organization, WebSite+SearchAction, Store/LocalBusiness, ItemList, FAQPage), чистка `sitemap.xml` от повторов |
| `sql/01_events.sql` | Регистрирует 13 событий `barbax_seo` в `oc_event` |
| `sql/02_categories.sql` | Title/Description/H1 + SEO-текст + FAQ для 134 категорий (разделы, серии, цвета) |
| `sql/03_products.sql` | Title/Description/H1 + описание + FAQ для 1089 товаров |
| `sql/04_information.sql` | Мета (и текст для «Оплата и доставка», «О компании») 7 информационных страниц |
| `sql/05_articles.sql` | 13 статей блога как информационные страницы с ЧПУ в корне сайта `/<slug>` (например, `/kak-podklyuchit-dimmer`) |
| `sql/06_settings.sql` | Мета главной (`config_meta_title/description`) и мета «Контактов»/«Акций» (`barbax_seo_route_meta`) |
| `content/home.html` | SEO-блок главной (заменяет HTML-модуль главной с текстом «Интернет-магазин электрики, розеток…») |
| `upload/robots.txt` | robots.txt с секцией для Яндекса и Clean-param |
| `htaccess/barbax_seo.conf` | 301 на одно зеркало `https://barbax.ru`, 14 редиректов (12 старых 404 + `/werkel`, `/werkel-official`), gzip, Expires |
| `ci_run.py`, `ci_send_creds.py`, `../.github/workflows/beget-deploy.yml` | Запуск `deploy.py` на раннере GitHub с доступами, переданными зашифрованным комментарием (раздел «Запуск через GitHub Actions») |
| `tools/barbax_db_tool.php` | Временный помощник для SQL/дампа: загружается под случайным именем, принимает только запросы с одноразовым токеном (в файле хранится лишь SHA-256), пароль БД берёт из `config.php` сайта, удаляется в конце |

Все SQL идемпотентны и привязаны к SEO-ключу (`oc_seo_url.keyword`), а не к числовым id: повторный запуск ничего
не ломает. Файлы `sql/02–06`, `content/home.html`, `htaccess/`, `upload/robots.txt`, `01_events.sql` —
**сгенерированные**, правьте источники:
`experiments/seo_audit/pages_seo.py` (тексты/мета → SQL, `pages_seo.csv`) и `experiments/seo_audit/deploy_files.py`
(события, robots, .htaccess).

## Запуск

Доступы — только через переменные окружения (в аргументах и логах их нет):

```bash
export BARBAX_FTP_HOST=...  BARBAX_FTP_USER=...  BARBAX_FTP_PASS=...
# необязательно: BARBAX_FTP_TLS=1 (FTPS), BARBAX_FTP_PORT, BARBAX_FTP_ROOT (корень сайта на FTP),
#                BARBAX_SITE (по умолчанию https://barbax.ru), BARBAX_BACKUP_DIR (по умолчанию ./backup)

python3 -I deploy/deploy.py plan            # офлайн: проверить пакет и показать все шаги
python3 -I deploy/deploy.py check           # вход по FTP, поиск корня сайта, версии PHP/MySQL (без изменений)
python3 -I deploy/deploy.py backup          # файлы + дамп БД -> backup/YYYY-MM-DD/ (manifest.json с SHA-256)
python3 -I deploy/deploy.py deploy --dry-run  # бэкап + отчёт, без изменений
python3 -I deploy/deploy.py deploy --essential  # быстрый бэкап: robots.txt, .htaccess, seo.php и вся БД
python3 -I deploy/deploy.py deploy          # бэкап, затем seo.php, SQL 01–06, главная, robots.txt, .htaccess, кэш, проверка
python3 -I deploy/deploy.py verify          # HTTP-проверка живого сайта по pages_seo.csv и sitemap.xml
python3 -I deploy/deploy.py rollback [--db] [--from YYYY-MM-DD]
```

Порядок `deploy`: бэкап → загрузка `seo.php` → SQL 01–06 (пакетами ≤ 400 КБ) → HTML главной → `robots.txt` →
блок `.htaccess` (если после него главная отдаёт 500 — блок сразу снимается) → очистка кэша ocStore →
`verify`. `rollback` возвращает `robots.txt`, снимает блок `.htaccess`, удаляет `seo.php` и события; с `--db`
загружает дамп БД из бэкапа (по умолчанию — самый ранний, сделанный до первого внедрения).

Полный бэкап файлов идёт по FTP примерно 1 файл в секунду: на раннере GitHub за 150 минут скопировано около 6500
файлов (0,8 ГБ) из всего сайта. Для отката пакета нужны только файлы, которые он меняет, и дамп БД, поэтому через
GitHub Actions используется `--essential`. Полную копию сайта (картинки, тема, модули) делайте в панели Beget
(«Резервное копирование»), если она нужна.

Бэкап исключает `image/cache` и `system/storage/cache` (пересоздаются автоматически); `--include-cache` —
сохранить и их. Папка `backup/` в `.gitignore`: дампы с данными покупателей в репозиторий не попадают.

### Запуск владельцем со своего компьютера

Если сервер, где запускается агент, не может подключиться к Beget, пакет можно применить с любого компьютера,
с которого открываются barbax.ru и FTP Beget. Нужен только Python 3.8+: скрипт использует лишь стандартную
библиотеку, PHP и MySQL на компьютере не нужны.

1. Скачать репозиторий: GitHub → **Code → Download ZIP** и распаковать архив. Нужна вся папка, потому что `verify`
   читает `pages_seo.csv` из корня.
2. В панели Beget → FTP проверить, что аккаунт для `/barbax.ru/public_html/` создан (кнопка «Добавить» нажата) и
   пароль известен.
3. Выполнить из корня распакованной папки:

   Windows (PowerShell):
   ```powershell
   $env:BARBAX_FTP_HOST="dmzacksc.beget.tech"; $env:BARBAX_FTP_USER="<логин FTP>"; $env:BARBAX_FTP_PASS="<пароль FTP>"
   py -3 -I deploy/deploy.py check
   py -3 -I deploy/deploy.py deploy
   ```
   macOS / Linux:
   ```bash
   export BARBAX_FTP_HOST=dmzacksc.beget.tech BARBAX_FTP_USER='<логин FTP>' BARBAX_FTP_PASS='<пароль FTP>'
   python3 -I deploy/deploy.py check && python3 -I deploy/deploy.py deploy
   ```
4. `deploy` сам снимает бэкап в `backup/YYYY-MM-DD/`, вносит изменения и в конце запускает `verify`. Если что-то
   пошло не так: `deploy.py rollback --db`. Вывод скрипта паролей не содержит, его можно приложить к задаче целиком.

### Запуск через GitHub Actions (так пакет был внедрён)

Сервер агента не подключается к сети Beget, а раннеры GitHub подключаются (`.github/workflows/beget-connectivity.yml`).
Секретов в репозитории нет, поэтому доступы передаются на каждый запуск отдельно и только в зашифрованном виде:

1. Изменить и запушить `deploy/ci_request.txt` (или нажать **Run workflow** у `beget-deploy`). Запуск проходит
   тесты пакета, создаёт одноразовую пару ключей RSA-3072 и публикует открытый ключ артефактом `barbax-pubkey`.
   Закрытый ключ остаётся только на раннере этого запуска.
2. На своём компьютере (нужны `gh` и `openssl`):
   ```bash
   export BARBAX_FTP_HOST=dmzacksc.beget.tech BARBAX_FTP_USER='<логин FTP>' BARBAX_FTP_PASS='<пароль FTP>'
   python3 -I deploy/ci_send_creds.py <RUN_ID> "deploy --essential --dry-run" "deploy --skip-backup"
   ```
   Скрипт шифрует `{host, user, password, commands, backup_key}` открытым ключом запуска (RSA-OAEP-SHA256) и
   публикует шифротекст комментарием `barbax-creds run=<RUN_ID> …` в PR. Принимаются только комментарии авторов из
   `BARBAX_ALLOWED_AUTHORS` и только команды `check`, `backup`, `deploy`, `verify`, `rollback`, `plan` с известными
   флагами.
3. Раннер расшифровывает комментарий, удаляет закрытый ключ (комментарий больше нельзя расшифровать), маскирует
   логин, пароль и ключ бэкапа в логе (`::add-mask::`) и выполняет команды `deploy.py`.
4. Бэкап загружается артефактом `barbax-backup-encrypted`: tar.gz, зашифрованный AES-256-CBC (PBKDF2, 200 000
   итераций) ключом из `backup/keys/<RUN_ID>.key` (есть только у оператора, в `.gitignore`). Расшифровать:
   ```bash
   gh run download <RUN_ID> --repo glsfull/barbax --name barbax-backup-encrypted --dir /tmp/b
   python3 -I deploy/ci_send_creds.py decrypt-backup <RUN_ID> /tmp/b/backup.tar.gz.enc   # -> backup/YYYY-MM-DD/
   ```
   Существующая папка не перезаписывается: копия с тем же именем ляжет в `backup/YYYY-MM-DD-run<RUN_ID>/`.
   Артефакт хранится 90 дней (запуски до 02.12.2026 06:30 UTC — 30 дней).
5. Откат через Actions. Новый раннер пуст, а `rollback` читает `backup/<дата>/`, поэтому ключ бэкапа нужного запуска
   передаётся вместе с доступами: раннер скачивает его зашифрованный артефакт, расшифровывает в `backup/` и только
   потом выполняет команды.
   ```bash
   python3 -I deploy/ci_send_creds.py <RUN_ID> --restore 46822493880 "rollback --db --from=2026-12-02"
   ```
   46822493880 — запуск, который сделал бэкап до первого внедрения (ключ — `backup/keys/46822493880.key` у оператора).

## Перед внедрением

1. При повторном внедрении через несколько месяцев пакет стоит пересобрать на свежем обходе: тексты категорий
   перечисляют товары и диапазоны цен на дату обхода (01.12.2026). Фразу «Цена N ₽, <наличие>.» в мета товаров
   `seo.php` и так на каждом запросе заменяет текущей ценой (спеццена, налог как в карточке) и наличием.
   ```bash
   W=/tmp/barbax_src
   python3 -I experiments/seo_audit/crawl.py $W
   python3 -I experiments/seo_audit/extract.py $W $W/audit.jsonl
   python3 -I experiments/seo_audit/build_doc.py $W/audit.jsonl .   # тексты -> $W/pages.json
   python3 -I experiments/seo_audit/pages_seo.py $W && python3 -I experiments/seo_audit/deploy_files.py
   python3 -I experiments/seo_audit/test_quality.py /tmp/barbax_src/pages.json
   ```
2. Проверить факты в статьях блога (список — `SEO_REPORT_FINAL.md`, раздел «Что нужно проверить владельцу»).
3. Beget: PHP 5.6+ (сейчас 7.3.33; ocStore 3.0.3.7 поддерживает до 7.4), `.htaccess` обрабатывается Apache за nginx — правило зеркала учитывает
   `X-Forwarded-Proto`, чтобы не было цикла редиректов.

## Тесты (без доступа к сайту)

```bash
python3 -I deploy/tests/deploy_unit_test.py                       # разбиение SQL, пакеты, слияние .htaccess
php deploy/tests/seo_event_test.php                               # обработчики событий на заглушках ocStore
BARBAX_SITEMAP_SAMPLE=/tmp/barbax_src/sm_sitemap_xml_.xml php deploy/tests/seo_event_test.php  # + реальный sitemap
python3 deploy/tests/deploy_integration_test.py <ocStore>/upload/install/opencart.sql
```

Интеграционный тест поднимает MySQL 5.7 в Docker, PHP-сервер и локальный FTP, ставит схему ocStore 3.0.3.7 с
товарами/категориями из `pages_seo.csv` и проходит весь цикл: `backup` → `deploy` (дважды — проверка
идемпотентности) → проверки страниц через PHP → `rollback --db`. Лог: `experiments/logs/deploy_integration_test.log`.

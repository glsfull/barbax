# Журнал изменений SEO barbax.ru (issue #3)

Формат: **объект (файл / таблица / URL) → было → стало → зачем**. Ссылки на справку Яндекса и Google по каждому
решению собраны в `SEO_SOURCES.md`, исходные данные — в `SEO_AUDIT.md`.

> **Статус на 01.12.2026: ни одно изменение на barbax.ru пока не применено.** FTP-логин из задачи отвечает
> `530 Login incorrect`, поэтому нельзя ни сделать бэкап, ни загрузить пакет (а без бэкапа задача запрещает
> что-либо менять). Все изменения собраны в пакет `deploy/`. Пакет проверен на копии ocStore 3.0.3.7 + MySQL 5.7:
> бэкап → внедрение дважды → откат, лог — `experiments/logs/deploy_integration_test.log`. На сайт пакет ставится
> одной командой: `python3 -I deploy/deploy.py deploy`, она сначала сама делает бэкап в `backup/YYYY-MM-DD/`
> (см. `deploy/README.md`). После внедрения добавьте в журнал строку с датой, именем папки бэкапа и выводом
> `deploy.py verify`.

Построчный журнал по страницам (5080 записей: URL → таблица → поле → было → стало → зачем) — в
`data/seo_changelog_pages.csv`. Его создаёт скрипт `experiments/seo_audit/changelog.py`: «было» берётся из обхода
живого сайта (`data/pages_audit.csv`), «стало» — из пакета (`pages_seo.csv`).

## Журнал внедрений

| Дата | Что | Бэкап | Результат |
|---|---|---|---|
| 01.12.2026 | Попытка входа по FTP для бэкапа | — | `530 Login incorrect`, изменений нет |
| — | `deploy.py deploy` | `backup/YYYY-MM-DD/` | заполнить после внедрения |

## 1. Файлы (через FTP; ядро ocStore не меняется)

| Объект | Было | Стало | Зачем |
|---|---|---|---|
| `catalog/controller/extension/barbax/seo.php` (новый) | файла нет | контроллер событий `barbax_seo` (описание ниже, раздел 3) | Всё, чего нет в админке ocStore (canonical категорий, пагинация, JSON-LD, чистка sitemap), делается без правки ядра и темы. Удаляется командой `rollback` |
| `robots.txt` | одна секция `User-agent: *`; `Allow: *.css` и т. п. без ведущего `/`; маршруты `blog/` и `product/manufacturer` открыты; `Disallow: /*&tag=*`, `/*?tag=*`; нет `Clean-param` | Секция `User-agent: *`: правила сайта сохранены, добавлены `Disallow: /*route=product/manufacturer` и `/*route=blog/` (модуль блога отвечает 500), `tag` — `/*?tag=` и `/*&tag=` (без лишней `*`), `Allow: /*.css` и остальные расширения — с `/`. Новая секция `User-agent: Yandex`: те же служебные `Disallow`, но вместо запретов `sort`/`order`/`limit`/`filter*`/`tracking`/`tag` — `Clean-param: sort&order&limit`, `tracking&tag`, `filter&filter_name&filter_sub_category&filter_description`, `gclid&fbclid&openstat&from&_openstat`. `page` не склеивается: страницы пагинации — отдельные страницы с canonical на себя. utm-метки не добавлены: в обходе ссылок с ними нет; при запуске рекламы — дописать `Clean-param: utm_source&utm_medium&utm_campaign&utm_content&utm_term`. `Sitemap:` сохранён | Яндекс «Директива Clean-param», «Использование robots.txt»: параметры склеиваются без потери веса, служебные адреса не тратят краулинговый бюджет. Для Google запреты параметров остаются (он не знает `Clean-param`). Страницы с `noindex` не закрыты в robots, иначе робот не увидит метатег |
| `.htaccess`, блок `# BEGIN barbax_seo … # END barbax_seo` | `http://` и `www.` отвечают 200, у сайта три зеркала | 301 `www.` → `https://barbax.ru`, 301 `http://` → `https://` (учтены `X-Forwarded-Proto`/`X-Forwarded-Ssl`: на Beget TLS снимает nginx, без этого будет цикл) | Яндекс «Чем плохи дубли»: одно главное зеркало |
| то же | 12 адресов отдают 404, но на них есть ссылки | 301 на ближайший живой раздел: `/ramki/snabb` → `/ramki_werkel/ramki_snabb`, `/ramki/antik` → `/ramki_werkel/ramki_antik`, `/vyklyuchatel-werkel`, `/Viklucatel-werkel`, `/rozetki_i_vyklyuchateli/vyklyuchateli_werkel` → `/rozetki_i_vyklyuchateli/vyklyuchateli-werkel`, `/vyklyuchatel-werkel/sensornyy-vyklyuchatel-werkel` → сенсорные выключатели, 5 × `/rozetki-werkel-kupit/tip-mehanizma/*` → соответствующие типы розеток, `/2023-03-31_21-07-57` → `/` | Вес ссылок не теряется, посетитель не видит 404 (Яндекс «Обработка редиректов») |
| то же | `/werkel` (H1 «werkel») и `/werkel-official` («Werkel официальный сайт представителя») отвечают 200 и конкурируют с главной | 301 → `https://barbax.ru/` | Один адрес под брендовый кластер (`keywords_core.csv`: «werkel», «веркель» → главная), снято неподтверждённое «официальный» |
| то же | — | `mod_deflate` для HTML, текста, CSS, XML, JS, JSON, SVG и TTF; `mod_expires` — 1 год для JPEG, PNG, WebP, SVG, WOFF2, CSS и JS | Скорость повторных визитов (Core Web Vitals). Nginx Beget уже сжимает ответы, блок — страховка для Apache |
| HTML-модуль главной (`oc_module`, код `html`, текст «Интернет-магазин электрики, розеток…») | H1 «Интернет-магазин электрики, розеток, выключателей,терморегуляторов и рамок werkel», короткий текст | `deploy/content/home.html`: H1 «Розетки и выключатели Werkel — интернет-магазин Barbax», 3434 символа, 6 разделов H2, 4 вопроса FAQ | Главная — целевая страница брендового кластера (85 ключей в `keywords_core.csv`). Деплой находит модуль по тексту, а при повторном запуске — по новому H1 |

## 2. База данных (SQL идемпотентны, строки ищутся по `oc_seo_url.keyword`, а не по id)

| Объект | Было | Стало | Зачем |
|---|---|---|---|
| `oc_event` (`deploy/sql/01_events.sql`) | событий `barbax_seo` нет | 11 событий (раздел 3) | Подключение `seo.php` штатным механизмом ocStore 3 |
| `oc_category_description` — 134 категории, серии, цвета рамок (`02_categories.sql`) | Title: 18 длиннее 70, 83 короче 30, «успей купить», «Официальный интернет-магазин партнер Werkel». Description: у 88 пустой, у 21 длиннее 160. H1: у 5 страниц больше одного (10 на `/ramki_werkel`, по 22 на `/termoregulyatory_werkel` и 3 подразделах — `<h1>` внутри текста описания). Текста нет у 107 | `meta_title` 60–70, `meta_description` 150–160, `meta_h1` — один, уникальный; `description` — текст 1500–3000+ символов (H2/H3, внутренние ссылки, FAQ в `<div class="seo-faq">`) без `<h1>` внутри | Яндекс «Как правильно написать title», «…составить description», «Использование SEO-текстов». Ключи — из кластеров `keywords_core.csv`. Пример: `/ramki_werkel` — Title «Рамки для розеток, выключателей и терморегуляторов werkel успей купить в нашем магазине» → «Рамки Werkel для розеток и выключателей — 19 серий — цены…» |
| `oc_product_description` — 1089 товаров (`03_products.sql`) | Title: 1032 длиннее 70 («Установите яркую атмосферу с W1154101 - …»). Description: у 921 длиннее 160, у 21 пустой, шаблон «быстрая доставка по Москве». H1 с артикулом-префиксом («W1154101/ Встраиваемая LED подсветка (белый)»). У 31 товара одинаковые названия. Текст шаблонный или пустой (21) | Title «{название} Werkel ({цвет}) {артикул} — купить в Barbax» 60–70; Description с материалом, цветом, ценой, наличием, доставкой по России 150–160; H1 без префикса, а у 31 товара с одинаковым названием — с артикулом на конце; описание 500–1500 символов + 2 вопроса FAQ | Уникальные сниппеты по артикулам и цветам; честная география (доставка по России, а не только Москва); один H1 на страницу |
| `oc_information_description` — 7 страниц (`04_information.sql`) | «Связаться с нами» без description и H1; «О компании» и «Оплата и доставка» с шаблонными текстами; политики — заготовки | Мета и H1 у всех 7; новые тексты у «О магазине» и «Оплата и доставка» (только факты с сайта, без «официальный»); тексты политик и обзоров **оставлены** — нужны данные владельца | E-E-A-T: понятные условия покупки. Юридические тексты без реквизитов владельца не пишутся |
| `oc_information` + `_description` + `oc_seo_url` + `oc_information_to_store/_layout` — 13 новых статей (`05_articles.sql`) | статей нет (`/blog/*` → 404, модуль блога → 500) | 13 информационных страниц с ЧПУ в корне сайта: `/kak-podklyuchit-datchik-dvizheniya`, `/kak-podklyuchit-dimmer`, `/kak-podklyuchit-dvuhklavishnyj-vyklyuchatel`, `/kak-podklyuchit-internet-rozetku-rj45`, `/kak-podklyuchit-prohodnoj-vyklyuchatel`, `/kak-podklyuchit-vyklyuchatel-i-rozetku-werkel`, `/kak-razobrat-rozetku-werkel`, `/kak-vybrat-ramku-werkel`, `/kak-vybrat-termoregulyator-dlya-teplogo-pola`, `/kak-vybrat-usb-rozetku`, `/retro-provodka-v-derevyannom-dome`, `/vysota-ustanovki-rozetok`, `/werkel-chej-brend` (H1 — в `pages_seo.csv`, например «Как подключить диммер: схема подключения и выбор для светодиодных ламп»). 4518–6242 символа, по 4 вопроса FAQ, ссылки на разделы | Информационные кластеры ядра (194 ключа) → трафик и внутренние ссылки на коммерческие разделы. Блог на модуле, который отвечает 500, не используется |
| `oc_setting` `config_meta_title`, `config_meta_description` (`06_settings.sql`) | «Barbax - магазин электрики, розетки и выключатели werkel» / «Barbax- это интернет-магазин и официальный представитель Werkel…» | «Werkel — интернет-магазин розеток и выключателей с доставкой \| Barbax» / «Розетки, выключатели, рамки и терморегуляторы Werkel: 1000+ позиций, 19 серий рамок. Доставка по всей России…» | Мета главной без неподтверждённого «официальный представитель» |
| `oc_setting` `barbax_seo_route_meta` (новая) | у «Контактов» и «Акций» нет полей мета в админке: title «Связаться с нами» / «Акции», без description | JSON с Title/Description/H1 для `information/contact` и `product/special`, их выводит событие | Уникальные мета у служебных страниц, которые индексируются |
| Не меняется | `oc_seo_url` (адреса страниц), цены, остатки, заказы, покупатели, настройки модулей | — | Смена URL не нужна: адреса уже ЧПУ, а у старых адресов есть 301 |

## 3. Что делает событие `barbax_seo` (`seo.php`)

| Событие | Было | Стало | Зачем |
|---|---|---|---|
| `catalog/view/common/header/before` | canonical есть только у товаров и главной; у 142 категорий и 7 информационных страниц нет; `?page=N` без canonical с одинаковым title | self-canonical у категорий, статей, акций, производителей, в том числе на `?page=N`; варианты `sort`/`limit`/`filter` → canonical на чистый адрес; «— страница N» в title и description; `noindex, follow` на поиске, сравнении и списке производителей | Яндекс «Канонический адрес», Google «Pagination Best Practices»: страницы пагинации не склеиваются с первой, но и не дублируют её |
| `catalog/view/common/header/before` (мета-шаблон) | у новой карточки товара или раздела с пустыми `meta_title`/`meta_description` ocStore выводит в title только название, без description | Title «{название} Werkel {артикул} — купить в Barbax» (раздел: «{название} Werkel — купить, цены \| Barbax»), не длиннее 70; Description «{название} Werkel (артикул …): цена, наличие, характеристики и фото. Доставка по всей России, самовывоз в Москве.», не длиннее 160. Заполненные поля (у всех 1089 товаров и 134 разделов пакета) не трогаются | Требование задачи «мета-шаблоны для автогенерации Title/Description»: товары, добавленные после пакета, не остаются без мета |
| `catalog/view/common/header/after` | — | вывод `<meta name="robots">` из `before`, если тема его не печатает | То же |
| `catalog/view/information/contact/before`, `product/special/before` | H1 «Акции», у «Контактов» H1 нет | H1 и мета из `barbax_seo_route_meta` | Один H1 на страницу |
| `catalog/view/product/category/before` | SEO-текст повторяется на каждой странице пагинации | текст только на 1-й странице | Без дублирования текста |
| `catalog/view/common/home/after` | разметки на главной нет | JSON-LD `Organization`, `WebSite` + `SearchAction`, `Store` (адрес, телефон, часы) | Карточка организации и бренд в выдаче (Яндекс «Информация об организации», Google «Organization») |
| `catalog/view/product/category/after` | только `BreadcrumbList` темы | + `ItemList` (товары страницы с позициями), `FAQPage` (на 1-й странице); `alt` = H1 для картинок без alt в тексте раздела | Структура списка; FAQ видим на странице, как требует разметка |
| `catalog/view/product/product/after` | `Product` + `BreadcrumbList` темы | + `FAQPage` из блока вопросов в описании; разметка `Product` темы не дублируется | Ответы на частые вопросы для сниппета и Алисы, без гарантии показа |
| `catalog/view/information/information/after` | `Article` темы; 3 картинки без alt в двух обзорах | + `FAQPage`; `alt` = заголовок статьи («… — фото N») для картинок без alt | Google «Image SEO»: alt — главный атрибут изображения |
| `catalog/view/information/contact/after` | `Store` темы без часов работы | `Store` с адресом, телефоном, email, часами | NAP одинаков на сайте и в разметке |
| `catalog/controller/extension/feed/google_sitemap/after` | `sitemap.xml`: 5629 `<url>` на 1233 адреса (товар повторяется в каждой категории, ×4.6), в карте `index.php?route=…&path=24_159_181`, `/werkel`, `/werkel-official`, нет главной | каждый адрес один раз (запись с картинкой), без адресов `index.php?route=` и редиректов, главная добавлена: 1231 адрес на реальном файле | Яндекс «Использование файла Sitemap»: в карте только канонические страницы с ответом 200 |

Тесты: `php deploy/tests/seo_event_test.php` (обработчики на заглушках ocStore),
`python3 deploy/tests/deploy_integration_test.py` (полный цикл на MySQL 5.7).

## 4. Чего пакет не делает (нужны владелец или доступы)

| Пункт | Почему не сделано | Что нужно |
|---|---|---|
| Бэкап и внедрение | FTP `530 Login incorrect` | Рабочий FTP-логин (или SSH) Beget |
| Пустые категории `vyklyuchatel_retro_werkel` и 181 «Белый матовый» | Решает владелец: наполнить или отключить | После отключения — 301 на родительский раздел |
| Две карточки W1185001 (a051376, a051140) | Нужно решение владельца, какую оставить | Отключить одну и поставить 301 |
| Тексты политик, реквизиты (ИНН/ОГРН), гарантия и возврат | Нет данных юрлица | Реквизиты, условия возврата и гарантии |
| Часы работы (9–21 в шапке, 9–18 на «Контактах») | Неизвестно, какие верные | Подтвердить; в `seo.php` сейчас `HOURS = 'Mo-Fr 09:00-18:00'` (как на странице «Контакты») |
| Метрика: цели и электронная коммерция, Вебмастер, Яндекс Бизнес, YML | Нет доступов, Вебмастера «не будет» | См. `SEO_REPORT_FINAL.md`, раздел «Рекомендации» |

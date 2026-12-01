# -*- coding: utf-8 -*-
"""Static sections of SEO_PAGES_DESCRIPTIONS.md: technical recommendations, E-E-A-T,
commercial factors, blog plan, sources with conclusions, next steps.

Placeholders {..} are filled by build_doc.py with numbers measured by the crawl.
Every statement about the live site was verified on 2026-12-01 (crawl + curl), see build_doc.py.
"""

YW = 'https://yandex.ru/support/webmaster/ru/'
GD = 'https://developers.google.com/search/docs/'

ROBOTS = '''User-agent: *
Disallow: /*route=account/
Disallow: /*route=affiliate/
Disallow: /*route=checkout/
Disallow: /*route=common/
Disallow: /*route=product/compare
Disallow: /*route=product/search
Disallow: /*route=product/manufacturer
Disallow: /*route=product/product*&manufacturer_id=
Disallow: /*route=blog/
Disallow: /catalog/controller
Disallow: /catalog/language
Disallow: /catalog/model
Disallow: /download
Disallow: /system
Disallow: /search
Disallow: */storage/
Disallow: /*?sort=
Disallow: /*&sort=
Disallow: /*?order=
Disallow: /*&order=
Disallow: /*?limit=
Disallow: /*&limit=
Disallow: /*?filter=
Disallow: /*&filter=
Disallow: /*?filter_name=
Disallow: /*&filter_name=
Disallow: /*?filter_sub_category=
Disallow: /*&filter_sub_category=
Disallow: /*?filter_description=
Disallow: /*&filter_description=
Disallow: /*?tracking=
Disallow: /*&tracking=
Disallow: /*?tag=
Disallow: /*&tag=
Allow: /*.css
Allow: /*.js
Allow: /*.jpg
Allow: /*.jpeg
Allow: /*.gif
Allow: /*.png
Allow: /*.svg
Allow: /*.webp
Allow: /*.ttf
Allow: /*.woff
Allow: /*.woff2

User-agent: Yandex
Disallow: /*route=account/
Disallow: /*route=affiliate/
Disallow: /*route=checkout/
Disallow: /*route=common/
Disallow: /*route=product/compare
Disallow: /*route=product/search
Disallow: /*route=product/manufacturer
Disallow: /*route=blog/
Disallow: /catalog/controller
Disallow: /catalog/language
Disallow: /catalog/model
Disallow: /download
Disallow: /system
Disallow: /search
Disallow: */storage/
Allow: /*.css
Allow: /*.js
Allow: /*.jpg
Allow: /*.jpeg
Allow: /*.gif
Allow: /*.png
Allow: /*.svg
Allow: /*.webp
Allow: /*.ttf
Allow: /*.woff
Allow: /*.woff2
Clean-param: sort&order&limit
Clean-param: tracking&tag
Clean-param: filter&filter_name&filter_sub_category&filter_description
Clean-param: gclid&fbclid&openstat&from&_openstat

Sitemap: https://barbax.ru/sitemap.xml'''

HTACCESS = '''# --- 1. Одно зеркало: https://barbax.ru без www (сейчас http:// и www отдают 200 без редиректа) ---
RewriteEngine On
RewriteCond %{HTTPS} off [OR]
RewriteCond %{HTTP_HOST} ^www\\. [NC]
RewriteRule ^(.*)$ https://barbax.ru/$1 [R=301,L]

# --- 2. 301 со старых адресов, которые сейчас отдают 404 (найдены во внутренних/внешних ссылках при обходе) ---
{REDIRECTS}

# --- 3. gzip (на Beget nginx уже сжимает HTML и CSS — проверено curl; правило страхует отдачу Apache) ---
<IfModule mod_deflate.c>
  AddOutputFilterByType DEFLATE text/html text/plain text/css text/xml application/xml application/javascript application/json image/svg+xml font/ttf
</IfModule>

# --- 4. Кэширование статики (картинки уже отдаются с max-age=2592000; CSS/JS — только 7 дней) ---
<IfModule mod_expires.c>
  ExpiresActive On
  ExpiresByType image/jpeg "access plus 1 year"
  ExpiresByType image/png  "access plus 1 year"
  ExpiresByType image/webp "access plus 1 year"
  ExpiresByType image/svg+xml "access plus 1 year"
  ExpiresByType font/woff2 "access plus 1 year"
  ExpiresByType text/css "access plus 1 year"
  ExpiresByType application/javascript "access plus 1 year"
</IfModule>
# CSS/JS в Unishop2 уже версионируются (merged.<hash>.min.css?v=2.9.3.0), поэтому долгий кэш безопасен.'''

TECH = '''## 6. Технические рекомендации

Все пункты ниже — изменения, которые нужно внести на сайте (в админке ocStore, в файлах на хостинге Beget). В рамках задачи код сайта не менялся: каждое изменение описано с готовыми фрагментами и проверкой.

### 6.1. Зеркала, протокол, слеши (критично)
Проверено curl 01.12.2026:
- `http://barbax.ru/` → **200** (нет редиректа на HTTPS);
- `https://www.barbax.ru/` → **200** (нет редиректа на домен без www, на странице только `canonical` на `https://barbax.ru`);
- `https://barbax.ru/index.php` → 301 на `/` (хорошо);
- `https://barbax.ru/ramki_werkel/` → 301 на `/ramki_werkel` (хорошо, единый формат без слеша).

Нужно: 301 с `http://` и `www.` на `https://barbax.ru` (правило в `.htaccess` ниже или в панели Beget «Сайты → Редирект»), затем в Яндекс Вебмастере добавить все варианты и указать главное зеркало («Индексирование → Переезд сайта»). Источник: «Чем плохи дубли» — дубли из-за http/https и www расходуют краулинговый бюджет ({YW}yandex-indexing/about-doubles).

### 6.2. ЧПУ (SeoPro)
- Текущая схема хорошая: товары — плоские адреса `/<товар>`, категории — вложенные (`/ramki_werkel/ramki_favorit/favorit-chernyj`). Менять действующие адреса **не нужно** — даже ради дефисов вместо подчёркиваний: Google лишь рекомендует дефисы ({GD}crawling-indexing/url-structure), а смена URL всего каталога временно обнулит накопленные сигналы.
- Для **новых** страниц использовать латиницу, дефисы, нижний регистр, без дат и служебных слов: `/kak-vybrat-ramku-werkel`.
- В SeoPro оставить режим «короткие пути для товаров» — это уже исключает дубли товара в разных категориях. Хлебные крошки товара при этом нужно формировать от «главной» категории товара (поле «Главная категория» в карточке), а не от пути, по которому пришёл пользователь: при обходе крошки товара зависели от раздела ({N_GENERIC_BC} карточек имели укороченную цепочку «Главная → Розетки и выключатели»).
- Адреса с `index.php?route=product/category&path=…` отдают 200 и дублируют категории (пример: `index.php?route=product/category&path=24_159_181` — 200, 0 товаров). Нужен 301 на ЧПУ категории или 404; ссылки в шаблоне заменить на ЧПУ.

### 6.3. 301-редиректы
При обходе найдено {N_404} настоящих 404 со ссылками на сайте (не путать с артефактами относительных ссылок). Их нет в sitemap, но на них ведут ссылки — значит, теряется вес и пользователи. Готовые правила (ocStore: «Дизайн → SEO URL» не делает редиректы, поэтому `.htaccess` или модуль редиректов):

{REDIRECT_TABLE}

Уже корректно работают (301, проверено): `/ramki/*` → `/ramki_werkel/ramki_*`, `/vyklyuchatel-werkel/*`, `/rozetki-werkel-kupit`, `/termoregulyatory-werkel/*`, `/led-podsvedka`, `/about_us`, `/delivery`, `/Werkelnew`, `/Werkeltech`. Цепочек редиректов нет — так и оставить (Яндекс: {YW}robot-workings/managing-redirects).

### 6.4. robots.txt
Сейчас: только `User-agent: *`, нет `Clean-param`; `Host` отсутствует (директива устарела — это правильно). Яндекс рекомендует для GET-параметров сортировки и меток именно Clean-param, а не Disallow: «Директива Clean-param … позволяет передать основному URL некоторые накопленные показатели» ({YW}robot-workings/clean-param). Метки `utm_*`, `ysclid`, `yrclid` Яндекс отрезает сам.

Рекомендуемый файл (секция для Яндекса — с Clean-param, для остальных роботов — прежние Disallow; добавлены блог-маршрут с ошибкой 500 и список производителей):
```
{ROBOTS}
```
Важно: страницы, которые должны выпасть из индекса (`/werkel`, `/werkel-official`, фильтры), **не** закрывать в robots.txt — иначе робот не увидит `noindex` («Если страница запрещена в файле robots.txt, то директива метатега … не действует» — {YW}controlling-robot/metatags).

### 6.5. Sitemap
Измерено: `sitemap.xml` и фиды `extension/feed/google_sitemap`, `extension/feed/yandex_sitemap` содержат по **{SM_TOTAL}** записей `<loc>`, но уникальных — **{SM_UNIQUE}** (каждый адрес повторяется в среднем {SM_RATIO} раза). `lastmod` — от {SM_LMIN} до {SM_LMAX} (не обновлялся больше трёх лет), в Yandex-фиде `lastmod` нет.

Что сделать:
- Оставить **один** sitemap (`/sitemap.xml`, генерируемый модулем SeoPro/«Google Sitemap»), отключить дубли-фиды или закрыть их от индексации; в robots.txt и Вебмастере указать только его.
- Убрать повторы адресов (вывод товара по каждой категории — типичная ошибка фида ocStore: включить «только основной путь»/«короткие ссылки»).
- `lastmod` брать из `date_modified` товара/категории (Google использует `lastmod`, «only if it's consistently and verifiably accurate»; `priority` и `changefreq` игнорирует — {GD}crawling-indexing/sitemaps/build-sitemap).
- Не включать в sitemap страницы с `noindex`, редиректами и 404 (фильтры, `/werkel`, `/werkel-official`).
- После правки — «Индексирование → Файлы Sitemap» в Яндекс Вебмастере и отчёт «Файлы Sitemap» в Search Console.

### 6.6. canonical, noindex, пагинация, фильтры
| Тип страниц | Сейчас | Нужно |
|---|---|---|
| Товары ({N_PROD}) | self-canonical есть | оставить |
| Категории ({N_CAT}) | **canonical нет** | self-canonical без параметров (`<link rel="canonical" href="https://barbax.ru/ramki_werkel">`) |
| Пагинация `?page=N` | canonical нет | self-canonical на саму страницу `?page=N` (Google: «Don't use the first page … as the canonical»), уникальный title «… — страница N», SEO-текст только на первой странице |
| Сортировка/лимит `?sort=`, `?limit=` | Disallow | Clean-param для Яндекса (6.4) + canonical на страницу без параметров |
| Фильтр-страницы `/rozetki_werkel/tip-izdelija/*` ({N_FILTER}) | `noindex,nofollow` | `noindex,follow` (чтобы вес передавался товарам); востребованные (двойная, USB, ТВ, акустическая) позже открыть как посадочные с уникальными title/H1/текстом — заготовки приведены в разделе 5 |
| `/werkel`, `/werkel-official` | индексируются, дублируют главную | `noindex,follow` либо 301 на `/` (интент «werkel» закреплён за главной) |
| Пустые разделы ({N_EMPTY}) | 200, 0 товаров | наполнить или `noindex` + убрать из меню/sitemap |

Пагинация: {GD}specialty/ecommerce/pagination-and-incremental-page-loading; canonical: {YW}robot-workings/canonical, {GD}crawling-indexing/consolidate-duplicate-urls.

### 6.7. Шаблоны мета-тегов ocStore (для страниц без ручного заполнения)
Сейчас в шаблонах товара есть «Москва» (сайт работает по всей РФ), «Werkelexpress», обрезанное описание с опечаткой «Werke», заполнен устаревший `meta keywords` (Google: «Google Search doesn't use the keywords meta tag» — {GD}fundamentals/seo-starter-guide). Шаблоны (модуль автогенерации мета ocStore / SEO-модуль, переменные зависят от модуля):

| Тип | Title | Description |
|---|---|---|
| Товар | `{name} — купить в Barbax` (если > 70 симв. — без хвоста) | `{name}: {Материал}, {Цвет}. Цена {price} ₽, {stock}. Доставка по России, гарантия Werkel {warranty} мес.` |
| Категория | `{category_h1} — цены, {count} моделей | Barbax` | `{category_h1}: {count} моделей в наличии, цены от {min_price} ₽. Доставка по всей России, бесплатно от 15 000 ₽.` |
| Пагинация | `{category_h1} — страница {page} | Barbax` | пусто (Яндекс сформирует сам) |

Правила: Title ≤ 60–70 символов, бренд Barbax — в конце («Добавляйте ваш бренд в title» — {YW}search-results/title); Description ≤ 150–160 символов, уникальный, с ценой и доставкой («цену товара, его цвет, город доставки» — {YW}indexing-options/description). `meta keywords` — очистить во всех шаблонах.

В пакете `deploy/` это уже сделано без модулей: у всех 1089 товаров и 134 разделов мета заполнены вручную (`sql/02–03`), а для карточек, которые появятся позже с пустыми `meta_title`/`meta_description`, событие `barbax_seo` (`seo.php`, `metaTemplate()`) подставляет «{название} Werkel {артикул} — купить в Barbax» и описание до 160 символов с артикулом и доставкой по России. Цену и наличие в шаблон события не добавлено: они меняются чаще, чем Яндекс переобходит страницу.

### 6.8. Микроразметка (JSON-LD) — как внедрить в ocStore 3.0.3.7
- **Товар.** Сейчас на карточках уже есть `BreadcrumbList` и `Product` (вероятно, из темы Unishop2). Добавить/проверить в `Offer`: `price`, `priceCurrency: RUB`, `availability`, `url`, `itemCondition`; убрать `aggregateRating`, пока нет отзывов (у всех {N_PROD} товаров 0 отзывов — разметка без видимых отзывов нарушает правила). Готовые JSON-LD для каждого товара — в разделе 5.
- **Категории.** `CollectionPage` + `ItemList` (ссылки на товары страницы) + `BreadcrumbList`. Для Яндекса на списках товаров используется `OfferCatalog`; продуктовый сниппет на странице со списком не формируется («Если страница содержит разные товары, структурированные сниппеты не формируются» — {YW}supported-schemas/goods-prices). Карусель Google для товаров по ItemList не поддерживается ({GD}appearance/structured-data/carousel) — разметка списка нужна для понимания структуры, не для «звёздочек».
- **Главная.** `OnlineStore` (подтип Organization) + `WebSite`. `SearchAction` можно оставить — Google убрал поле поиска в сниппете (29.11.2024), но разметка не вредит. `LocalBusiness`/`Store` — только если по адресу ул. Люблинская, 141 реально принимают покупателей (пункт самовывоза): разметка должна соответствовать видимым данным.
- **FAQ.** Блоки «Вопрос — ответ» на категориях полезны пользователям и для ответов Алисы. `FAQPage` Яндекс официально не документирует (есть только `QAPage` для одного вопроса), Google отключил FAQ-сниппеты с 7 мая 2026 — поэтому FAQPage-разметку ставим по желанию, без расчёта на расширенный сниппет.
- Реализация в ocStore 3: OCMOD-модификатор, который в `catalog/view/theme/unishop2/template/product/product.twig` и `category.twig` перед `</body>` выводит `<script type="application/ld+json">{{ jsonld }}</script>`, а данные формирует в `catalog/controller/product/product.php` / `category.php` через `json_encode($data, JSON_UNESCAPED_UNICODE|JSON_UNESCAPED_SLASHES)`. Пример модификатора:
```xml
<?xml version="1.0" encoding="utf-8"?>
<modification>
  <name>Barbax JSON-LD for categories</name>
  <code>barbax_jsonld_category</code>
  <version>1.0</version>
  <author>barbax</author>
  <file path="catalog/controller/product/category.php">
    <operation>
      <search index="0"><![CDATA[$data['continue'] = $this->url->link('common/home');]]></search>
      <add position="after"><![CDATA[
        $ld = array('@context' => 'https://schema.org', '@type' => 'CollectionPage',
          'name' => $category_info['name'], 'url' => $this->url->link('product/category', 'path=' . $this->request->get['path']));
        $items = array(); $pos = 1;
        foreach ($data['products'] as $p) { $items[] = array('@type' => 'ListItem', 'position' => $pos++, 'url' => $p['href'], 'name' => $p['name']); }
        $ld['mainEntity'] = array('@type' => 'ItemList', 'numberOfItems' => count($items), 'itemListElement' => $items);
        $data['barbax_jsonld'] = json_encode($ld, JSON_UNESCAPED_UNICODE | JSON_UNESCAPED_SLASHES);
      ]]></add>
    </operation>
  </file>
  <file path="catalog/view/theme/unishop2/template/product/category.twig">
    <operation>
      <search><![CDATA[{{ footer }}]]></search>
      <add position="before"><![CDATA[{% if barbax_jsonld %}<script type="application/ld+json">{{ barbax_jsonld }}</script>{% endif %}]]></add>
    </operation>
  </file>
</modification>
```
  После установки: «Модули → Модификаторы → Обновить», очистить кэш темы (Unishop2) и проверить в валидаторе Яндекса (https://webmaster.yandex.ru/tools/microtest/) и Rich Results Test Google.

### 6.9. Скорость, Core Web Vitals, мобильная версия (Beget)
Проверено curl: HTTP/2 включён (nginx Beget), HTML и CSS отдаются с gzip, картинки — `Cache-Control: max-age=2592000` (30 дней), CSS — 7 дней, PHP **7.3.33** (устарел, без обновлений безопасности).

- Перейти на PHP 7.4 (максимум для ocStore 3.0.3.7 без доработок; в панели Beget «PHP» → версия для сайта), предварительно проверив модули на тестовой копии. Включить OPcache.
- Включить кэш Unishop2 и системный кэш ocStore; для гостей — модуль страничного кэша (например, «NitroPack»-подобный кэш HTML для OpenCart) или кэш nginx Beget, если доступен на тарифе.
- Картинки: генерировать WebP (модуль конвертации или Unishop2 «Формат изображений WebP»), задавать `width/height` у `<img>` (CLS < 0.1), `loading="lazy"` всем изображениям ниже первого экрана, но **не** главной картинке товара/баннеру (LCP ≤ 2,5 с).
- Шрифты — `font-display: swap`, подключать только используемые начертания; сторонние виджеты (чат, соцсети) — отложенная загрузка (INP < 200 мс).
- Пороги и методика: {GD}appearance/core-web-vitals. Mobile-first: основной контент (описание, характеристики) не прятать за кликом на мобильных — {GD}crawling-indexing/mobile/mobile-sites-mobile-first-indexing.
- `.htaccess` (корень сайта):
```apache
{HTACCESS}
```

### 6.10. Изображения и alt
- Сейчас без alt — {IMG_NO_ALT} из {IMG_TOTAL} изображений на обойдённых страницах. Alt для фото товаров — в блоках раздела 5 (шаблон: «название товара — фото N»; первое фото — «вид спереди»).
- Имена файлов в `image/catalog/demo/1111/<хеш>.jpg` неинформативны: для новых фото использовать транслит названия (`ramka-werkel-favorit-2-posta-chernaya.webp`) — {GD}appearance/google-images.

### 6.11. Яндекс Метрика, Вебмастер, Бизнес, Товары
1. **Яндекс Вебмастер**: подтвердить права, главное зеркало (6.1), регион «Россия» или «нет региона» для интернет-магазина с доставкой по РФ («Принадлежность к какому-либо региону не исключает сайт из результатов поиска в других регионах» — {YW}site-geography/site-region), загрузить sitemap, следить за «Страницы в поиске → Удалено: Дубль», «Заголовки и описания», «Безопасность и нарушения».
2. **Яндекс Метрика**: установить счётчик на все страницы, включить «Электронная коммерция» и официальный модуль для OpenCart (события просмотра, корзины, покупки — https://yandex.ru/support/metrica/ru/ecommerce/opencart), связать счётчик с Вебмастером (ускоряет обход — {YW}indexing-options/link-metrica). Цели: оформление заказа, клик по телефону, обратный звонок.
3. **Яндекс Бизнес**: создать/подтвердить карточку организации (адрес, телефон, режим работы, сайт), подключить фид товаров — это источник данных для колдунщика организации и товарных блоков ({YW}addresses-organizations/organization-info).
4. **Яндекс Товары (YML-фид)**: программа «Товары и цены» закрыта; товарные сниппеты строятся по разметке Schema.org и YML-фиду через merchants.yandex.ru ({YW}search-appearance/product). Модуль YML-выгрузки ocStore: только товары в наличии, корректные `vendor=Werkel`, `vendorCode`, `picture`, `delivery`.
5. **Google Search Console** — то же для Google (sitemap, отчёт об индексировании).

### 6.12. Безопасность и надёжность
- В истории публичного репозитория GitHub `glsfull/barbax` остался архив/каталог `public_html` с `admin/config.php`, где записан пароль к базе данных (файлы удалены последующими коммитами, но доступны в истории). **Срочно сменить пароль БД и ключи модулей в панели Beget**, затем — по желанию — очистить историю репозитория. Это не SEO, но взлом сайта = вирусная метка в выдаче Яндекса («Безопасность и нарушения»).
- `index.php?route=blog/latest` отдаёт **500**: модуль блога сломан. Исправить модуль или вести статьи как «Статьи» (information) ocStore — см. раздел 8.
- Страница «Политика безопасности» содержит шаблонный email-заполнитель; «Политика конфиденциальности» описывает программное обеспечение, а не магазин — переписать (152-ФЗ, обработка заказов и cookies).
'''

EEAT = '''## 7. E-E-A-T и коммерческие факторы

Яндекс оценивает экспертность, полезность, оригинальность и содержательность (ЭПОС — {YW}epos) и учитывает недобросовестное поведение бизнеса ({YW}yandex-indexing/service-quality); у Google доверие — главный компонент E-E-A-T ({GD}fundamentals/creating-helpful-content). Для магазина электротоваров важны прозрачность продавца, полнота условий и экспертиза по подбору.

### 7.1. Что есть и чего нет (по обходу)
| Фактор | Сейчас | Что сделать |
|---|---|---|
| Телефон в шапке | +7 (495) 532-30-66 | добавить кликабельный `tel:` и часы работы рядом |
| Email | Info@barbax.ru | ок; добавить форму обратной связи на «Контакты» |
| Адрес | Москва, ул. Люблинская, 141 | уточнить, есть ли самовывоз/шоурум; карта Яндекса на «Контактах» |
| Реквизиты (ИНН/ОГРН, юрлицо) | **нет на сайте** | обязательно: в футер и на «О компании», «Контакты» |
| Страница «О компании» | описывает другую нишу | переписать (раздел 5, информационные страницы) |
| Доставка и оплата | стоимость указана (МКАД 390 ₽, МО 500 ₽ + 30 ₽/км, бесплатно от 5 000 ₽ по Москве и от 15 000 ₽ в регионы) | добавить сроки по регионам, транспортные компании, калькулятор, способы оплаты для юрлиц |
| Возврат и обмен | отдельной страницы нет | создать страницу «Возврат и обмен» (Закон о защите прав потребителей) |
| Гарантия | только в характеристиках товаров | страница «Гарантия» + ссылка из карточки |
| Отзывы | 0 у всех {N_PROD} товаров | включить отзывы, просить отзыв после доставки (письмо/SMS), подключить отзывы Яндекс Бизнеса; **не** публиковать неподлинные отзывы |
| Сертификаты | нет | раздел «Сертификаты Werkel» (декларации ЕАЭС), ссылка из карточек |
| Цены и наличие | есть у всех карточек | выводить «Нет в наличии — сообщить о поступлении» вместо пустых карточек; ассортимент без цены не оставлять |
| Онлайн-консультант, обратный звонок | — | добавить (лёгкий виджет, отложенная загрузка) |
| Слово «официальный» | `/werkel-official` «Werkel официальный сайт представителя», title «Официальный … партнер» | использовать только при наличии договора дилера и показывать сертификат дилера; иначе убрать (риск «Недобросовестные действия» — {YW}threat/unfair-actions) |

### 7.2. Экспертность контента
- Тексты в документе написаны заново, без копирования описаний производителя: Яндекс относит к малополезному контенту, в том числе, скопированные «оригинальные описания товаров… инструкций… руководств по эксплуатации» ({YW}threat/useless-content).
- Текущие описания карточек сгенерированы шаблонно (повторяющиеся фразы «идеальное сочетание стиля и качества», упоминание Москвы); на сайте установлен модуль `chatgptseo` (виден в архиве `public_html`). Массовая генерация страниц ради позиций — нарушение у Google («Scaled content abuse … no matter how it's created» — {GD}essentials/spam-policies). Поэтому предложенные тексты товаров опираются на реальные характеристики каждого товара, а не на общие слова, и их стоит выборочно дополнять живым опытом (фото в интерьере, замеры, подсказки монтажника).
- Подписывать статьи блога автором-электриком (имя, опыт, фото), указывать дату обновления, ссылаться на ГОСТ/ПУЭ там, где речь о монтаже.

## 8. План блога (информационный трафик)

Модуль блога сейчас отдаёт 500 (`index.php?route=blog/latest`) — поэтому статьи публикуются как информационные страницы ocStore с ЧПУ без префикса, например `/kak-vybrat-ramku-werkel` (`deploy/sql/05_articles.sql`): так адрес не зависит от сломанного модуля и не попадёт под `Disallow: /*route=blog/`. Каждая статья закрывает информационный кластер из семантического ядра и ссылается на 2–4 категории (перелинковка «статья → категория»), что не создаёт каннибализации: у статей информационный интент, у категорий — коммерческий.

{BLOG_TABLE}

Формат каждой статьи: 4 000–8 000 знаков, схема/фото, таблица, блок «Что понадобится» со ссылками на товары, FAQ из 3–5 вопросов, автор и дата. Периодичность — 2 статьи в месяц; после первых 9 — темы из запросов в отчёте «Поисковые запросы» Вебмастера.
'''

SOURCES = [
    ('Яндекс', YW + 'yandex-indexing/webmaster-advice', 'Отличия качественного сайта от некачественного',
     'Оригинальный контент и честные действия; малоинформативные страницы отбора товаров могут ограничиваться → фильтры держим в noindex, пока у них нет уникального наполнения.'),
    ('Яндекс', YW + 'search-results/title', 'Как правильно написать title',
     'Без общих и переоптимизированных заголовков, бренд — в конце → шаблон «{название} — … | Barbax».'),
    ('Яндекс', YW + 'indexing-options/description', 'Как правильно составить description',
     'Уникальный description на каждой странице, с ценой, цветом и доставкой; шаблонные описания могут не показываться → описания ниже уникальны и содержат цену/доставку.'),
    ('Яндекс', YW + 'search-results/title-and-description', 'Заголовок и описание',
     'Сниппет собирается из title, description, текста и Schema.org → важно согласовать все источники.'),
    ('Яндекс', YW + 'search-results/quick-links', 'Формирование быстрых ссылок',
     'Быстрые ссылки строятся автоматически по популярным разделам; нужны короткие понятные названия и меню → рекомендации «быстрые ссылки» в блоках страниц.'),
    ('Яндекс', YW + 'controlling-robot/robots-txt', 'Использование файла robots.txt',
     'Disallow не гарантирует исключение из поиска, для удаления нужен noindex → noindex для /werkel, /werkel-official, фильтров.'),
    ('Яндекс', YW + 'robot-workings/clean-param', 'Директива Clean-param',
     'Clean-param предпочтительнее Disallow для параметров → добавлена секция для Яндекса.'),
    ('Яндекс', YW + 'controlling-robot/metatags', 'Метатеги',
     'Яндекс использует description, robots; при запрете в robots.txt метатег не действует.'),
    ('Яндекс', YW + 'controlling-robot/sitemap', 'Использование файла Sitemap',
     'Sitemap не гарантирует индексирование; lastmod необязателен → но если указан, должен быть точным.'),
    ('Яндекс', YW + 'robot-workings/canonical', 'Канонический адрес страницы',
     'canonical — рекомендация, игнорируется при цепочках/редиректах; self-canonical допустим → canonical на всех категориях.'),
    ('Яндекс', YW + 'robot-workings/managing-redirects', 'Обработка редиректов', '301 — постоянный → для старых URL только 301.'),
    ('Яндекс', YW + 'robot-workings/double', 'Дублирование страниц',
     'Товар в нескольких категориях — естественный дубль; решения: 301, canonical, noindex.'),
    ('Яндекс', YW + 'yandex-indexing/about-doubles', 'Чем плохи дубли',
     'http/https, www, слеш, GET-параметры → 301 на одно зеркало.'),
    ('Яндекс', YW + 'supported-schemas/goods-prices', 'Информация о товарах',
     'Product обязательно с offers; для страниц со списком — OfferCatalog, продуктовый сниппет не строится → Product только на карточках.'),
    ('Яндекс', YW + 'supported-schemas/navigation-links', 'Навигационные цепочки',
     'BreadcrumbList в JSON-LD, рекомендуют до трёх элементов → короткие крошки.'),
    ('Яндекс', YW + 'supported-schemas/q-and-a', 'Вопросы и ответы на мобильной выдаче',
     'Поддерживается QAPage (один вопрос); FAQPage не документирован → FAQ ставим ради пользователей и Алисы, без гарантии сниппета.'),
    ('Яндекс', YW + 'site-geography/site-region', 'Региональность',
     'Регион задаётся в Вебмастере/Бизнесе; регион не исключает показ в других регионах → для доставки по РФ не привязываться только к Москве в текстах.'),
    ('Яндекс', YW + 'addresses-organizations/organization-info', 'Информация об организации',
     'Данные об организации — через Яндекс Бизнес или Schema.org.'),
    ('Яндекс', YW + 'search-appearance/product', 'Товарный сниппет', 'Товарный сниппет — через YML-фид в Яндекс Товарах.'),
    ('Яндекс', YW + 'goods-prices/shop-owners', 'Товары и цены', 'Программа закрыта → используйте Schema.org и YML.'),
    ('Яндекс', YW + 'indexing-options/link-metrica', 'Индексирование сайта с помощью счетчика Метрики',
     'Связка Метрики и Вебмастера ускоряет обход.'),
    ('Яндекс', 'https://yandex.ru/support/metrica/ru/ecommerce/opencart', 'Подключение модуля для OpenCart',
     'Официальный бесплатный модуль электронной коммерции для OpenCart 2.3+.'),
    ('Яндекс', YW + 'epos', 'Какие аспекты влияют на ранжирование (ЭПОС)',
     'Экспертность, полезность, оригинальность, содержательность; товар не в наличии или без доставки в регион проигрывает → показываем наличие и доставку по РФ.'),
    ('Яндекс', YW + 'yandex-indexing/service-quality', 'Дополнительные сигналы для ранжирования',
     'Учитывается недобросовестное поведение бизнеса → честные формулировки, реквизиты.'),
    ('Яндекс', YW + 'threat/seo-text', 'Использование SEO-текстов',
     'Переоптимизация и скрытый текст — нарушения → тошнота ≤ 3–5 %, тексты видимы целиком.'),
    ('Яндекс', YW + 'threat/useless-content', 'Малополезный контент',
     'Копии описаний производителя — малополезный контент → тексты написаны заново.'),
    ('Яндекс', YW + 'threat/unfair-actions', 'Недобросовестные действия',
     'Обман покупателей об условиях продажи — нарушение → не называть сайт «официальным» без оснований.'),
    ('Яндекс', 'https://webmaster.yandex.ru/blog/baden-baden-i-narusheniya-na-sayte', 'Баден-Баден и нарушения на сайте',
     'Алгоритм наказывает переоптимизированные тексты → контроль плотности ключей.'),
    ('Яндекс', 'https://yandex.ru/company/rules/optimization/', 'Яндекс и поисковая оптимизация',
     'Покупные SEO-ссылки, дорвеи и переоптимизация осуждаются → только white-hat.'),
    ('Яндекс', 'https://yandex.ru/support2/wordstat/ru/', 'Вордстат',
     'Веб-интерфейс доступен только авторизованным пользователям → частоты сняты через API Вордстата (ключ из задачи), см. `keywords_core.csv` и раздел 0 `SEO_AUDIT.md`.'),
    ('Яндекс', 'https://yandex.ru/support2/wordstat/ru/content/operators', 'Операторы Вордстата',
     'Точная частота — с операторами "" и ! → колонка `frequency_exact` в `keywords_core.csv` (запрос вида `"!розетки !werkel"`).'),
    ('Google', GD + 'essentials/spam-policies', 'Spam Policies for Google Web Search',
     'Keyword stuffing, doorway, scaled content abuse → нет дорвеев и массовых шаблонных текстов.'),
    ('Google', GD + 'fundamentals/seo-starter-guide', 'SEO Starter Guide',
     'meta keywords не используется; нет «магического» объёма текста → объём текста подчинён пользе.'),
    ('Google', GD + 'fundamentals/creating-helpful-content', 'Creating Helpful, Reliable, People-First Content',
     'Доверие — главный компонент E-E-A-T → реквизиты, авторы, условия.'),
    ('Google', GD + 'appearance/structured-data/merchant-listing', 'Merchant listing structured data',
     'Разметка товара — на страницах, где товар можно купить, одна карточка = один товар.'),
    ('Google', GD + 'appearance/structured-data/breadcrumb', 'Breadcrumb (BreadcrumbList)',
     'Минимум 2 элемента, отражать путь пользователя; с 2025 г. показывается только на десктопе.'),
    ('Google', GD + 'appearance/structured-data/organization', 'Organization',
     'OnlineStore для интернет-магазина, на главной или «О компании».'),
    ('Google', GD + 'appearance/structured-data/carousel', 'Carousel (ItemList)', 'Товары в карусели не поддерживаются.'),
    ('Google', 'https://developers.google.com/search/updates#removing-faq-rich-result', 'Latest Search Documentation Updates (FAQ)',
     'FAQ-сниппеты не показываются с 7 мая 2026 → FAQPage без ожиданий по сниппету.'),
    ('Google', 'https://developers.google.com/search/blog/2024/10/sitelinks-search-box', 'Farewell, Sitelinks Search Box',
     'Поле поиска в сниппете удалено → SearchAction необязателен.'),
    ('Google', GD + 'appearance/core-web-vitals', 'Core Web Vitals', 'LCP ≤ 2,5 с, INP < 200 мс, CLS < 0,1.'),
    ('Google', GD + 'crawling-indexing/mobile/mobile-sites-mobile-first-indexing', 'Mobile-first indexing',
     'Индексируется мобильная версия; контент не прятать за взаимодействием.'),
    ('Google', GD + 'appearance/title-link', 'Title links', 'Описательные, краткие title без переспама.'),
    ('Google', GD + 'appearance/snippet', 'Meta descriptions', 'Уникальные, для товаров — цена и производитель; можно генерировать программно.'),
    ('Google', GD + 'crawling-indexing/consolidate-duplicate-urls', 'Specify a canonical',
     'Редирект и canonical — сильные сигналы; robots.txt не для канонизации.'),
    ('Google', GD + 'crawling-indexing/sitemaps/build-sitemap', 'Build and Submit a Sitemap',
     'priority/changefreq игнорируются; lastmod — только точный.'),
    ('Google', GD + 'specialty/ecommerce/pagination-and-incremental-page-loading', 'Pagination Best Practices',
     'У каждой страницы свой URL, не канонизировать на первую; rel=next/prev не используются.'),
    ('Google', GD + 'appearance/google-images', 'Image SEO', 'alt — важнейший атрибут, информативные имена файлов.'),
    ('Google', GD + 'crawling-indexing/url-structure', 'URL Structure', 'Транслит допустим, дефисы предпочтительнее.'),
]

NEXT = '''## 10. Следующие шаги (по приоритету)

| # | Задача | Где | Срок | Проверка |
|---|---|---|---|---|
| 1 | Сменить пароль БД/ключи (утечка в истории GitHub) | Beget | сразу | вход старым паролем невозможен |
| 2 | 301 http→https и www→без www | `.htaccess` / Beget | 1 день | `curl -I http://barbax.ru/` → 301 |
| 3 | 301 для {N_404} старых URL с 404 | `.htaccess` | 1 день | список в 6.3 отдаёт 301 → 200 |
| 4 | robots.txt с Clean-param | корень сайта | 1 день | «Анализ robots.txt» в Вебмастере |
| 5 | Один sitemap без дублей, с точным lastmod | модуль sitemap | 1–3 дня | число `<loc>` = числу уникальных |
| 6 | noindex,follow: `/werkel`, `/werkel-official`, фильтры; 301/404 для `index.php?route=product/category…` | шаблон/модуль | 1–3 дня | Вебмастер → «Проверить URL» |
| 7 | Self-canonical на категориях и пагинации | OCMOD | 1–3 дня | исходный код страницы |
| 8 | Title/Description/H1 всех страниц из этого документа | `deploy.py deploy` (`sql/02–06`); без доступа — импорт `data/meta_import.csv` | 1–2 недели | отчёт «Заголовки и описания» |
| 9 | SEO-тексты категорий, серий, цветов, информационных страниц | `deploy.py deploy` (`sql/02`, `04`) | 2–4 недели | текст виден без клика на мобильном |
| 10 | Тексты карточек товаров (замена текущих) | `deploy.py deploy` (`sql/03`) | 2–4 недели | выборочная проверка 20 карточек |
| 11 | JSON-LD (событие `barbax_seo`): ItemList, FAQPage, Organization/Store; `aggregateRating` не добавлять, пока нет отзывов | OCMOD | 1 неделя | валидатор Яндекса, Rich Results Test |
| 12 | Реквизиты, «Возврат», «Гарантия», отзывы | админка | 1 неделя | — |
| 13 | Метрика + e-commerce, Вебмастер, Бизнес, YML-фид | сервисы Яндекса | 1 неделя | данные в отчётах |
| 14 | PHP 7.4, WebP, lazy-load, кэш | Beget/Unishop2 | 1–2 недели | PageSpeed Insights: LCP/INP/CLS в зелёной зоне |
| 15 | Обновление частот ядра через API Вордстата раз в квартал (`experiments/seo_audit/ws_collect.py`, `ws_core.py --exact`) | API Вордстата | 1 день | `keywords_core.csv` пересобран, кластеры не пересекаются |
| 16 | Починить блог, публиковать 2 статьи в месяц | ocStore | постоянно | рост информационного трафика |
| 17 | Мониторинг: позиции по 50 ключам ВЧ/СЧ, «Удалено: Дубль», ИКС | Вебмастер | ежемесячно | отчёт |

Частоты ядра уже сняты через API Вордстата (регион 225 «Россия», последние 30 дней): `frequency` — широкое соответствие, `frequency_exact` — точное (`"!розетки !werkel"`; операторы — https://yandex.ru/support2/wordstat/ru/content/operators). Для обновления: `python3 -I experiments/seo_audit/ws_collect.py`, затем `ws_core.py --exact` (ключ API — только в переменной окружения). Если точная частота ключа < 10 — оставить его вспомогательным (LSI) и не выносить в title.
'''

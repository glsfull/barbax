# Источники: справка Яндекса и Google и что из неё следует для barbax.ru

Каждое решение в пакете внедрения (`deploy/`) опирается на одну из этих страниц или на собственные данные (обход
сайта, API Вордстата). Справки Яндекса и Google открыты 01.12.2026, ответ HTTP 200; формулировки сверены со
страницами. Какое изменение какой источник реализует — колонка «зачем» в `SEO_CHANGELOG.md`.

## 1. Яндекс: справка Вебмастера, правила поиска

| Источник | Страница | Вывод для barbax.ru |
|---|---|---|
| Яндекс | [Отличия качественного сайта от некачественного](https://yandex.ru/support/webmaster/ru/yandex-indexing/webmaster-advice) | Оригинальный контент и честные действия; малоинформативные страницы отбора товаров могут ограничиваться → фильтры держим в noindex, пока у них нет уникального наполнения. |
| Яндекс | [Как правильно написать title](https://yandex.ru/support/webmaster/ru/search-results/title) | Без общих и переоптимизированных заголовков, бренд — в конце → шаблон «{название} — … \| Barbax». |
| Яндекс | [Как правильно составить description](https://yandex.ru/support/webmaster/ru/indexing-options/description) | Уникальный description на каждой странице, с ценой, цветом и доставкой; шаблонные описания могут не показываться → описания ниже уникальны и содержат цену/доставку. |
| Яндекс | [Заголовок и описание](https://yandex.ru/support/webmaster/ru/search-results/title-and-description) | Сниппет собирается из title, description, текста и Schema.org → важно согласовать все источники. |
| Яндекс | [Формирование быстрых ссылок](https://yandex.ru/support/webmaster/ru/search-results/quick-links) | Быстрые ссылки строятся автоматически по популярным разделам; нужны короткие понятные названия и меню → рекомендации «быстрые ссылки» в блоках страниц. |
| Яндекс | [Использование файла robots.txt](https://yandex.ru/support/webmaster/ru/controlling-robot/robots-txt) | Disallow не гарантирует исключение из поиска, для удаления нужен noindex → фильтры закрыты `noindex` (метатег), а не Disallow; бренд-дубли `/werkel`, `/werkel-official` — 301 на главную. |
| Яндекс | [Директива Clean-param](https://yandex.ru/support/webmaster/ru/robot-workings/clean-param) | Clean-param предпочтительнее Disallow для параметров → добавлена секция для Яндекса. |
| Яндекс | [Метатеги](https://yandex.ru/support/webmaster/ru/controlling-robot/metatags) | Яндекс использует description, robots; при запрете в robots.txt метатег не действует. |
| Яндекс | [Использование файла Sitemap](https://yandex.ru/support/webmaster/ru/controlling-robot/sitemap) | Sitemap не гарантирует индексирование; lastmod необязателен → но если указан, должен быть точным. |
| Яндекс | [Канонический адрес страницы](https://yandex.ru/support/webmaster/ru/robot-workings/canonical) | canonical — рекомендация, игнорируется при цепочках/редиректах; self-canonical допустим → canonical на всех категориях. |
| Яндекс | [Обработка редиректов](https://yandex.ru/support/webmaster/ru/robot-workings/managing-redirects) | 301 — постоянный → для старых URL только 301. |
| Яндекс | [Дублирование страниц](https://yandex.ru/support/webmaster/ru/robot-workings/double) | Товар в нескольких категориях — естественный дубль; решения: 301, canonical, noindex. |
| Яндекс | [Чем плохи дубли](https://yandex.ru/support/webmaster/ru/yandex-indexing/about-doubles) | http/https, www, слеш, GET-параметры → 301 на одно зеркало. |
| Яндекс | [Информация о товарах](https://yandex.ru/support/webmaster/ru/supported-schemas/goods-prices) | Product обязательно с offers; для страниц со списком — OfferCatalog, продуктовый сниппет не строится → Product только на карточках. |
| Яндекс | [Навигационные цепочки](https://yandex.ru/support/webmaster/ru/supported-schemas/navigation-links) | BreadcrumbList в JSON-LD, рекомендуют до трёх элементов → короткие крошки. |
| Яндекс | [Вопросы и ответы на мобильной выдаче](https://yandex.ru/support/webmaster/ru/supported-schemas/q-and-a) | Поддерживается QAPage (один вопрос); FAQPage не документирован → FAQ ставим ради пользователей и Алисы, без гарантии сниппета. |
| Яндекс | [Региональность](https://yandex.ru/support/webmaster/ru/site-geography/site-region) | Регион задаётся в Вебмастере/Бизнесе; регион не исключает показ в других регионах → для доставки по РФ не привязываться только к Москве в текстах. |
| Яндекс | [Информация об организации](https://yandex.ru/support/webmaster/ru/addresses-organizations/organization-info) | Данные об организации — через Яндекс Бизнес или Schema.org. |
| Яндекс | [Товарный сниппет](https://yandex.ru/support/webmaster/ru/search-appearance/product) | Товарный сниппет — через YML-фид в Яндекс Товарах. |
| Яндекс | [Товары и цены](https://yandex.ru/support/webmaster/ru/goods-prices/shop-owners) | Программа закрыта → используйте Schema.org и YML. |
| Яндекс | [Индексирование сайта с помощью счетчика Метрики](https://yandex.ru/support/webmaster/ru/indexing-options/link-metrica) | Связка Метрики и Вебмастера ускоряет обход. |
| Яндекс | [Подключение модуля для OpenCart](https://yandex.ru/support/metrica/ru/ecommerce/opencart) | Официальный бесплатный модуль электронной коммерции для OpenCart 2.3+. |
| Яндекс | [Какие аспекты влияют на ранжирование (ЭПОС)](https://yandex.ru/support/webmaster/ru/epos) | Экспертность, полезность, оригинальность, содержательность; товар не в наличии или без доставки в регион проигрывает → показываем наличие и доставку по РФ. |
| Яндекс | [Дополнительные сигналы для ранжирования](https://yandex.ru/support/webmaster/ru/yandex-indexing/service-quality) | Учитывается недобросовестное поведение бизнеса → честные формулировки, реквизиты. |
| Яндекс | [Использование SEO-текстов](https://yandex.ru/support/webmaster/ru/threat/seo-text) | Переоптимизация и скрытый текст — нарушения → тошнота ≤ 3–5 %, тексты видимы целиком. |
| Яндекс | [Малополезный контент](https://yandex.ru/support/webmaster/ru/threat/useless-content) | Копии описаний производителя — малополезный контент → тексты написаны заново. |
| Яндекс | [Недобросовестные действия](https://yandex.ru/support/webmaster/ru/threat/unfair-actions) | Обман покупателей об условиях продажи — нарушение → не называть сайт «официальным» без оснований. |
| Яндекс | [Баден-Баден и нарушения на сайте](https://webmaster.yandex.ru/blog/baden-baden-i-narusheniya-na-sayte) | Алгоритм наказывает переоптимизированные тексты → контроль плотности ключей. |
| Яндекс | [Яндекс и поисковая оптимизация](https://yandex.ru/company/rules/optimization/) | Покупные SEO-ссылки, дорвеи и переоптимизация осуждаются → только white-hat. |

## 2. Google Search Central

| Источник | Страница | Вывод для barbax.ru |
|---|---|---|
| Google | [Spam Policies for Google Web Search](https://developers.google.com/search/docs/essentials/spam-policies) | Keyword stuffing, doorway, scaled content abuse → нет дорвеев и массовых шаблонных текстов. |
| Google | [SEO Starter Guide](https://developers.google.com/search/docs/fundamentals/seo-starter-guide) | meta keywords не используется; нет «магического» объёма текста → объём текста подчинён пользе. |
| Google | [Creating Helpful, Reliable, People-First Content](https://developers.google.com/search/docs/fundamentals/creating-helpful-content) | Доверие — главный компонент E-E-A-T → реквизиты, авторы, условия. |
| Google | [Merchant listing structured data](https://developers.google.com/search/docs/appearance/structured-data/merchant-listing) | Разметка товара — на страницах, где товар можно купить, одна карточка = один товар. |
| Google | [Breadcrumb (BreadcrumbList)](https://developers.google.com/search/docs/appearance/structured-data/breadcrumb) | Минимум 2 элемента, отражать путь пользователя; с 2025 г. показывается только на десктопе. |
| Google | [Organization](https://developers.google.com/search/docs/appearance/structured-data/organization) | OnlineStore для интернет-магазина, на главной или «О компании». |
| Google | [Carousel (ItemList)](https://developers.google.com/search/docs/appearance/structured-data/carousel) | Товары в карусели не поддерживаются. |
| Google | [Latest Search Documentation Updates (FAQ)](https://developers.google.com/search/updates#removing-faq-rich-result) | FAQ-сниппеты не показываются с 7 мая 2026 → FAQPage без ожиданий по сниппету. |
| Google | [Farewell, Sitelinks Search Box](https://developers.google.com/search/blog/2024/10/sitelinks-search-box) | Поле поиска в сниппете удалено → SearchAction необязателен. |
| Google | [Core Web Vitals](https://developers.google.com/search/docs/appearance/core-web-vitals) | LCP ≤ 2,5 с, INP < 200 мс, CLS < 0,1. |
| Google | [Mobile-first indexing](https://developers.google.com/search/docs/crawling-indexing/mobile/mobile-sites-mobile-first-indexing) | Индексируется мобильная версия; контент не прятать за взаимодействием. |
| Google | [Title links](https://developers.google.com/search/docs/appearance/title-link) | Описательные, краткие title без переспама. |
| Google | [Meta descriptions](https://developers.google.com/search/docs/appearance/snippet) | Уникальные, для товаров — цена и производитель; можно генерировать программно. |
| Google | [Specify a canonical](https://developers.google.com/search/docs/crawling-indexing/consolidate-duplicate-urls) | Редирект и canonical — сильные сигналы; robots.txt не для канонизации. |
| Google | [Build and Submit a Sitemap](https://developers.google.com/search/docs/crawling-indexing/sitemaps/build-sitemap) | priority/changefreq игнорируются; lastmod — только точный. |
| Google | [Pagination Best Practices](https://developers.google.com/search/docs/specialty/ecommerce/pagination-and-incremental-page-loading) | У каждой страницы свой URL, не канонизировать на первую; rel=next/prev не используются. |
| Google | [Image SEO](https://developers.google.com/search/docs/appearance/google-images) | alt — важнейший атрибут, информативные имена файлов. |
| Google | [URL Structure](https://developers.google.com/search/docs/crawling-indexing/url-structure) | Транслит допустим, дефисы предпочтительнее. |
| web.dev | [Web Vitals](https://web.dev/articles/vitals) | Пороги «хорошо»: LCP ≤ 2,5 с, INP ≤ 200 мс, CLS ≤ 0,1 на 75-м перцентиле → лабораторный замер в `experiments/logs/cwv_lab_2026-12-01.md`. |

## 3. API Вордстата (сбор семантического ядра)

| Источник | Страница | Вывод для barbax.ru |
|---|---|---|
| Yandex Cloud | [Wordstat в Search API](https://aistudio.yandex.ru/docs/ru/search-api/concepts/wordstat) | Методы topRequests / dynamics / regions / getRegionsTree, частоты за 30 дней → ядро собрано через API (`wordstat.py`, `ws_collect.py`), а не экспертными оценками. |
| Yandex Cloud | [Квоты и лимиты Search API](https://aistudio.yandex.ru/docs/ru/search-api/concepts/limits) | 10 запросов/с, 1 млн запросов/ч, фраза ≤ 400 символов и ≤ 40 слов → клиент ограничивает частоту и кэширует ответы (1717 вызовов). |
| Yandex Cloud | [Тарифы Search API](https://aistudio.yandex.ru/docs/ru/search-api/pricing) | GetTop и Dynamics — 20 ₽, Regions — 50 ₽ за 1000 запросов, дерево регионов бесплатно → сбор ядра стоит десятки рублей; повторные запуски берут данные из кэша. |
| Yandex Cloud | [Операторы поиска Вордстата](https://aistudio.yandex.ru/docs/ru/search-api/concepts/search-operators) | `"…"` и `!` дают точную частоту → для ключей ядра посчитана и широкая, и точная частота. |
| Yandex Cloud | [Wordstat.GetTop (API reference)](https://aistudio.yandex.ru/docs/ru/search-api/api-ref/Wordstat/getTop) | `numPhrases` ≤ 2000, параметр `regions` → регион 225 (Россия) для всего ядра. |

## 4. Факты в статьях блога и текстах

| Источник | Страница | Где использовано |
|---|---|---|
| Нормативы | [ПУЭ, глава 7.1 (электроустановки жилых и общественных зданий)](https://pravo.ppt.ru/pravila/73574) | Высоты установки розеток и выключателей, требования к ванным комнатам → статьи о монтаже и выборе. |
| Нормативы | [ПУЭ, раздел 1 (приказ Минэнерго РФ от 08.07.2002 № 204), п. 1.1.29](https://legalacts.ru/doc/prikaz-minenergo-rf-ot-08072002-n-204/) | Цветовая маркировка нулевого и защитного проводников → статьи о подключении. |
| Нормативы | [ПУЭ, раздел 6 «Электрическое освещение», п. 6.6.28](https://legalacts.ru/doc/pravila-ustroistva-elektroustanovok-razdel-6-elektricheskoe-osveshchenie/) | Выключатель разрывает фазный провод; высоты установки → статьи о выключателях. |
| Нормативы | [ПУЭ п. 2.1.37 (dnaop.com)](https://dnaop.com/html/41439_2.html) | Соединение проводов → статья о ретро-проводке. Подтверждено только украинским источником, проверить до публикации. |
| Нормативы | [СП 256.1325800.2016 «Электроустановки жилых и общественных зданий»](https://meganorm.ru/Data2/1/4293751/4293751598.htm) | Современные требования к розеточным группам и УЗО → статьи о выборе розеток и автоматики. |
| Производитель | [werkel.ru](https://werkel.ru/): главная, /brand, /contacts, /patents, карточки W1171501, W1181001, W1171701, W1142101, W1155101 | Характеристики механизмов (ток, схема подключения, совместимость рамок) → факты в статьях и карточках; тексты написаны заново, не скопированы. |
| Стандарт | [ANSI/TIA-568](https://en.wikipedia.org/wiki/ANSI/TIA-568) | Схемы T568A/T568B → статья о подключении компьютерной розетки. |

Факты, которые подтвердить по этим источникам не удалось, перечислены в `SEO_REPORT_FINAL.md` («Что нужно
проверить владельцу»). Их нужно проверить до публикации статей.

## 5. Собственные данные

| Данные | Файл | Что из них следует |
|---|---|---|
| Обход 1297 адресов сайта | `data/pages_audit.csv`, `experiments/seo_audit/audit_stats.py` | Таблицы `SEO_AUDIT.md`: дубли, длины мета, canonical, H1, 404/500 |
| Ответы API Вордстата (1729 вызовов) | `data/wordstat_raw.jsonl` | `keywords_core.csv` (1153 ключа), `data/keywords_rejected.csv` (13 921 отброшенная фраза с причиной) |
| Лабораторный замер скорости | `experiments/logs/cwv_lab_2026-12-01.md` | LCP и CLS в «зелёной» зоне; у 8–11 картинок на странице нет `width/height` |
| Проверки качества текстов | `experiments/seo_audit/test_quality.py` | Длины, уникальность, плотность — `SEO_REPORT_FINAL.md` |

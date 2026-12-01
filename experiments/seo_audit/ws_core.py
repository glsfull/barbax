#!/usr/bin/env python3
"""Step 2 of the semantic core: turn cached Wordstat data into keywords_core.csv.

Input : data/wordstat_raw.jsonl (written by ws_collect.py / wordstat.py, real Wordstat API answers)
        data/pages_audit.csv     (list of existing site pages, to validate target URLs)
        [optional] audit.jsonl   (crawl extract with product SKU codes -> article queries go to product cards)
Output: keywords_core.csv (repo root) + data/keywords_rejected.csv (what was dropped and why)

Every phrase gets exactly ONE target page (no cannibalisation): the rules below are ordered from the most
specific (blog how-to, colour of a frame series, sub-category) to the most generic (brand -> home page) and
the first matching rule wins. `check()` verifies that no two pages share a key or a word-set variant of it.

Usage:
    python3 -I ws_core.py [audit.jsonl] [--exact]
        --exact  additionally ask Wordstat for the exact-match frequency ("!word !word") of every selected key
                 (needs YC_API_KEY / YC_FOLDER_ID, 1 request per key, answers are cached).
"""
import csv
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, '..', '..'))
RAW = os.path.join(REPO, 'data', 'wordstat_raw.jsonl')
B = 'https://barbax.ru'

BRAND = r'(werkel|веркел|веркль|werkell|верке?ль)'
CITIES = {'москв': 'Москва', 'спб': 'Санкт-Петербург', 'петербург': 'Санкт-Петербург', 'питер': 'Санкт-Петербург',
          'новосибирск': 'Новосибирск', 'екатеринбург': 'Екатеринбург', 'казан': 'Казань', 'нижн': 'Нижний Новгород',
          'челябинск': 'Челябинск', 'красноярск': 'Красноярск', 'самар': 'Самара', 'уф': 'Уфа', 'ростов': 'Ростов-на-Дону',
          'омск': 'Омск', 'краснодар': 'Краснодар', 'воронеж': 'Воронеж', 'перм': 'Пермь', 'волгоград': 'Волгоград',
          'тюмен': 'Тюмень', 'саратов': 'Саратов', 'сочи': 'Сочи', 'калининград': 'Калининград', 'тверь': 'Тверь',
          'минск': None, 'казахстан': None, 'алмат': None, 'астан': None, 'ташкент': None, 'бишкек': None}

# Phrases that cannot be served honestly by a Werkel-only shop (other brands, marketplaces, other meanings).
DROP = [
    (r'schneider|шнайдер|legrand|легранд|abb\b|абб\b|lezard|лезард|simon|симон|gira|гира|jung|юнг|berker|беркер|'
     r'livolo|ливоло|xiaomi|ксиаоми|сяоми|aqara|акара|voltum|systeme|систем электрик|donel|донел|elektrostandard|'
     r'электростандарт|makel|макел|viko|вико|lexman|лексман|iek|иэк|экф|ekf|дкс|dkc|onekeyelectro|liregus|'
     r'хегель|hegel|bylectrica|рондо|unica|юника|atlas design|атлас дизайн|glossa|глосса|etude|этюд|blanca|бланка|'
     r'valena|валена|sedna|седна|merten|мертен|inspire|feron|фер[оа]н|tdm|тдм|universal|'
     r'werkstatt|werk\b|wirquin|tuya|туя|sonoff|сонофф|yeelight|tp-?link|digma|hiper|hager|хагер|'
     r'kopp|копп|ritter|риттер|арлайт|arlight|caleo|калео|теплолюкс|eberle|devi|деви|thermo|терморег.*rtc|'
     r'electrolux|электролюкс|ballu|баллу|equation|эквейшн|elsie|эльси|fede|феде|venezia|meyrin|vilma|вилма|'
     r'chint|чинт|кэаз|dekraft|декрафт|bironi|бирони|retrika|ретрика|villaris|виларис|gl[ao]ss|kontakt|контакт ', 'другой бренд'),
    (r'озон|ozon|авито|avito|леруа|лемана|lemana|leroy|wildberries|вайлдбер|\bвб\b|\bwb\b|этм\b|маркет|market|'
     r'минимир|minimir|петрович|\bobi\b|\bоби\b|ситилинк|dns\b|днс\b|всеинструменты|220 ?вольт|касторам|castorama|'
     r'максидом|мвидео|эльдорадо|алиэкспресс|aliexpress|\bали\b|яндекс|алис[аы]|shop\b|шоп\b|кастрама', 'маркетплейс/другой магазин'),
    (r'\bавто\b|автомобил|машин|ваз|лада|газел|камаз|приор|нива|уаз|мото|скутер|велосип|массы|концев|стоп ?сигнал|'
     r'зажиган|стеклоподъ|\bфар[аы]?\b|габарит|печк|кондиционер|стиральн|холодильн|духовк|плит[аы]|бойлер|'
     r'ноутбук|компьютер(?!н)|телефон|айфон|iphone|samsung|андроид|android|пк\b|клавиатур|мыш[ьи]|'
     r'майнкрафт|minecraft|игр[аыу]|мульт|рисун|раскраск|картинк|мем\b|анекдот|песн|фильм|сериал|'
     r'аквариум|прибор|станок|насос|двигател|генератор|трансформатор|щит(?!ок)|рубильник|пакетн|кулачков|'
     r'кнопк[аи] (пуск|стоп)|тумблер|реле времени|контактор|пускател|частотн|вентилятор|вытяжк|'
     r'бесплатно|скачать|pdf|дxf|dwg|чертеж|гост\b|снип|пуэ|вакансии|\bработа\b|зарплат|оптом|\bопт\b|\bб ?у\b|ремонт|'
     r'не работает|сломал|искрит|греется|трещит|щелкает|wl\d|\bpro\b|\bпро\b|split|senso|frame|swedish|фото|'
     r'j lo|айвазов|овезов|edel|idel|alumax|qalla|ооо\b|\bрн\b|блок алисы|своими руками из|термопредохр|'
     r'для (котла|бойлера|инкубатора|террариума|теплицы|аквариума|погреба|обогревател)', 'другое значение / нецелевое'),
    (r'^' + BRAND + r'\w* \d$|^\d ' + BRAND + r'\w*$', 'неоднозначно (бренд + цифра)'),
    (r'лампочк|таймер|\bка\b|\bли\b|\bва\b|ва ?47|ухл|кэаз|характеристик|\bтипы\b|\d[pрп]\b|\d+ ?а\b|\d+ ?ка\b|'
     r'\bc\b|метров|катушк|силов|\d+ ?м\b', 'нецелевая формулировка'),
]

# Info pages and planned articles (new URLs) — informational intent.
BLOG = {
    'prohodnoj': ('/kak-podklyuchit-prohodnoj-vyklyuchatel', 'Статья: как подключить проходной и перекрёстный выключатель'),
    'dvuhklav': ('/kak-podklyuchit-dvuhklavishnyj-vyklyuchatel', 'Статья: как подключить двухклавишный выключатель'),
    'podkl': ('/kak-podklyuchit-vyklyuchatel-i-rozetku-werkel', 'Статья: как подключить выключатель и розетку Werkel'),
    'termo': ('/kak-vybrat-termoregulyator-dlya-teplogo-pola', 'Статья: как выбрать и подключить терморегулятор тёплого пола'),
    'ramka': ('/kak-vybrat-ramku-werkel', 'Статья: как выбрать рамку и собрать блок'),
    'razobrat': ('/kak-razobrat-rozetku-werkel', 'Статья: как разобрать розетку и выключатель Werkel'),
    'retro': ('/retro-provodka-v-derevyannom-dome', 'Статья: ретро-проводка в деревянном доме'),
    'vysota': ('/vysota-ustanovki-rozetok', 'Статья: высота установки розеток и выключателей'),
    'brand': ('/werkel-chej-brend', 'Статья: Werkel — чей бренд, где производится, сравнение'),
    'usb': ('/kak-vybrat-usb-rozetku', 'Статья: как выбрать USB-розетку'),
    'dimmer': ('/kak-podklyuchit-dimmer', 'Статья: как выбрать и подключить диммер'),
    'datchik': ('/kak-podklyuchit-datchik-dvizheniya', 'Статья: как подключить датчик движения'),
    'internet': ('/kak-podklyuchit-internet-rozetku-rj45', 'Статья: как подключить интернет-розетку RJ-45'),
}
# Articles are published as ocStore information pages (the blog route returns HTTP 500 on the live site).
ARTICLES = {v[0] for v in BLOG.values()}

INFO_PAGES = {
    'instr': ('/rukovodstvo_po_ehkspluatacii', 'Инструкции по эксплуатации'),
    'obzor_podsv': ('/obzor_vyklyuchatelya_s_podsvetkoj_werkel', 'Обзор: выключатель с подсветкой'),
    'obzor_sens': ('/obzor_sensornogo_vyklyuchatelya_s_podsvetkoj_werkel', 'Обзор: сенсорный выключатель'),
}
INFO_RE = (r'как |^как|подключ|схем|установк|установить|\bмонтаж\b|своими руками|инструкц|что такое|какой|какая|какие|какую|'
           r'чем отлич|отличие|разобрать|разбор|снять|вытащ|отсоедин|открыва|высот|расстояни|чей|чья|чье|чьи|'
           r'страна|производ(ит|ств)|где производ|что за|\bкто\b|обзор|сравнен|\bили\b|аналог|лучше|отзыв|сколько ампер|'
           r'на сколько|мощност|своими|почему|можно ли|нужно ли')

R = '/rozetki_i_vyklyuchateli'
V = R + '/vyklyuchateli-werkel'
N = R + '/nakladnye_rozetki_i_vyklyuchateli_werkel'
T = '/termoregulyatory_werkel'
A = '/avtomaticheskie-vyklyuchateli'
F = '/ramki_werkel'

SERIES = [  # (regex, slug, name) — the longest names first
    (r'favorit\s*runda|фаворит\s*рунда', 'ramki_favorit_runda', 'Favorit Runda'),
    (r'antik\s*runda|антик\s*рунда', 'ramki_antik_runda_werkel', 'Antik Runda'),
    (r'snabb\s*basic|снабб?\s*басик|\bbasic\b', 'ramki_snabb_basic_werkel', 'Snabb Basic'),
    (r'favorit|фаворит', 'ramki_favorit', 'Favorit'), (r'stark|старк', 'ramki_stark', 'Stark'),
    (r'snabb|снабб?', 'ramki_snabb', 'Snabb'), (r'palacio|паласио|палацио|gracia', 'ramki_palacio', 'Palacio'),
    (r'antik|антик', 'ramki_antik', 'Antik'), (r'legend|легенд', 'ramki_legend', 'Legend'),
    (r'stream|стрим', 'ramki_stream', 'Stream'), (r'elite|элит', 'ramki_elite', 'Elite'),
    (r'baguette|багет', 'ramki_baguette', 'Baguette'), (r'platinum|платинум', 'ramki_platinum', 'Platinum'),
    (r'acrylic|акрил', 'ramki_acrylic', 'Acrylic'), (r'aluminium|алюмини', 'ramki_aluminium', 'Aluminium'),
    (r'fiore|фиоре', 'ramki_fiore', 'Fiore'), (r'hammer|хаммер', 'ramki_hammer', 'Hammer'),
    (r'diamant|диамант', 'ramki_diamant', 'Diamant'), (r'metallic|металлик', 'ramki_metallic', 'Metallic'),
    (r'\bslab\b|слаб', None, 'Slab'),
]
COLOURS = [  # (regex, slug fragment) — checked against the colour pages of the matched series
    (r'бел\w* золот', 'beloe-zoloto'), (r'слонов\w* кост', 'slonovaya'), (r'серо ?коричнев', 'sero-korichnevyj'),
    (r'черн\w* алюмин', 'chernyj_alyuminij'), (r'коричнев\w* алюмин', 'korichnevyj-alyuminij'),
    (r'шампань', 'shampan'), (r'бел', 'belyj'), (r'черн', 'chernyj'), (r'графит', 'grafit'), (r'серебр', 'serebryanyj'),
    (r'бронз', 'bronza'), (r'айвори|ivory', 'ajvori'), (r'дымчат', 'dymchatyj'), (r'мокк', 'mokko'), (r'латте', 'latte'),
    (r'\bсер(ый|ая|ые)\b', 'seryj'), (r'молочн', 'molochnyj'), (r'коричнев', 'korichnevyj'), (r'жемчуж', 'zhemchuzhnyj'),
    (r'натуральн\w* стекл', 'naturalnoe_steklo'), (r'перламутр', 'perlamutrovyj'), (r'венге', 'venge'),
    (r'орех', 'orekh'), (r'бук', 'buk'), (r'зеркальн', 'zerkalnyj'), (r'хром', 'hrom'), (r'алюмини', 'alyuminij'),
]


def rule(phrase):
    """Return (cluster, path, kind) for a normalised phrase, or None if no rule applies."""
    p = phrase
    has = lambda rx: re.search(rx, p) is not None  # noqa: E731
    info = has(INFO_RE)
    # ---- informational: how-to / brand questions -> articles and info pages
    if info:
        if has(r'отзыв') and not has(r'как|схем|подключ'):
            info = False  # "werkel отзывы" — commercial investigation, handled by product rules below
        elif has(BRAND) and has(r'чей|чья|чье|чьи|страна|производ|что за|\bкто\b|аналог|сравнен|\bили\b|лучше|отзыв'):
            return BLOG['brand'][1], BLOG['brand'][0], 'info'
        elif has(r'инструкц') and not has(r'терморег|(?<!свето)регулятор|теплого|пол[ау]?\b'):
            return INFO_PAGES['instr'][1], INFO_PAGES['instr'][0], 'info'
        elif has(r'разобрать|разбор|снять|вытащ|отсоедин|открыва|снимается'):
            return BLOG['razobrat'][1], BLOG['razobrat'][0], 'info'
        elif has(r'высот|расстояни'):
            return BLOG['vysota'][1], BLOG['vysota'][0], 'info'
        elif has(r'терморег|(?<!свето)регулятор|теплого|теплый|термостат|датчик пола|датчик теплого'):
            return BLOG['termo'][1], BLOG['termo'][0], 'info'
        elif has(r'диммер|димер|светорегулятор'):
            return BLOG['dimmer'][1], BLOG['dimmer'][0], 'info'
        elif has(r'датчик движ|датчиком движ'):
            return BLOG['datchik'][1], BLOG['datchik'][0], 'info'
        elif has(r'проходн|перекрест|с двух мест|из двух мест|с трех мест'):
            return BLOG['prohodnoj'][1], BLOG['prohodnoj'][0], 'info'
        elif has(r'двухклавиш|двойн\w* выключ|2 клавиш|2кл|двух клавиш'):
            return BLOG['dvuhklav'][1], BLOG['dvuhklav'][0], 'info'
        elif has(r'сенсорн'):
            return INFO_PAGES['obzor_sens'][1], INFO_PAGES['obzor_sens'][0], 'info'
        elif has(r'подсветк') and has(r'выключ'):
            return INFO_PAGES['obzor_podsv'][1], INFO_PAGES['obzor_podsv'][0], 'info'
        elif has(r'usb|юсб|type ?c|зарядк'):
            return BLOG['usb'][1], BLOG['usb'][0], 'info'
        elif has(r'интернет(?! ?магазин)|rj ?45|ethernet|компьютерн|lan\b|витая пара'):
            return BLOG['internet'][1], BLOG['internet'][0], 'info'
        elif has(r'ретро|retro|винтаж|vintage|наружн\w* провод|открыт\w* провод|изолятор|витой|вит\w* провод') and not has(r'вит\w* пар'):
            return BLOG['retro'][1], BLOG['retro'][0], 'info'
        elif has(r'рамк'):
            return BLOG['ramka'][1], BLOG['ramka'][0], 'info'
        elif has(r'подключ|схем|установ|монтаж|как |^как|своими'):
            if not has(BRAND + r'|розетк|выключ|переключ'):
                return None
            return BLOG['podkl'][1], BLOG['podkl'][0], 'info'
        elif has(r'какой|какая|какие|какую|мощност|сколько|ампер'):
            if has(r'розетк') and not has(r'выключ'):
                return 'Розетки', R + '/rozetki_werkel', 'cat'
            return BLOG['podkl'][1], BLOG['podkl'][0], 'info'
        info = False
    # ---- commercial
    if has(r'официальн|\bсайт|\bru\b|\bру\b|https|www|офф'):
        if not has(BRAND):
            return None
        return 'Бренд: навигационные (поиск сайта бренда)', '/', 'nav'
    if has(r'barbax|барбакс'):
        return 'Бренд: навигационные (поиск сайта бренда)', '/', 'nav'
    if has(r'автомат|узо|дифавтомат|диф ?автомат|реле напряж|клемм|ваго|wago|модульн\w* (оборудован|устройств)'):
        if has(r'узо'):
            return 'УЗО', A + '/ustrojstva_zashchitnogo_otklyucheniya', 'cat'
        if has(r'диф'):
            return 'Дифавтоматы', A + '/differencialnye_avtomaty', 'cat'
        if has(r'клемм|ваго|wago'):
            return 'Клеммники', A + '/klemmniki', 'cat'
        if has(r'автомат') and not has(r'выключател[ьяи]? (одно|двух|трех|с подсв)|сенсор'):
            return 'Автоматические выключатели', A, 'cat'
        if has(r'реле напряж|модульн'):
            return 'Автоматические выключатели', A, 'cat'
    if has(r'удлинит|сетевой фильтр|колодк'):
        return 'Удлинители', '/udliniteli-werkel', 'cat'
    if not has(r'диммер|димер') and has(r'подсветк\w* (лестниц|ступен)|лестниц|ступен|светильник|led|светодиодн\w* подсв|подсветка ' + BRAND + r'$|^подсветка$|'
           r'^' + BRAND + r' подсветка$|подсветка встраиваем|встраиваем\w* подсветк|подсветка для'):
        if not has(r'выключ|клавиш|розетк|блок'):
            return 'LED-подсветка', '/led_podsvetka', 'cat'
    if has(r'терморег|(?<!свето)регулятор (тепл|пол)|(?<!свето)регулятор ' + BRAND + r'|' + BRAND + r' регулятор|теплый пол|теплого пол|'
           r'термостат|датчик (тепл|пол)|теплым пол|для пола'):
        if has(r'механич|электромех'):
            return 'Механические терморегуляторы', T + '/termoregulyatory_werkel_mekhanicheskie', 'cat'
        if has(r'программир'):
            return 'Программируемые терморегуляторы', T + '/programmiruemye_termoregulyatory', 'cat'
        if has(r'умн|wi ?-?fi|вай ?фай|смартфон|приложен|алис'):
            return 'Умные терморегуляторы', T + '/umnye_termoregulyatory_werkel', 'cat'
        if has(r'сенсорн|электронн'):
            return 'Сенсорные терморегуляторы', T + '/termoregulyator-senser', 'cat'
        return 'Терморегуляторы (общий)', T, 'cat'
    if has(r'датчик'):
        return 'Датчики движения', R + '/datchiki_dvizheniya_werkel', 'cat'
    if has(r'жалюзи|рольстав|штор(?!к)|роллет'):
        return 'Управление жалюзи', R + '/upravlenie_zhalyuzi_werkel', 'cat'
    if has(r'подрозетник|монтажн\w* короб|коробк|распаечн|распаячн'):
        return 'Монтажные коробки', R + '/montazhnye_korobki_werkel', 'cat'
    if has(r'заглушк'):
        return 'Заглушки', R + '/vyvod_kabelya_werkel/zaglushki_vyklyuchatelej_i_rozetok_werkel', 'cat'
    if has(r'вывод\w* кабел|кабельн\w* вывод|выход кабел'):
        return 'Вывод кабеля', R + '/vyvod_kabelya_werkel', 'cat'
    retro = has(r'ретро|retro|винтаж|vintage|керамическ|фарфор|изолятор|витой|вит\w* провод|наружн\w* провод|открыт\w* провод') and not has(r'вит\w* пар')
    if retro or has(r'gall?ant|галл?ант|накладн|наружн|открыт\w* (монт|устан)'):
        if has(r'кабел|\bпровод|изолятор|витой'):
            return ('Ретро-кабель', '/kabel_retro', 'cat') if retro else \
                ('Кабели накладного монтажа', N + '/kabeli_dlya_nakladnogo_montazha_werkel', 'cat')
        if has(r'розетк'):
            if retro:
                if has(r'интернет|rj|телефон|тв\b|телевиз|ethernet|компьютер'):
                    return 'Коммуникационные ретро-розетки', N + '/rozetki_nakladnogo_montazha_werkel/kommunikacionnye_retro_rozetki', 'cat'
                return 'Ретро-розетки', N + '/rozetki_nakladnogo_montazha_werkel/rozetki_werkel_retro', 'cat'
            return 'Розетки накладного монтажа', N + '/rozetki_nakladnogo_montazha_werkel', 'cat'
        if has(r'выключ|переключ|диммер|клавиш'):
            if retro:
                return 'Ретро-выключатели', N + '/vyklyuchateli_nakladnogo_montazha_werkel/vyklyuchatel_retro_werkel', 'cat'
            return 'Выключатели накладного монтажа', N + '/vyklyuchateli_nakladnogo_montazha_werkel', 'cat'
        if has(r'рамк'):
            return 'Рамки накладного монтажа', N + '/ramki_nakladnogo_montazha_werkel', 'cat'
        if has(r'монтажн|колодк|основан|аксессуар|ролик'):
            return 'Аксессуары накладного монтажа', N + '/aksessuary_dlya_nakladnogo_montazha', 'cat'
        if retro:
            return 'Vintage (ретро-коллекция)', '/vintage-werkel', 'cat'
        return 'Накладной монтаж', N, 'cat'
    if has(r'кабел|\bпровод') and not has(r'вит\w* пар'):
        return 'Ретро-кабель', '/kabel_retro', 'cat'
    # ---- frame series and colours
    for rx, slug, _name in SERIES:
        if has(rx) and slug:
            base = F + '/' + slug
            for crx, frag in COLOURS:
                if has(crx):
                    hit = [u for u in COLOUR_PAGES if u.startswith(base + '/') and frag.replace('_', '-') in u.replace('_', '-')]
                    if hit:
                        hit.sort(key=lambda u: ('matov' in u) != has(r'матов'))
                        return 'Цвет серии ' + _name, hit[0], 'cat'
            return 'Серия ' + _name, base, 'cat'
        if has(rx) and not slug:
            return None  # Slab has no own page on the site -> rejected
    if has(r'runda|рунда') or has(r'^(рамк|рамоч)|(рамк|рамоч)\w* (для|под|на) '):
        return 'Рамки (общий)', F, 'cat'
    # ---- switch types
    sw = has(r'выключ|переключ|клавиш|кнопк|звон(о)?к|блок\w* (led )?подсветк')
    if has(r'перекрест'):
        return 'Перекрестные выключатели', V + '/perekrestnye_vyklyuchateli', 'cat'
    if has(r'проходн|с двух мест|самовозврат'):
        return 'Проходные выключатели', V + '/prohodnye_vyklyuchateli_werkel', 'cat'
    if has(r'диммер|димер|светорегулятор|регулятор (света|яркост)|поворотн'):
        return 'Диммеры', V + '/dimmer', 'cat'
    if has(r'карточн|карт ?ридер|для отел|ключ ?карт'):
        return 'Карточные выключатели', V + '/kartochnye_vyklyuchateli_werkel', 'cat'
    if has(r'сенсорн|умн\w* выключ|умн\w* сенсор|' + BRAND + r' умн|радио|беспроводн\w* выключ|с пульт'):
        return 'Сенсорные выключатели', V + '/sensornyj_vyklyuchatel_werkel', 'cat'
    if sw and has(r'подсветк|индикатор'):
        return 'Выключатели с подсветкой', V + '/vyklyuchateli_s_podsvetkoj', 'cat'
    if sw and has(r'двухклавиш|двух клавиш|2 ?х? ?клавиш|2кл|двойн|выключател\w* 2\b|переключатель 2|' + BRAND + r' выключатель 2'):
        return 'Двухклавишные выключатели', V + '/dvuhklavishnye_vyklyuchateli_werkel', 'cat'
    if sw and has(r'три выключател|трехклавиш|трех клавиш|3 ?х? ?клавиш|тройн|выключател\w* 3\b|\b3 ' + BRAND):
        return 'Трехклавишные выключатели', V + '/tryohklavishnyj_vyklyuchatel_werkel', 'cat'
    if sw and has(r'одноклавиш|одно клавиш|1 клавиш|одинарн|выключател\w* 1\b'):
        return 'Одноклавишные выключатели', V + '/odnoklavishnye_vyklyuchateli_werkel', 'cat'
    if has(r'накладк|лицев\w* панел'):
        return 'Накладки и клавиши', R + '/nakladki_i_klavishi_werkel', 'cat'
    if has(r'клавиш|кнопк|звон(о)?к') and not has(r'(^|\s)клавишн\w* (выключ|переключ)'):
        return 'Клавиши и кнопки', V + '/klavishi_i_knopki', 'cat'
    if has(r'розетк') and sw:
        return 'Розетки и выключатели (общий раздел)', R, 'cat'
    if sw:
        return 'Выключатели (общий)', V, 'cat'
    if has(r'розетк|розеточн|шторк|заземлен|usb|юсб|rj ?45|ethernet|интернет(?! ?магазин)|hdmi|тв\b|телевиз|ip ?44|влаго|акустич|зарядк|type ?c'):
        return 'Розетки', R + '/rozetki_werkel', 'cat'
    if has(r'рамк|рамоч|\bпост|frame|стекл'):
        return 'Рамки (общий)', F, 'cat'
    if has(r'механизм|электрофурнитур|электроустановочн|электрик|электротовар|электрооборуд|фурнитур|конструктор|'
           r'встраиваем|скрыт|цвет|белый|черн|бел|шампань|графит|серебр|никель|слонов|айвори|бронз|золот|рифлен|'
           r'матов|глянц|хром|серо|дымчат|перламутр|серый|алюмин'):
        return 'Розетки и выключатели (общий раздел)', R, 'cat'
    if has(BRAND + r'|купить|магазин|каталог|цен[аы]|стоимост|интернет|доставк|серии|коллекц|отзыв|шоурум|фирм|бренд'):
        if has(BRAND) or has(r'barbax'):
            if has(r'доставк|оплат'):
                return 'Оплата и доставка', '/oplata_i_dostavka', 'nav'
            if has(r'адрес|контакт|телефон'):
                return 'Контакты', '/contacts', 'nav'
            if has(r'акци|скидк|распродаж'):
                return 'Акции', '/specials', 'nav'
            return 'Бренд / главная', '/', 'brand'
    return None


def intent_of(phrase, kind):
    geo = next((c for k, c in CITIES.items() if re.search(r'(^|\s)' + k, phrase)), None)
    if kind == 'info':
        return 'информационный'
    if kind == 'nav':
        return 'навигационный'
    base = 'коммерческий (транзакционный)' if re.search(r'купить|цен[аы]|стоимост|заказ|магазин|недорог|интернет магазин|'
                                                       r'доставк|сколько стоит|прайс', phrase) else 'коммерческий'
    if re.search(r'отзыв', phrase):
        base = 'коммерческий (сравнение/отзывы)'
    return base + (' + гео: ' + geo if geo else '')


def tier(freq):
    return 'ВЧ' if freq >= 1000 else 'СЧ' if freq >= 100 else 'НЧ' if freq >= 20 else 'мНЧ'


def norm(s):
    s = s.lower().replace('ё', 'е')
    s = re.sub(r'[^\w\s\-+]', ' ', s)
    return re.sub(r'\s+', ' ', s).strip()


def load_raw(path=RAW):
    phr, seeds = {}, {}
    for line in open(path, encoding='utf-8'):
        rec = json.loads(line)
        method, body = rec['k'].split(' ', 1)
        body = json.loads(body)
        if method != 'topRequests' or body['phrase'].startswith('"'):
            continue
        seeds[norm(body['phrase'])] = int(rec['v'].get('totalCount', 0) or 0)
        for x in rec['v'].get('results', []):
            if 'count' in x:
                k = norm(x['phrase'])
                phr[k] = max(phr.get(k, 0), int(x['count']))
    for k, c in seeds.items():  # seed totalCount == its own broad frequency
        phr[k] = max(phr.get(k, 0), c)
    return phr, seeds


def load_exact(path=RAW):
    out = {}
    for line in open(path, encoding='utf-8'):
        rec = json.loads(line)
        method, body = rec['k'].split(' ', 1)
        body = json.loads(body)
        if method == 'topRequests' and body['phrase'].startswith('"'):
            out[body['phrase']] = int(rec['v'].get('totalCount', 0) or 0)
    return out


def exact_query(k):
    return '"' + ' '.join('!' + w if not w.startswith(('!', '+')) else w for w in k.split()) + '"'


def site_pages():
    pages = set()
    path = os.path.join(REPO, 'data', 'pages_audit.csv')
    for r in csv.DictReader(open(path, encoding='utf-8-sig'), delimiter=';'):
        if r['page_type'] not in ('error', 'filter'):
            pages.add(r['url'].replace(B, '') or '/')
    return pages


PAGES = site_pages()
COLOUR_PAGES = sorted(u for u in PAGES if u.startswith(F + '/') and u.count('/') == 3)


def sku_map(audit_path):
    """article code (lowercase, w/a + digits) -> product path, from the crawl extract."""
    m = {}
    if not audit_path or not os.path.exists(audit_path):
        return m
    for line in open(audit_path, encoding='utf-8'):
        d = json.loads(line)
        if d.get('kind', d.get('page_type')) != 'product' and not d.get('sku'):
            continue
        path = d['url'].replace(B, '')
        h1 = d.get('h1') or ''
        h1 = ' '.join(h1) if isinstance(h1, list) else h1  # extract.py stores every <h1> of the page
        for code in re.findall(r'\b[wa]\d{6,7}\b', ' '.join([d.get('sku') or '', d.get('model') or '', h1]).lower()):
            m.setdefault(code, path)
    return m


# Non-brand phrases are accepted only if every word belongs to the shop vocabulary and the phrase names a product
# the shop sells — this removes other meanings (car stereo frames, network "витая пара", UZO tripping, etc.).
GENERIC_VOCAB = re.compile(
    r'^(розетк|выключател|переключател|рамк|рамоч|терморегулятор|регулятор|термостат|тепл|пол|датчик|движени|'
    r'освещени|свет|диммер|подсветк|светодиод|led|лестниц|ступен|светильник|подрозетник|коробк|монтаж|заглушк|'
    r'вывод|кабел|провод|ретро|вит|удлинител|узо|дифавтомат|дифференциальн|автоматическ|автомат|клеммник|жалюзи|'
    r'рольстав|клавиш|кнопк|накладк|накладн|наружн|встраиваем|внутренн|скрыт|заземлен|шторк|usb|юсб|type|'
    r'интернет|rj|компьютерн|тв|телевиз|hdmi|акустическ|двойн|тройн|одинарн|двухклавиш|трехклавиш|одноклавиш|'
    r'проходн|перекрестн|сенсорн|механическ|электромеханическ|программируем|электронн|умн|wi|fi|wifi|карточн|'
    r'отел|дизайнерск|стеклянн|стекл|черн|бел|золот|шампань|цвет|пост|розеток|блок|для|с|со|и|в|на|под|от|'
    r'купить|цен|стоимост|магазин|заказ|недорог|каталог|мест|двух|трех|двумя|тремя|\d|как|подключ|схем|'
    r'установ|правильн|выбрат|выбор|какой|какая|какие|какую|высот|делат|расстояни|разобрат|снять|стен|кухн|'
    r'ванн|своими|рукам|сделат|одн|два|две|три|четыре|лампочк|точк|комнат|квартир|дом|электрик)')
GENERIC_ANCHOR = (r'розетк|выключател|переключател|терморегулятор|термостат|теплого пола|теплый пол|диммер|'
                  r'подрозетник|узо|дифавтомат|дифференциальн|клеммник|удлинител|датчик движени|жалюзи|ретро|'
                  r'витой провод|подсветк\w* (ступен|лестниц)|светильник\w* в подрозетник')


# Generic phrases whose intent the shop cannot satisfy (troubleshooting, services, other device classes).
GENERIC_DROP = (r'срабат|сработ|выбива|\bсуть\b|отлича|отличи|сверлен|установленн|hdmi|'
                r'подрозетник\w* для пол|^провод\w* (на|розетк)|^двойной провод|выключатель света на провод')


def generic_ok(k):
    return (re.search(GENERIC_ANCHOR, k) and not re.search(GENERIC_DROP, k)
            and all(GENERIC_VOCAB.match(w) for w in k.split()))


GENERIC_MIN = 300      # min broad frequency for a non-brand phrase
GENERIC_PER_PAGE = 8   # max non-brand phrases per target page (secondary keys of the page)


def build(audit_path=None):
    phr, seeds = load_raw()
    skus = sku_map(audit_path)
    by_words, rejected, chosen = {}, [], []
    for k, c in sorted(phr.items(), key=lambda x: -x[1]):
        wk = ' '.join(sorted(k.split()))
        if wk in by_words:  # word-order variant of a stronger phrase -> same key
            rejected.append((k, c, 'дубль словоформы/порядка слов: ' + by_words[wk]))
            continue
        by_words[wk] = k
        if c <= 0:
            rejected.append((k, c, 'нет показов в Wordstat (0)'))
            continue
        reason = next((why for rx, why in DROP if re.search(rx, k)), None)
        if reason and not (reason == 'другой бренд' and re.search(BRAND, k) and re.search(r'или|vs|лучше|сравн|аналог', k)):
            rejected.append((k, c, reason))
            continue
        branded = re.search(BRAND, k) is not None
        code = re.search(r'\b[wa]\d{6,7}\b', k)
        if code:
            path = skus.get(code.group(0))
            if not path:
                rejected.append((k, c, 'артикул не найден на сайте'))
                continue
            chosen.append(dict(keyword=k, freq=c, cluster='Товар по артикулу', url=path, kind='product', branded=True))
            continue
        res = rule(k)
        if not res:
            rejected.append((k, c, 'нет подходящей страницы' if branded else 'нецелевой общий запрос'))
            continue
        cluster, path, kind = res
        if not branded and re.search(r'(^|\s)\d+(?!\s*(пост|розет|клавиш|мест|гнезд|модул))(\s|$)|wago|ваго|\d{2,}', k):
            rejected.append((k, c, 'общий запрос с номиналом/моделью другого производителя'))
            continue
        if not branded and not generic_ok(k):
            rejected.append((k, c, 'общий запрос вне ассортимента/другое значение'))
            continue
        if not branded and kind == 'brand':
            rejected.append((k, c, 'нецелевой общий запрос'))
            continue
        if path not in ARTICLES and path not in PAGES:
            rejected.append((k, c, 'целевая страница отсутствует: ' + path))
            continue
        chosen.append(dict(keyword=k, freq=c, cluster=cluster, url=path, kind=kind, branded=branded))
    # non-brand phrases: only frequent ones, a few per page (secondary keys)
    out, per_page = [], {}
    for r in chosen:
        if not r['branded']:
            if r['freq'] < GENERIC_MIN and r['kind'] != 'info':
                rejected.append((r['keyword'], r['freq'], f'общий запрос < {GENERIC_MIN}'))
                continue
            if r['kind'] == 'info' and r['freq'] < 50:
                rejected.append((r['keyword'], r['freq'], 'информационный общий запрос < 50'))
                continue
            n = per_page.get(r['url'], 0)
            if n >= GENERIC_PER_PAGE:
                rejected.append((r['keyword'], r['freq'], 'лимит общих запросов на страницу'))
                continue
            per_page[r['url']] = n + 1
        out.append(r)
    return out, rejected, seeds


def check(rows):
    """No cannibalisation: a keyword (and its word-set variant) belongs to exactly one page."""
    errors, seen = [], {}
    for r in rows:
        wk = ' '.join(sorted(r['keyword'].split()))
        if wk in seen and seen[wk] != r['url']:
            errors.append(f"{r['keyword']}: {seen[wk]} vs {r['url']}")
        seen[wk] = r['url']
    return errors


def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    rows, rejected, seeds = build(args[0] if args else None)
    if '--exact' in sys.argv:
        sys.path.insert(0, HERE)
        from wordstat import Wordstat
        ws = Wordstat()
        for i, r in enumerate(rows, 1):
            ws.top(exact_query(r['keyword']), 1)
            if i % 100 == 0:
                print(f'exact {i}/{len(rows)}', flush=True)
    exact = load_exact()
    errs = check(rows)
    if errs:
        raise SystemExit('cannibalisation:\n' + '\n'.join(errs))
    rows.sort(key=lambda r: (r['url'] != '/', r['url'], -r['freq']))
    with open(os.path.join(REPO, 'keywords_core.csv'), 'w', encoding='utf-8', newline='') as f:
        w = csv.writer(f)
        w.writerow(['keyword', 'frequency', 'frequency_exact', 'tier', 'cluster', 'intent', 'target_page', 'page_status'])
        for r in rows:
            ex = exact.get(exact_query(r['keyword']), '')
            w.writerow([r['keyword'], r['freq'], ex, tier(r['freq']), r['cluster'], intent_of(r['keyword'], r['kind']),
                        B + r['url'], 'новая статья (информационная страница)' if r['url'] in ARTICLES else 'существует'])
    with open(os.path.join(REPO, 'data', 'keywords_rejected.csv'), 'w', encoding='utf-8', newline='') as f:
        w = csv.writer(f)
        w.writerow(['phrase', 'frequency', 'reason'])
        for k, c, why in sorted(rejected, key=lambda x: -x[1]):
            w.writerow([k, c, why])
    pages = {}
    for r in rows:
        pages[r['url']] = pages.get(r['url'], 0) + 1
    print(f'keys: {len(rows)} (brand {sum(r["branded"] for r in rows)}), pages: {len(pages)}, '
          f'rejected: {len(rejected)}, seeds: {len(seeds)}')


if __name__ == '__main__':
    main()

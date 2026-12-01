"""Semantic core for barbax.ru (Werkel electrical accessories, GEO: Russia).

Frequencies are EXPERT ESTIMATES (tiers), not Wordstat exports: wordstat.yandex.ru
redirects anonymous visitors to passport.yandex.ru (login required), see the
document section "Ограничения". Tier legend (estimated monthly impressions, РФ):
  ВЧ  > 5 000;  СЧ  500–5 000;  НЧ  50–500;  мНЧ < 50.
Every row maps to exactly one target URL (no cannibalisation).
"""

B = 'https://barbax.ru'

# (cluster, target path, intent, [(keyword, tier), ...])
CLUSTERS = [
    ('Бренд / главная', '/', 'коммерческий/навигационный', [
        ('werkel', 'ВЧ'), ('веркель', 'СЧ'), ('werkel официальный сайт', 'СЧ'), ('werkel интернет магазин', 'СЧ'),
        ('веркель интернет магазин', 'НЧ'), ('werkel каталог', 'СЧ'), ('werkel каталог с ценами', 'НЧ'),
        ('werkel купить', 'СЧ'), ('werkel цена', 'НЧ'), ('werkel официальный дилер', 'НЧ'),
        ('werkel официальный представитель', 'мНЧ'), ('электроустановочные изделия werkel', 'НЧ'),
        ('электрика werkel', 'НЧ'), ('werkel магазин', 'НЧ'), ('веркель официальный сайт', 'НЧ'),
        ('barbax', 'мНЧ'), ('барбакс', 'мНЧ'), ('barbax ru', 'мНЧ'), ('werkel производитель', 'НЧ'),
        ('werkel чья фирма', 'НЧ'), ('werkel страна производитель', 'НЧ'),
        ('розетки и выключатели werkel официальный сайт', 'НЧ'), ('werkel с доставкой по россии', 'мНЧ'),
        ('werkel купить онлайн', 'мНЧ'), ('werkel интернет магазин официальный', 'мНЧ'),
    ]),
    ('Розетки и выключатели (общий раздел)', '/rozetki_i_vyklyuchateli', 'коммерческий', [
        ('розетки и выключатели werkel', 'СЧ'), ('розетки werkel и выключатели купить', 'НЧ'),
        ('выключатели и розетки веркель', 'НЧ'), ('розетки выключатели werkel каталог', 'НЧ'),
        ('розетки и выключатели werkel цена', 'НЧ'), ('дизайнерские розетки и выключатели', 'СЧ'),
        ('стеклянные розетки и выключатели', 'НЧ'), ('розетки и выключатели премиум', 'НЧ'),
        ('розетки и выключатели купить в интернет магазине', 'СЧ'), ('модульные розетки и выключатели werkel', 'мНЧ'),
        ('розетки и выключатели werkel отзывы', 'НЧ'), ('розетки и выключатели с доставкой', 'НЧ'),
    ]),
    ('Розетки', '/rozetki_i_vyklyuchateli/rozetki_werkel', 'коммерческий', [
        ('розетки werkel', 'СЧ'), ('розетка werkel', 'СЧ'), ('розетки веркель', 'НЧ'), ('розетка веркель', 'НЧ'),
        ('розетка с заземлением werkel', 'НЧ'), ('розетка werkel купить', 'НЧ'), ('розетка werkel цена', 'НЧ'),
        ('розетка werkel белая', 'НЧ'), ('розетка werkel черная', 'НЧ'), ('розетка werkel с usb', 'НЧ'),
        ('розетка usb type c werkel', 'НЧ'), ('розетка с крышкой werkel', 'НЧ'), ('влагозащищенная розетка werkel', 'НЧ'),
        ('розетка ip44 werkel', 'мНЧ'), ('двойная розетка werkel', 'НЧ'), ('розетка интернет werkel rj45', 'НЧ'),
        ('тв розетка werkel', 'НЧ'), ('hdmi розетка werkel', 'мНЧ'), ('телефонная розетка werkel', 'мНЧ'),
        ('розетка для плиты werkel', 'мНЧ'), ('акустическая розетка werkel', 'мНЧ'), ('розетка со шторками werkel', 'мНЧ'),
        ('беспроводная зарядка розетка werkel', 'мНЧ'), ('розетка werkel серебряный', 'мНЧ'),
        ('розетка werkel слоновая кость', 'мНЧ'), ('розетка werkel графит', 'мНЧ'),
        ('розетка с заземлением купить', 'СЧ'), ('розетка usb встраиваемая купить', 'НЧ'),
        ('компьютерная розетка rj45 купить', 'НЧ'), ('розетка werkel как разобрать', 'НЧ'),
    ]),
    ('Выключатели (общий)', '/rozetki_i_vyklyuchateli/vyklyuchateli-werkel', 'коммерческий', [
        ('выключатели werkel', 'СЧ'), ('выключатель werkel', 'СЧ'), ('выключатель веркель', 'НЧ'),
        ('выключатели werkel купить', 'НЧ'), ('выключатель werkel цена', 'НЧ'), ('выключатель werkel белый', 'НЧ'),
        ('выключатель werkel черный', 'НЧ'), ('выключатель света werkel', 'НЧ'), ('клавишный выключатель werkel', 'мНЧ'),
        ('выключатель werkel как разобрать', 'НЧ'), ('выключатель werkel как снять клавишу', 'НЧ'),
        ('кнопочный выключатель werkel', 'мНЧ'), ('выключатель звонка werkel', 'мНЧ'),
    ]),
    ('Одноклавишные выключатели', '/rozetki_i_vyklyuchateli/vyklyuchateli-werkel/odnoklavishnye_vyklyuchateli_werkel', 'коммерческий', [
        ('одноклавишный выключатель werkel', 'НЧ'), ('выключатель одноклавишный werkel купить', 'НЧ'),
        ('выключатель одноклавишный веркель', 'мНЧ'), ('выключатель одноклавишный белый werkel', 'мНЧ'),
        ('одноклавишный выключатель werkel черный', 'мНЧ'), ('выключатель одноклавишный купить', 'СЧ'),
    ]),
    ('Двухклавишные выключатели', '/rozetki_i_vyklyuchateli/vyklyuchateli-werkel/dvuhklavishnye_vyklyuchateli_werkel', 'коммерческий', [
        ('двухклавишный выключатель werkel', 'НЧ'), ('выключатель двухклавишный werkel купить', 'НЧ'),
        ('выключатель двухклавишный веркель', 'мНЧ'), ('двухклавишный выключатель werkel схема подключения', 'НЧ'),
        ('выключатель двухклавишный купить', 'СЧ'), ('двухклавишный выключатель werkel белый', 'мНЧ'),
    ]),
    ('Трехклавишные выключатели', '/rozetki_i_vyklyuchateli/vyklyuchateli-werkel/tryohklavishnyj_vyklyuchatel_werkel', 'коммерческий', [
        ('трехклавишный выключатель werkel', 'НЧ'), ('выключатель трехклавишный веркель', 'мНЧ'),
        ('трехклавишный выключатель werkel купить', 'мНЧ'), ('трехклавишный выключатель схема подключения', 'НЧ'),
        ('выключатель трехклавишный купить', 'НЧ'),
    ]),
    ('Проходные выключатели', '/rozetki_i_vyklyuchateli/vyklyuchateli-werkel/prohodnye_vyklyuchateli_werkel', 'коммерческий', [
        ('проходной выключатель werkel', 'НЧ'), ('проходной выключатель веркель', 'мНЧ'),
        ('проходной выключатель werkel схема подключения', 'НЧ'), ('проходной выключатель werkel двухклавишный', 'мНЧ'),
        ('проходной выключатель купить', 'СЧ'), ('переключатель werkel', 'мНЧ'),
        ('проходной выключатель werkel одноклавишный', 'мНЧ'),
    ]),
    ('Перекрестные выключатели', '/rozetki_i_vyklyuchateli/vyklyuchateli-werkel/perekrestnye_vyklyuchateli', 'коммерческий', [
        ('перекрестный выключатель werkel', 'мНЧ'), ('перекрестный выключатель купить', 'НЧ'),
        ('перекрестный переключатель схема', 'НЧ'), ('перекрестный выключатель веркель', 'мНЧ'),
    ]),
    ('Выключатели с подсветкой', '/rozetki_i_vyklyuchateli/vyklyuchateli-werkel/vyklyuchateli_s_podsvetkoj', 'коммерческий', [
        ('выключатель с подсветкой werkel', 'НЧ'), ('выключатель werkel с подсветкой купить', 'мНЧ'),
        ('выключатель с подсветкой веркель', 'мНЧ'), ('выключатель с подсветкой купить', 'СЧ'),
        ('двухклавишный выключатель с подсветкой werkel', 'мНЧ'), ('выключатель с индикатором werkel', 'мНЧ'),
    ]),
    ('Сенсорные выключатели', '/rozetki_i_vyklyuchateli/vyklyuchateli-werkel/sensornyj_vyklyuchatel_werkel', 'коммерческий', [
        ('сенсорный выключатель werkel', 'НЧ'), ('сенсорный выключатель веркель', 'мНЧ'),
        ('сенсорный выключатель werkel с подсветкой', 'мНЧ'), ('сенсорный выключатель werkel проходной', 'мНЧ'),
        ('сенсорный выключатель werkel двухклавишный', 'мНЧ'), ('сенсорный выключатель купить', 'СЧ'),
        ('сенсорный выключатель werkel схема подключения', 'мНЧ'), ('сенсорный выключатель света', 'СЧ'),
    ]),
    ('Диммеры', '/rozetki_i_vyklyuchateli/vyklyuchateli-werkel/dimmer', 'коммерческий', [
        ('диммер werkel', 'НЧ'), ('диммер веркель', 'мНЧ'), ('светорегулятор werkel', 'мНЧ'),
        ('диммер werkel для светодиодных ламп', 'мНЧ'), ('диммер werkel сенсорный', 'мНЧ'),
        ('диммер werkel поворотный', 'мНЧ'), ('диммер купить', 'СЧ'), ('диммер для led ламп купить', 'НЧ'),
    ]),
    ('Карточные выключатели', '/rozetki_i_vyklyuchateli/vyklyuchateli-werkel/kartochnye_vyklyuchateli_werkel', 'коммерческий', [
        ('карточный выключатель werkel', 'мНЧ'), ('карточный выключатель для гостиницы', 'НЧ'),
        ('электронный карточный выключатель', 'мНЧ'), ('карт ридер выключатель для отеля купить', 'мНЧ'),
    ]),
    ('Клавиши и кнопки', '/rozetki_i_vyklyuchateli/vyklyuchateli-werkel/klavishi_i_knopki', 'коммерческий', [
        ('клавиши для выключателя werkel', 'мНЧ'), ('кнопка звонка werkel', 'мНЧ'),
        ('клавиша werkel купить', 'мНЧ'), ('кнопочный выключатель без фиксации werkel', 'мНЧ'),
    ]),
    ('Накладки и клавиши', '/rozetki_i_vyklyuchateli/nakladki_i_klavishi_werkel', 'коммерческий', [
        ('накладки werkel', 'НЧ'), ('накладка на розетку werkel', 'мНЧ'), ('набор клавиш werkel', 'мНЧ'),
        ('накладка для диммера werkel', 'мНЧ'), ('накладка hdmi werkel', 'мНЧ'), ('накладка rj45 werkel', 'мНЧ'),
        ('сменные клавиши werkel', 'мНЧ'),
    ]),
    ('Рамки (общий)', '/ramki_werkel', 'коммерческий', [
        ('рамки werkel', 'СЧ'), ('рамка werkel', 'СЧ'), ('рамки веркель', 'НЧ'), ('рамки werkel купить', 'НЧ'),
        ('рамки werkel каталог', 'НЧ'), ('рамки для розеток и выключателей werkel', 'НЧ'),
        ('рамка werkel на 2 поста', 'НЧ'), ('рамка werkel на 3 поста', 'НЧ'), ('рамка werkel на 1 пост', 'НЧ'),
        ('рамка werkel на 4 поста', 'мНЧ'), ('рамка werkel на 5 постов', 'мНЧ'), ('стеклянные рамки werkel', 'НЧ'),
        ('металлические рамки werkel', 'мНЧ'), ('деревянные рамки werkel', 'мНЧ'), ('рамки для розеток купить', 'СЧ'),
        ('рамка для розетки двойная', 'СЧ'), ('рамки для выключателей стекло', 'НЧ'), ('werkel рамка вертикальная', 'мНЧ'),
        ('рамки werkel цена', 'мНЧ'),
    ]),
    ('Серия Favorit', '/ramki_werkel/ramki_favorit', 'коммерческий', [
        ('werkel favorit', 'НЧ'), ('рамки werkel favorit', 'НЧ'), ('веркель фаворит', 'мНЧ'),
        ('рамка favorit werkel стекло', 'мНЧ'), ('werkel favorit черный', 'мНЧ'), ('werkel favorit белый', 'мНЧ'),
        ('werkel favorit купить', 'мНЧ'), ('werkel favorit на 2 поста', 'мНЧ'), ('werkel фаворит рамка', 'мНЧ'),
    ]),
    ('Favorit белый', '/ramki_werkel/ramki_favorit/favorit_belyj', 'коммерческий', [
        ('рамка werkel favorit белая стекло', 'мНЧ'), ('белая стеклянная рамка werkel', 'мНЧ')]),
    ('Favorit черный', '/ramki_werkel/ramki_favorit/favorit-chernyj', 'коммерческий', [
        ('рамка werkel favorit черная', 'мНЧ'), ('черная стеклянная рамка для розеток', 'мНЧ')]),
    ('Favorit дымчатый', '/ramki_werkel/ramki_favorit/favorit-dymchatyj', 'коммерческий', [('werkel favorit дымчатый', 'мНЧ')]),
    ('Favorit шампань', '/ramki_werkel/ramki_favorit/favorit-shampan', 'коммерческий', [('werkel favorit шампань', 'мНЧ')]),
    ('Favorit белый матовый', '/ramki_werkel/ramki_favorit/favorit-belyj-matovyj', 'коммерческий', [('werkel favorit белый матовый', 'мНЧ')]),
    ('Favorit мокко', '/ramki_werkel/ramki_favorit/favorit_mokko', 'коммерческий', [('werkel favorit мокко', 'мНЧ')]),
    ('Favorit латте', '/ramki_werkel/ramki_favorit/favorit-latte', 'коммерческий', [('werkel favorit латте', 'мНЧ')]),
    ('Favorit серый', '/ramki_werkel/ramki_favorit/favorit-seryj', 'коммерческий', [('werkel favorit серый', 'мНЧ')]),
    ('Favorit молочный', '/ramki_werkel/ramki_favorit/favorit-molochnyj', 'коммерческий', [('werkel favorit молочный', 'мНЧ')]),
    ('Favorit натуральное стекло', '/ramki_werkel/ramki_favorit/favorit_naturalnoe_steklo', 'коммерческий', [('рамка werkel натуральное стекло', 'мНЧ')]),
    ('Серия Favorit Runda', '/ramki_werkel/ramki_favorit_runda', 'коммерческий', [
        ('werkel favorit runda', 'НЧ'), ('круглые рамки werkel', 'мНЧ'), ('рамка с круглым вырезом werkel', 'мНЧ'),
        ('werkel runda', 'мНЧ')]),
    ('Favorit Runda белый', '/ramki_werkel/ramki_favorit_runda/favorit_runda_belyj', 'коммерческий', [('favorit runda белый', 'мНЧ')]),
    ('Favorit Runda черный', '/ramki_werkel/ramki_favorit_runda/favorit_runda_chernyj', 'коммерческий', [('favorit runda черный', 'мНЧ')]),
    ('Favorit Runda коричневый', '/ramki_werkel/ramki_favorit_runda/favorit_runda_korichnevyj', 'коммерческий', [('favorit runda коричневый', 'мНЧ')]),
    ('Серия Stark', '/ramki_werkel/ramki_stark', 'коммерческий', [
        ('werkel stark', 'НЧ'), ('рамки werkel stark', 'мНЧ'), ('веркель старк', 'мНЧ'), ('werkel stark черный', 'мНЧ'),
        ('werkel stark белый', 'мНЧ'), ('werkel stark графит', 'мНЧ')]),
    ('Stark серебряный', '/ramki_werkel/ramki_stark/stark-serebryanyj', 'коммерческий', [('werkel stark серебряный', 'мНЧ')]),
    ('Stark слоновая кость', '/ramki_werkel/ramki_stark/stark-slonovaya-kost', 'коммерческий', [('werkel stark слоновая кость', 'мНЧ')]),
    ('Серия Snabb', '/ramki_werkel/ramki_snabb', 'коммерческий', [
        ('werkel snabb', 'НЧ'), ('рамки werkel snabb', 'мНЧ'), ('веркель снабб', 'мНЧ'), ('werkel snabb золото', 'мНЧ')]),
    ('Серия Snabb Basic', '/ramki_werkel/ramki_snabb_basic_werkel', 'коммерческий', [
        ('werkel snabb basic', 'мНЧ'), ('пластиковые рамки werkel', 'мНЧ')]),
    ('Серия Palacio', '/ramki_werkel/ramki_palacio', 'коммерческий', [
        ('werkel palacio', 'НЧ'), ('рамки werkel palacio', 'мНЧ'), ('werkel palacio gracia', 'мНЧ'),
        ('рамки с золотом werkel', 'мНЧ'), ('werkel palacio золото', 'мНЧ')]),
    ('Серия Antik', '/ramki_werkel/ramki_antik', 'коммерческий', [
        ('werkel antik', 'НЧ'), ('рамки werkel antik', 'мНЧ'), ('рамки под старину для розеток', 'мНЧ'),
        ('werkel antik бронза', 'мНЧ'), ('классические рамки для розеток', 'НЧ')]),
    ('Серия Antik Runda', '/ramki_werkel/ramki_antik_runda_werkel', 'коммерческий', [('werkel antik runda', 'мНЧ')]),
    ('Серия Legend', '/ramki_werkel/ramki_legend', 'коммерческий', [
        ('werkel legend', 'НЧ'), ('деревянные рамки для розеток', 'НЧ'), ('рамки из дерева werkel', 'мНЧ'),
        ('werkel legend венге', 'мНЧ')]),
    ('Серия Stream', '/ramki_werkel/ramki_stream', 'коммерческий', [('werkel stream', 'мНЧ'), ('рамки werkel stream', 'мНЧ')]),
    ('Серия Elite', '/ramki_werkel/ramki_elite', 'коммерческий', [('werkel elite', 'мНЧ'), ('рамки werkel elite', 'мНЧ')]),
    ('Серия Baguette', '/ramki_werkel/ramki_baguette', 'коммерческий', [('werkel baguette', 'мНЧ'), ('рамки werkel багет', 'мНЧ')]),
    ('Серия Platinum', '/ramki_werkel/ramki_platinum', 'коммерческий', [('werkel platinum', 'мНЧ'), ('алюминиевые рамки для розеток', 'НЧ')]),
    ('Серия Acrylic', '/ramki_werkel/ramki_acrylic', 'коммерческий', [('werkel acrylic', 'мНЧ'), ('акриловые рамки для розеток', 'мНЧ')]),
    ('Серия Aluminium', '/ramki_werkel/ramki_aluminium', 'коммерческий', [('werkel aluminium', 'мНЧ'), ('рамки werkel алюминий', 'мНЧ'), ('металлические рамки для розеток', 'НЧ')]),
    ('Серия Fiore', '/ramki_werkel/ramki_fiore', 'коммерческий', [('werkel fiore', 'мНЧ'), ('рамки werkel fiore', 'мНЧ')]),
    ('Серия Hammer', '/ramki_werkel/ramki_hammer', 'коммерческий', [('werkel hammer', 'мНЧ'), ('рамки werkel hammer', 'мНЧ')]),
    ('Серия Diamant', '/ramki_werkel/ramki_diamant', 'коммерческий', [('werkel diamant', 'мНЧ'), ('зеркальные рамки для розеток', 'мНЧ')]),
    ('Серия Metallic', '/ramki_werkel/ramki_metallic', 'коммерческий', [('werkel metallic', 'мНЧ'), ('рамки werkel metallic', 'мНЧ')]),
    ('Терморегуляторы (общий)', '/termoregulyatory_werkel', 'коммерческий', [
        ('терморегулятор werkel', 'СЧ'), ('терморегулятор веркель', 'НЧ'), ('термостат werkel', 'НЧ'),
        ('терморегулятор для теплого пола werkel', 'НЧ'), ('терморегулятор werkel купить', 'НЧ'),
        ('терморегулятор werkel цена', 'мНЧ'), ('терморегулятор werkel инструкция', 'НЧ'),
        ('терморегулятор werkel схема подключения', 'НЧ'), ('терморегулятор werkel белый', 'мНЧ'),
        ('терморегулятор werkel черный', 'мНЧ'), ('терморегулятор для теплого пола купить', 'СЧ'),
        ('терморегулятор встраиваемый в рамку', 'мНЧ'), ('терморегулятор werkel ошибка', 'мНЧ'),
    ]),
    ('Механические терморегуляторы', '/termoregulyatory_werkel/termoregulyatory_werkel_mekhanicheskie', 'коммерческий', [
        ('механический терморегулятор werkel', 'НЧ'), ('терморегулятор werkel с поворотной ручкой', 'мНЧ'),
        ('механический терморегулятор для теплого пола', 'НЧ'), ('терморегулятор механический купить', 'НЧ'),
    ]),
    ('Программируемые терморегуляторы', '/termoregulyatory_werkel/programmiruemye_termoregulyatory', 'коммерческий', [
        ('программируемый терморегулятор werkel', 'НЧ'), ('электронный терморегулятор werkel', 'мНЧ'),
        ('программируемый терморегулятор для теплого пола', 'НЧ'), ('терморегулятор с недельным программированием', 'мНЧ'),
        ('терморегулятор werkel как настроить', 'мНЧ'),
    ]),
    ('Сенсорные терморегуляторы', '/termoregulyatory_werkel/termoregulyator-senser', 'коммерческий', [
        ('сенсорный терморегулятор werkel', 'НЧ'), ('терморегулятор сенсорный для теплого пола', 'НЧ'),
        ('терморегулятор werkel с сенсорным экраном', 'мНЧ'),
    ]),
    ('Умные терморегуляторы', '/termoregulyatory_werkel/umnye_termoregulyatory_werkel', 'коммерческий', [
        ('умный терморегулятор werkel', 'НЧ'), ('терморегулятор werkel wi-fi', 'НЧ'),
        ('терморегулятор с wifi для теплого пола', 'НЧ'), ('терморегулятор werkel приложение', 'мНЧ'),
        ('терморегулятор werkel алиса', 'мНЧ'), ('умный дом werkel', 'мНЧ'),
    ]),
    ('Накладной монтаж', '/rozetki_i_vyklyuchateli/nakladnye_rozetki_i_vyklyuchateli_werkel', 'коммерческий', [
        ('накладные розетки и выключатели werkel', 'НЧ'), ('накладные розетки werkel', 'мНЧ'),
        ('открытая проводка розетки и выключатели', 'НЧ'), ('розетки для наружной проводки купить', 'НЧ'),
    ]),
    ('Розетки накладного монтажа', '/rozetki_i_vyklyuchateli/nakladnye_rozetki_i_vyklyuchateli_werkel/rozetki_nakladnogo_montazha_werkel', 'коммерческий', [
        ('накладная розетка werkel', 'мНЧ'), ('розетка накладная с заземлением', 'НЧ')]),
    ('Ретро-розетки', '/rozetki_i_vyklyuchateli/nakladnye_rozetki_i_vyklyuchateli_werkel/rozetki_nakladnogo_montazha_werkel/rozetki_werkel_retro', 'коммерческий', [
        ('ретро розетки werkel', 'НЧ'), ('ретро розетки', 'СЧ'), ('ретро розетка купить', 'НЧ'), ('розетки в стиле ретро', 'НЧ'),
        ('керамические ретро розетки', 'мНЧ')]),
    ('Коммуникационные ретро-розетки', '/rozetki_i_vyklyuchateli/nakladnye_rozetki_i_vyklyuchateli_werkel/rozetki_nakladnogo_montazha_werkel/kommunikacionnye_retro_rozetki', 'коммерческий', [
        ('ретро тв розетка', 'мНЧ'), ('ретро розетка интернет', 'мНЧ')]),
    ('Выключатели накладного монтажа', '/rozetki_i_vyklyuchateli/nakladnye_rozetki_i_vyklyuchateli_werkel/vyklyuchateli_nakladnogo_montazha_werkel', 'коммерческий', [
        ('накладной выключатель werkel', 'мНЧ'), ('выключатель накладной купить', 'НЧ')]),
    ('Ретро-выключатели', '/rozetki_i_vyklyuchateli/nakladnye_rozetki_i_vyklyuchateli_werkel/vyklyuchateli_nakladnogo_montazha_werkel/vyklyuchatel_retro_werkel', 'коммерческий', [
        ('ретро выключатели werkel', 'НЧ'), ('ретро выключатель', 'СЧ'), ('поворотный выключатель ретро', 'НЧ'),
        ('выключатели в стиле ретро', 'НЧ')]),
    ('Рамки накладного монтажа', '/rozetki_i_vyklyuchateli/nakladnye_rozetki_i_vyklyuchateli_werkel/ramki_nakladnogo_montazha_werkel', 'коммерческий', [
        ('рамка для накладной розетки', 'мНЧ'), ('ретро рамка для розетки', 'мНЧ')]),
    ('Аксессуары накладного монтажа', '/rozetki_i_vyklyuchateli/nakladnye_rozetki_i_vyklyuchateli_werkel/aksessuary_dlya_nakladnogo_montazha', 'коммерческий', [
        ('ретро изоляторы купить', 'НЧ'), ('ретро распределительная коробка', 'мНЧ'), ('изоляторы для ретро проводки', 'мНЧ')]),
    ('Кабели накладного монтажа', '/rozetki_i_vyklyuchateli/nakladnye_rozetki_i_vyklyuchateli_werkel/kabeli_dlya_nakladnogo_montazha_werkel', 'коммерческий', [
        ('кабель для накладного монтажа', 'мНЧ'), ('провод для открытой проводки ретро', 'мНЧ')]),
    ('Ретро-кабель', '/kabel_retro', 'коммерческий', [
        ('ретро кабель', 'НЧ'), ('ретро провод', 'НЧ'), ('витой ретро провод купить', 'НЧ'), ('ретро кабель werkel', 'мНЧ'),
        ('витой провод для ретро проводки', 'НЧ'), ('ретро провод 2х1.5', 'мНЧ'), ('ретро провод 3х2.5', 'мНЧ')]),
    ('Vintage (ретро-коллекция)', '/vintage-werkel', 'коммерческий', [
        ('werkel vintage', 'мНЧ'), ('ретро проводка werkel', 'НЧ'), ('ретро электрика', 'НЧ'),
        ('ретро проводка купить', 'НЧ'), ('ретро проводка в деревянном доме', 'НЧ')]),
    ('Датчики движения', '/rozetki_i_vyklyuchateli/datchiki_dvizheniya_werkel', 'коммерческий', [
        ('датчик движения werkel', 'мНЧ'), ('встраиваемый датчик движения в рамку', 'мНЧ'),
        ('датчик движения для освещения встраиваемый', 'НЧ')]),
    ('Монтажные коробки', '/rozetki_i_vyklyuchateli/montazhnye_korobki_werkel', 'коммерческий', [
        ('монтажная коробка werkel', 'мНЧ'), ('подрозетник werkel', 'мНЧ'), ('подрозетники для гипсокартона', 'НЧ'),
        ('подрозетник для бетона', 'НЧ')]),
    ('Управление жалюзи', '/rozetki_i_vyklyuchateli/upravlenie_zhalyuzi_werkel', 'коммерческий', [
        ('выключатель для жалюзи werkel', 'мНЧ'), ('выключатель для рольставней', 'НЧ'), ('выключатель жалюзи', 'НЧ')]),
    ('Вывод кабеля', '/rozetki_i_vyklyuchateli/vyvod_kabelya_werkel', 'коммерческий', [
        ('вывод кабеля werkel', 'мНЧ'), ('вывод кабеля для кухни', 'мНЧ'), ('вывод кабеля в рамку', 'мНЧ')]),
    ('Заглушки', '/rozetki_i_vyklyuchateli/vyvod_kabelya_werkel/zaglushki_vyklyuchatelej_i_rozetok_werkel', 'коммерческий', [
        ('заглушка werkel', 'мНЧ'), ('заглушка для рамки', 'мНЧ'), ('заглушка на подрозетник', 'НЧ')]),
    ('Удлинители', '/udliniteli-werkel', 'коммерческий', [
        ('удлинитель werkel', 'НЧ'), ('удлинитель веркель', 'мНЧ'), ('удлинитель с usb werkel', 'мНЧ'),
        ('розеточный блок werkel', 'мНЧ'), ('дизайнерский удлинитель', 'мНЧ'), ('удлинитель с usb купить', 'НЧ')]),
    ('LED-подсветка', '/led_podsvetka', 'коммерческий', [
        ('подсветка лестницы werkel', 'мНЧ'), ('подсветка ступеней встраиваемая', 'НЧ'),
        ('светильник для подсветки лестницы', 'НЧ'), ('led подсветка werkel', 'мНЧ'), ('подсветка для лестницы в стену', 'НЧ')]),
    ('Автоматические выключатели', '/avtomaticheskie-vyklyuchateli', 'коммерческий', [
        ('автоматический выключатель werkel', 'НЧ'), ('автомат werkel', 'мНЧ'), ('автомат 16а купить', 'НЧ'),
        ('автоматический выключатель 1p c16', 'НЧ'), ('модульное оборудование werkel', 'мНЧ'),
        ('автомат 25а купить', 'мНЧ')]),
    ('УЗО', '/avtomaticheskie-vyklyuchateli/ustrojstva_zashchitnogo_otklyucheniya', 'коммерческий', [
        ('узо werkel', 'мНЧ'), ('узо 40а 30ма купить', 'НЧ'), ('устройство защитного отключения купить', 'НЧ')]),
    ('Дифавтоматы', '/avtomaticheskie-vyklyuchateli/differencialnye_avtomaty', 'коммерческий', [
        ('дифавтомат werkel', 'мНЧ'), ('дифференциальный автомат 16а 30ма', 'НЧ'), ('дифавтомат купить', 'НЧ')]),
    ('Клеммники', '/avtomaticheskie-vyklyuchateli/klemmniki', 'коммерческий', [
        ('клеммы соединительные werkel', 'мНЧ'), ('клемма соединительная 5 проводная', 'мНЧ'), ('клеммники для проводов купить', 'НЧ')]),
    ('Акции', '/specials', 'коммерческий', [('werkel скидки', 'мНЧ'), ('werkel акция', 'мНЧ'), ('розетки и выключатели распродажа', 'мНЧ')]),
    ('Доставка и оплата', '/oplata_i_dostavka', 'транзакционный/сервис', [
        ('werkel доставка', 'мНЧ'), ('купить розетки с доставкой по россии', 'мНЧ'), ('barbax доставка', 'мНЧ')]),
    ('Контакты', '/contacts', 'навигационный', [('barbax контакты', 'мНЧ'), ('werkel магазин москва адрес', 'мНЧ')]),
    ('О компании', '/o_kompanii_internet-magazin_barbax_produkcii_verkel', 'навигационный', [
        ('barbax отзывы', 'мНЧ'), ('werkel отзывы покупателей', 'НЧ'), ('werkel качество отзывы', 'НЧ')]),
    ('Инструкции', '/rukovodstvo_po_ehkspluatacii', 'информационный', [
        ('werkel инструкция', 'НЧ'), ('werkel руководство по эксплуатации', 'мНЧ'), ('werkel паспорт изделия', 'мНЧ')]),
    ('Обзор: выключатель с подсветкой', '/obzor_vyklyuchatelya_s_podsvetkoj_werkel', 'информационный', [
        ('как подключить выключатель с подсветкой', 'НЧ'), ('выключатель с подсветкой схема подключения', 'НЧ'),
        ('почему мигает лампа с выключателем с подсветкой', 'НЧ')]),
    ('Обзор: сенсорный выключатель', '/obzor_sensornogo_vyklyuchatelya_s_podsvetkoj_werkel', 'информационный', [
        ('как подключить сенсорный выключатель', 'НЧ'), ('сенсорный выключатель нужен ли ноль', 'мНЧ'),
        ('сенсорный выключатель отзывы', 'мНЧ')]),
    ('Производитель Werkel', '/werkel-official', 'навигационный', [
        ('бренд werkel', 'мНЧ'), ('werkel все товары', 'мНЧ')]),
]

# Geo modifiers -> mapped to the homepage (single landing for the whole РФ; regional pages are NOT
# recommended without a real local presence, see Yandex quality guidelines on doorways).
GEO_CITIES = ['москва', 'спб', 'санкт-петербург', 'новосибирск', 'екатеринбург', 'казань', 'нижний новгород',
              'челябинск', 'красноярск', 'самара', 'уфа', 'ростов-на-дону', 'омск', 'краснодар', 'воронеж',
              'пермь', 'волгоград', 'тюмень', 'саратов', 'сочи']
GEO_HEADS = [('розетки werkel купить', '/rozetki_i_vyklyuchateli/rozetki_werkel'),
             ('werkel', '/'),
             ('рамки werkel', '/ramki_werkel')]

# Information demand that should be covered by NEW blog articles (proposed URLs)
INFO = [
    ('Статья: как подключить проходной выключатель', '/blog/kak-podklyuchit-prohodnoj-vyklyuchatel', [
        ('как подключить проходной выключатель', 'СЧ'), ('схема проходного выключателя с двух мест', 'НЧ'),
        ('проходной выключатель схема подключения', 'СЧ'), ('схема подключения перекрестного выключателя', 'НЧ')]),
    ('Статья: как подключить двухклавишный выключатель', '/blog/kak-podklyuchit-dvuhklavishnyj-vyklyuchatel', [
        ('как подключить двухклавишный выключатель', 'СЧ'), ('схема двухклавишного выключателя', 'НЧ')]),
    ('Статья: как выбрать терморегулятор для тёплого пола', '/blog/kak-vybrat-termoregulyator-dlya-teplogo-pola', [
        ('как выбрать терморегулятор для теплого пола', 'НЧ'), ('какой терморегулятор лучше для теплого пола', 'НЧ'),
        ('как подключить терморегулятор теплого пола', 'НЧ'), ('датчик температуры теплого пола', 'НЧ')]),
    ('Статья: как выбрать рамку и собрать розеточный блок', '/blog/kak-vybrat-ramku-werkel', [
        ('как выбрать рамку для розеток', 'мНЧ'), ('как собрать блок розеток в одну рамку', 'мНЧ'),
        ('расстояние между подрозетниками 71 мм', 'НЧ'), ('как установить рамку на розетку', 'НЧ')]),
    ('Статья: как разобрать розетку и выключатель Werkel', '/blog/kak-razobrat-rozetku-werkel', [
        ('как снять рамку werkel', 'мНЧ'), ('как разобрать выключатель werkel', 'мНЧ')]),
    ('Статья: ретро-проводка в деревянном доме', '/blog/retro-provodka-v-derevyannom-dome', [
        ('ретро проводка своими руками', 'НЧ'), ('монтаж ретро проводки на изоляторах', 'НЧ')]),
    ('Статья: высота установки розеток и выключателей', '/blog/vysota-ustanovki-rozetok', [
        ('на какой высоте устанавливать розетки', 'СЧ'), ('высота выключателя от пола', 'НЧ')]),
    ('Статья: Werkel — чей бренд и где производится', '/blog/werkel-chej-brend', [
        ('werkel какая страна', 'НЧ'), ('werkel или schneider', 'мНЧ'), ('werkel или legrand', 'мНЧ')]),
    ('Статья: USB-розетка — что выбрать', '/blog/kak-vybrat-usb-rozetku', [
        ('какую usb розетку выбрать', 'мНЧ'), ('розетка с usb type c мощность', 'мНЧ')]),
]


def rows():
    out = []
    for cluster, path, intent, kws in CLUSTERS:
        for kw, tier in kws:
            out.append(dict(keyword=kw, tier=tier, cluster=cluster, intent=intent, url=B + path))
    for head, path in GEO_HEADS:
        for city in GEO_CITIES:
            out.append(dict(keyword=f'{head} {city}', tier='мНЧ' if head != 'werkel' else 'НЧ',
                            cluster='ГЕО (РФ)', intent='коммерческий + гео', url=B + path))
    for cluster, path, kws in INFO:
        for kw, tier in kws:
            out.append(dict(keyword=kw, tier=tier, cluster=cluster, intent='информационный',
                            url=B + path + ' (новая статья)'))
    seen, res = set(), []
    for r in out:
        if r['keyword'] in seen:
            continue
        seen.add(r['keyword']); res.append(r)
    return res


if __name__ == '__main__':
    r = rows()
    print(len(r))

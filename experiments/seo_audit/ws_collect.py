#!/usr/bin/env python3
"""Step 1 of the semantic core: collect raw Wordstat data (cached in data/wordstat_raw.jsonl).

Usage: YC_API_KEY=... YC_FOLDER_ID=... python3 -I ws_collect.py
Collects:
  * topRequests (up to 2000 phrases, region 225 «Россия») for brand, series and category seeds;
  * the broad-match frequency of every key of the previous core (semantics.py).
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import semantics as SEM  # noqa: E402
from wordstat import Wordstat  # noqa: E402

# Brand seeds — every query containing the brand is relevant for a Werkel-only shop.
BRAND_SEEDS = ['werkel', 'веркель', 'werkel розетки', 'werkel выключатель', 'werkel рамка', 'werkel терморегулятор',
               'веркель розетки', 'веркель выключатели', 'веркель рамки', 'werkel ретро', 'barbax', 'werkel купить']
SERIES = ['gallant', 'stark', 'favorit', 'favorit runda', 'snabb', 'slab', 'antik', 'antik runda', 'palacio',
          'legend', 'stream', 'elite', 'baguette', 'platinum', 'acrylic', 'aluminium', 'fiore', 'hammer',
          'diamant', 'metallic', 'vintage', 'retro']
SERIES_SEEDS = ['werkel ' + s for s in SERIES]
# Generic category seeds — filtered later (other brands / unrelated meanings are dropped).
GENERIC_SEEDS = [
    'розетки и выключатели', 'розетки и выключатели купить', 'дизайнерские розетки', 'розетка купить',
    'розетка с usb', 'розетка с заземлением', 'розетка интернет rj45', 'тв розетка', 'двойная розетка',
    'розетка с крышкой', 'выключатель купить', 'выключатель света', 'проходной выключатель', 'перекрестный выключатель',
    'выключатель с подсветкой', 'сенсорный выключатель', 'диммер', 'диммер для светодиодных ламп',
    'двухклавишный выключатель', 'трехклавишный выключатель', 'одноклавишный выключатель', 'карточный выключатель',
    'рамка для розеток', 'рамки для розеток и выключателей', 'стеклянные рамки для розеток', 'рамка на 2 поста',
    'терморегулятор для теплого пола', 'терморегулятор теплого пола купить', 'программируемый терморегулятор',
    'терморегулятор wifi', 'механический терморегулятор', 'умный терморегулятор',
    'ретро розетки', 'ретро выключатели', 'ретро проводка', 'ретро кабель', 'витой провод',
    'накладные розетки', 'накладной выключатель', 'датчик движения для освещения', 'управление жалюзи выключатель',
    'вывод кабеля', 'заглушка для розетки', 'подрозетник', 'монтажная коробка', 'удлинитель', 'удлинитель с usb',
    'автоматический выключатель', 'узо', 'дифавтомат', 'клеммники', 'светодиодная подсветка ступеней',
    'розетка с беспроводной зарядкой', 'розетка с таймером', 'hdmi розетка', 'акустическая розетка',
    'черные розетки и выключатели', 'белые розетки и выключатели', 'розетки цвета шампань', 'розетки под золото',
    'умная розетка', 'умный выключатель', 'выключатель с пультом', 'радиовыключатель',
    # informational
    'как подключить выключатель', 'как подключить розетку', 'схема подключения проходного выключателя',
    'как подключить двухклавишный выключатель', 'высота розеток', 'высота выключателя от пола',
    'как выбрать терморегулятор', 'как подключить терморегулятор', 'как выбрать розетки и выключатели',
    'как установить рамку', 'как поменять розетку', 'как подключить диммер', 'как подключить датчик движения',
]


def main():
    ws = Wordstat()
    seeds = BRAND_SEEDS + SERIES_SEEDS + GENERIC_SEEDS
    for i, s in enumerate(seeds, 1):
        ws.top(s, 2000 if s in BRAND_SEEDS else 300)
        if i % 20 == 0:
            print(f'seeds {i}/{len(seeds)}, api calls {ws.calls}', flush=True)
    old = [r['keyword'] for r in SEM.rows()]
    for i, k in enumerate(old, 1):
        ws.top(k, 20)
        if i % 50 == 0:
            print(f'old core {i}/{len(old)}, api calls {ws.calls}', flush=True)
    print('done; api calls this run:', ws.calls)


if __name__ == '__main__':
    main()

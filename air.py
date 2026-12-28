"""Воздух в Ереване: показания на сейчас и средние за каждый день.

python3 air.py --data папка   (запускать можно часто: источник спрашивает, только когда показаниям почти 3 часа)
В папке: air-yerevan.json, последние показания, и air-yerevan-days.json, все дни с февраля 2019 года.
Источник: открытые данные airquality.am. Там просят скачивать не чаще раза в час и только нужное: показания это полкилобайта,
а файл с днями (300 КБ) берётся один раз в сутки, когда у нас ещё нет вчерашнего дня.
"""
import argparse, csv, datetime, io, json, os, sys, urllib.request

YEREVAN = datetime.timezone(datetime.timedelta(hours=4))
AGENT = 'air-quality-reader/1.0'
EVERY = datetime.timedelta(minutes=170)  # сбор раз в 3 часа; запуски идут каждые 20 минут, поэтому чуть меньше трёх
PAUSE = datetime.timedelta(hours=1)  # источник молчит или отдаёт старое: снова спрашиваем не раньше чем через час
START = '2019-01-01'  # раньше данных не бывает: одна строка с 1970 годом растянула бы ряд на десятки лет
NOW = 'https://airquality.am/en/air-quality-app/v1/region/yerevan.json'
DAYS = 'https://airquality.am/data/city_avg_daily.csv'
# Лицензия обязана лежать в самих файлах (ODbL 1.0, пункт 4.2), приложение показывает её под карточкой
SOURCE = {'name': 'AirQuality.am', 'url': 'https://airquality.am/en/air-quality/yerevan',
          'license': {'name': 'ODbL 1.0', 'url': 'https://opendatacommons.org/licenses/odbl/1-0/'}}
# Индекс US EPA по PM2.5 в редакции 2024 года: от, до (мкг/м³), индекс от, до. Сверено с числами самого сайта
STEPS = ((0, 9, 0, 50), (9.1, 35.4, 51, 100), (35.5, 55.4, 101, 150), (55.5, 125.4, 151, 200), (125.5, 225.4, 201, 300), (225.5, 325.4, 301, 500))


def clock():
    return datetime.datetime.now(datetime.timezone.utc)


def age(old, key):
    """Сколько прошло с отметки в прошлом файле. Файла или отметки нет: очень давно."""
    try:
        return clock() - datetime.datetime.fromisoformat(old[key])
    except (KeyError, TypeError, ValueError):
        return datetime.timedelta.max


def due(old):
    """Пора ли спрашивать источник."""
    return age(old, 'time') >= EVERY and age(old, 'asked') >= PAUSE


def index(pm):
    pm = int(pm * 10 + 1e-6) / 10
    for low, high, a, b in STEPS:
        if pm <= high:
            return round((b - a) / (high - low) * (max(pm, low) - low) + a)
    return 500


def number(v, low, high):
    """Число в разумных пределах или None: пустое, текст и чепуха датчика дальше не идут."""
    try:
        v = float(v)
    except (TypeError, ValueError):
        return None
    return v if low <= v <= high else None


def get(url, limit):
    request = urllib.request.Request(url, headers={'User-Agent': AGENT})
    with urllib.request.urlopen(request, timeout=30) as r:
        data = r.read(limit + 1)
    if len(data) > limit:
        raise ValueError('answer is too long')
    return data.decode('utf-8')


def current(text):
    """Показания в том виде, в каком их читает приложение. Без индекса, PM2.5 или времени ответ негодный."""
    j = json.loads(text)
    time = datetime.datetime.fromisoformat(j['measurement_time'])
    aqi, pm = number(j.get('aqi'), 0, 1000), number(j.get('pm2.5'), 0, 5000)
    if aqi is None or pm is None or time.tzinfo is None:
        raise ValueError('no index, PM2.5 or time zone')
    if time > clock() + datetime.timedelta(hours=1):
        raise ValueError('time in the future')  # иначе старые показания вечно выглядели бы свежими
    out = {'time': time.astimezone(datetime.timezone.utc).isoformat(timespec='seconds'), 'aqi': round(aqi), 'pm25': pm}
    for key, name, low, high in (('pm10', 'pm10', 0, 5000), ('temperature', 'temperature', -60, 60), ('humidity', 'humidity', 0, 100), ('stations', 'station_count', 1, 100000)):
        v = number(j.get(name), low, high)
        if v is not None:
            out[key] = int(v) if key == 'stations' else v
    return {**out, 'source': SOURCE}


def daily(text, city='yerevan'):
    """{день: средний PM2.5}"""
    book = {}
    for row in csv.DictReader(io.StringIO(text)):
        v = number(row['avg_pm2.5'], 0, 5000)
        if row['region_slug'] != city or v is None:
            continue
        try:
            day = str(datetime.date.fromisoformat(row['timestamp'][:10]))
        except (TypeError, ValueError):  # одна негодная строка не отменяет остальные
            continue
        if day >= START:
            book[day] = v
    if not book:
        raise ValueError('no days')
    return book


def packed(book):
    """Дни подряд от первого: средний индекс и PM2.5, null, если за день данных нет."""
    first, last = (datetime.date.fromisoformat(d) for d in (min(book), max(book)))
    pm = [book.get(str(first + datetime.timedelta(i))) for i in range((last - first).days + 1)]
    return {'first': str(first), 'aqi': [None if v is None else index(v) for v in pm], 'pm25': pm, 'source': SOURCE}


def unpacked(j):
    first = datetime.date.fromisoformat(j['first'])
    days = {str(first + datetime.timedelta(i)): number(v, 0, 5000) for i, v in enumerate(j['pm25'])}
    return {d: v for d, v in days.items() if v is not None and d >= START}


def save(path, x):
    with open(path + '.new', 'w', encoding='utf-8', newline='\n') as f:
        f.write(json.dumps(x, ensure_ascii=False, separators=(',', ':')) + '\n')
    os.replace(path + '.new', path)


def main():
    a = argparse.ArgumentParser()
    a.add_argument('--data', required=True)
    folder, failed = a.parse_args().data, 0
    path, last = os.path.join(folder, 'air-yerevan.json'), None
    try:
        with open(path, encoding='utf-8') as f:
            last = json.load(f)
    except (OSError, ValueError):  # первый запуск или испорченный файл
        pass
    if not due(last):
        print('not yet')
        return
    asked = {'asked': clock().isoformat(timespec='seconds')}
    try:
        save(path, {**current(get(NOW, 100_000)), **asked})
        print('now: ok')
    except Exception as e:  # прежние показания остаются со своим временем, меняется только время вопроса
        failed += 1
        if isinstance(last, dict):
            save(path, {**last, **asked})
        print('now:', type(e).__name__)  # без текста ошибки: в нём бывают слова источника, а журнал GitHub понимает команды
    path = os.path.join(folder, 'air-yerevan-days.json')
    old, book = None, {}
    if os.path.exists(path):
        try:
            with open(path, encoding='utf-8') as f:
                old = json.load(f)
            book = unpacked(old)
        except Exception as e:  # файл испорчен: собираем историю заново
            print('old days:', type(e).__name__)
    now = clock().astimezone(YEREVAN)
    yesterday, before = (str(now.date() - datetime.timedelta(n)) for n in (1, 2))
    if yesterday not in book and (now.hour >= 5 or before not in book):  # новый день у источника появляется около половины пятого утра
        try:
            book.update(daily(get(DAYS, 5_000_000)))
        except Exception as e:
            failed += 1
            print('days:', type(e).__name__)
    book = {d: v for d, v in book.items() if d <= yesterday}  # сегодняшний день ещё не кончился
    if book and packed(book) != old:
        save(path, packed(book))
        print('days: saved, %d, last %s' % (len(book), max(book)))
    sys.exit(failed and 1)


if __name__ == '__main__':
    main()

"""Collect published EI characteristics and the official archive of program rates."""
import argparse
from datetime import datetime
from html.parser import HTMLParser
import json
from pathlib import Path
import re

from data_common import CONFIG, DATA, fetch, publish

BASE = 'https://srv129.services.gc.ca/ei_regions/eng/'
EXCLUSIONS = {'02': "St. John's", '60': 'Whitehorse', '62': 'Yellowknife', '64': 'Iqaluit', '66': 'Charlottetown'}


class Table(HTMLParser):
    """Read federal table cells, excluding inline footnote links and expansions."""
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.tables, self.headings, self.cells = [], [], None
        self.table = self.text = self.heading = None
        self.sup = 0

    def handle_starttag(self, tag, attrs):
        if tag == 'h1':
            self.heading = []
        if tag == 'table':
            self.table = []
            self.tables.append((dict(attrs).get('id'), self.table))
        if self.table is not None:
            if tag == 'tr':
                self.cells = []
            if tag in ('td', 'th'):
                self.text = []
            if tag == 'sup':
                self.sup += 1

    def handle_endtag(self, tag):
        if tag == 'h1' and self.heading is not None:
            self.headings.append(' '.join(''.join(self.heading).split()))
            self.heading = None
        if tag == 'sup' and self.sup:
            self.sup -= 1
        if tag in ('td', 'th') and self.text is not None:
            self.cells.append(' '.join(''.join(self.text).split()))
            self.text = None
        if tag == 'tr' and self.cells is not None:
            self.table.append(self.cells)
            self.cells = None
        if tag == 'table':
            self.table = None

    def handle_data(self, data):
        if self.heading is not None:
            self.heading.append(data)
        if self.text is not None and not self.sup:
            self.text.append(data)


def read(raw):
    out = Table()
    out.feed(raw.decode('utf-8-sig'))
    return out


def label(start, end):
    return f'{start:%b} {start.day}, {start.year} – {end:%b} {end.day}, {end.year}'


def current(raw):
    doc = read(raw)
    m = re.search(r'period of (\w+ \d{1,2}, \d{4}) to (\w+ \d{1,2}, \d{4})', ' '.join(doc.headings))
    if not m:
        raise ValueError('Missing effective dates')
    start, end = (datetime.strptime(item, '%B %d, %Y').date() for item in m.groups())
    rows = dict(doc.tables)['regions']
    if len(rows[0]) != 8 or 'Insured Hours' not in rows[0][4] or 'Maximum' not in rows[0][6]:
        raise ValueError('Unexpected program columns')
    iso = start.isoformat()
    areas = {}
    for row in rows[1:]:
        if len(row) == 1:
            continue  # A province heading precedes its regional rows.
        province, code, name, rate, hours, minimum, maximum, weeks = row
        if not re.fullmatch(r'\d{2}', code) or code in areas:
            raise ValueError('Invalid or duplicate region')
        if code in EXCLUSIONS:
            name += ' (excluding ' + EXCLUSIONS[code] + ')'
        rate, hours, minimum, maximum, weeks = float(rate), int(hours), int(minimum), int(maximum), int(weeks)
        if not (0 <= rate <= 100 and hours > 0 and 0 < minimum <= maximum and weeks > 0):
            raise ValueError('Unexpected program values')
        areas[code] = {'name': f'{name} · {province}', 'rows': {iso: [[n, ''] for n in (rate, hours, minimum, maximum, weeks)]}}
    if len(areas) < 60 or (end - start).days not in range(25, 40):
        raise ValueError('Incomplete national program table')
    return {'periods': {iso: label(start, end)}, 'areas': areas}


def historic(raw, year, regions):
    rows = next(t for _, t in read(raw).tables if any(row[:2] == ['Code', 'EI Economic Region Name'] for row in t))
    headers = next(row[2:] for row in rows if row[:2] == ['Code', 'EI Economic Region Name'])
    periods = {}
    for item in headers:
        first, last = item.split(' / ')
        start = datetime.strptime(f'{year} {first}', '%Y %b %d').date()
        end = datetime.strptime(f'{year} {last}', '%Y %b %d').date()
        if end < start:
            end = end.replace(year=year + 1)
        periods[start.isoformat()] = label(start, end)
    areas = {}
    for row in rows:
        if not re.fullmatch(r'\d{2}', row[0]) or len(row) < 3:
            continue
        code = row[0]
        if code in areas or len(row[2:]) != len(periods):
            raise ValueError('Unexpected historical columns')
        values = [float(n) for n in row[2:]]
        if any(not 0 <= n <= 100 for n in values):
            raise ValueError('Invalid historical rate')
        areas[code] = {'name': regions.get(code, {}).get('name', row[1]),
                       'rows': {date: [[v, '']] for date, v in zip(periods, values)}}
    if len(areas) < 60:
        raise ValueError('Missing regional history')
    return {'areas': areas, 'periods': periods}


def merge(new, old):
    for date, name in new['periods'].items():
        old['periods'][date] = name
    for code, item in new['areas'].items():
        region = old['areas'].setdefault(code, {'name': item['name'], 'rows': {}})
        region['name'] = item['name']
        region['rows'].update(item['rows'])
    return old


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--cache', type=Path, help='Replay saved official pages')
    opts = parser.parse_args()
    def source(filename, url):
        return (opts.cache / filename).read_bytes() if opts.cache else fetch(BASE + url)
    rates = current(source('current.html', 'rates_cur.aspx'))
    latest = max(rates['periods'])
    path = DATA / 'characteristics.json'
    if path.exists():
        saved = json.loads(path.read_text())
        if latest < max(saved['periods']):
            raise ValueError('Stale program period')
        merge(rates, saved)
    else:
        saved = rates
    history = {'areas': {}, 'periods': {}}
    for year in range(CONFIG['archive_start'], int(latest[:4]) + 1):
        merge(historic(source(f'{year}.html', f'rates.aspx?id={year}'), year, rates['areas']), history)
    if latest in history['periods']:
        for code, area in rates['areas'].items():
            if history['areas'][code]['rows'][latest][0] != area['rows'][latest][0]:
                raise ValueError('Program and archive disagree for ' + code)
    publish({'characteristics': saved, 'history': history})


if __name__ == '__main__':
    main()

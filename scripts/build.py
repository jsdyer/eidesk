"""Publish accessible regional comparisons from the checked-in snapshot."""
from html import escape
import json
from pathlib import Path
import re
import shutil
from urllib.parse import urlencode
from xml.etree import ElementTree as ET

from data_common import CONFIG as C, DATA, ROOT
from search_metadata import add_search_metadata

TOOL = json.loads((ROOT / 'tool.json').read_text())
SLUG = TOOL['id']
BASE = 'https://coolcode.ca/' + SLUG + '/'
DIST = ROOT / 'dist'


def display(cell, unit):
    if not cell or cell[0] is None:
        result = 'Unavailable'
    elif unit == '$/hour':
        result = f'CA${cell[0]:,.2f}/h'
    elif unit == '%':
        result = f'{cell[0]:,.1f}%'
    else:
        result = f'{cell[0]:,} {unit}'
    return result + (f' [{cell[1]}]' if cell and cell[1] else '')


def links(items):
    return ''.join(f'<li><a href="{escape(i["url"])}">{escape(i["name"])}</a></li>' for i in items)


def results_links(prefix):
    return '<ul class="stories">' + ''.join(
        f'<li><a href="{prefix}{escape(p["slug"])}/">{escape(p["title"])}</a></li>' for p in C['presets']) + '</ul>'


def reading(group, preset, focus=None):
    rows = []
    metrics = C['groups'][preset['group']]['metrics']
    date = max(group['periods'])
    items = [group['areas'][preset[k]] for k in ('a', 'b')]
    selected = preset['metric'] if focus is None else focus
    metric = metrics[selected]
    cards = ''.join(f'<article><h3>{escape(a["name"])}</h3><strong>{display(a["rows"].get(date,[None]*len(metrics))[selected], metric["unit"])}</strong></article>' for a in items)
    for i, m in enumerate(metrics):
        cells = ''.join(f'<td>{display(a["rows"].get(date,[None]*len(metrics))[i], m["unit"])}</td>' for a in items)
        rows.append(f'<tr><th scope="row">{escape(m["name"])}</th>{cells}</tr>')
    header = ''.join(f'<th scope="col">{escape(x["name"])}</th>' for x in items)
    return (f'<p class="date">{escape(group["periods"][date])} · {escape(metric["name"])}</p><div class="cards">{cards}</div>'
            f'<div class="scroll"><table><caption>All measures for {escape(group["periods"][date])}</caption><thead><tr><th scope="col">Measure</th>{header}</tr></thead>'
            f'<tbody>{"".join(rows)}</tbody></table></div>')


def history(group, p, i, unit, dates):
    areas = [group['areas'][p[k]] for k in ('a','b')]
    header = ''.join(f'<th scope="col">{escape(a["name"])}</th>' for a in areas)
    rows = []
    for date in dates:
        cells = []
        for area in areas:
            row = area['rows'].get(date)
            cells.append('<td>' + display(row[i] if row else None, unit) + '</td>')
        rows.append(f'<tr><th scope="row">{escape(group["periods"][date])}</th>{"".join(cells)}</tr>')
    return ('<div class="scroll"><table><caption>Earlier published observations</caption><thead><tr>'
            f'<th scope="col">Reference period</th>{header}</tr></thead><tbody>{"".join(rows)}</tbody></table></div>')


def render_page(path, title, desc, body, depth, home=False):
    rel = '../' * depth or './'
    style = rel + 'style.css'
    safe_title, safe_desc = escape(title), escape(desc)
    toolbar = '<header><a href="https://coolcode.ca/">CoolCode.ca</a><a href="' + rel + 'results/">Saved comparisons</a></header>'
    page = (f'<!doctype html><html lang="en-CA"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
            f'<title>{safe_title} | {escape(C["title"])}</title><meta name="description" content="{safe_desc}"><link rel="stylesheet" href="{style}">'
            f'<link rel="canonical" href="{BASE}{path}"><script defer src="/assets/tool-metrics.js" referrerpolicy="no-referrer"></script>'
            + ('<script type="module" src="./app.mjs"></script>' if home else '') + '</head>'
            f'<body data-tool-id="{SLUG}"><a class="skip" href="#main">Skip to content</a>{toolbar}<main id="main">{body}'
            f'<section id="sources"><h2>Sources and interpretation</h2><p>{escape(C["method"])}</p><p>{escape(C["note"])}</p><ul>{links(C["sources"])}</ul></section>'
            f'<section><h2>Related reading</h2><ul>{links(C["related"])}</ul></section></main>'
            f'<footer><a href="{TOOL["source"]}">Source code and instructions</a> · <a href="https://coolcode.ca/report/?tool={SLUG}">Report an issue</a></footer></body></html>')
    if home:
        page = add_search_metadata(page, TOOL, category='ReferenceApplication')
    target = DIST / path / 'index.html'
    target.parent.mkdir(exist_ok=True, parents=True)
    target.write_text(page)


def main():
    groups = {k: json.loads((DATA / (k + '.json')).read_text()) for k in C['groups']}
    index = json.loads((DATA / 'index.json').read_text())
    shutil.copytree(ROOT / 'web', DIST, dirs_exist_ok=True)
    (DIST / 'config.json').write_text(json.dumps(C, ensure_ascii=False))
    p = C['presets'][0]
    controls = ''.join(f'<label>{label}<select id="{id}" disabled></select></label>' for id,label in (
        ('group','Dataset'),('period','Reference period'),('a','First area'),('b','Second area'),('measure','Measure')))
    postal = ('<p><a href="' + C['sources'][0]['url'] + '">Find my EI region by postal code on Canada.ca ↗</a></p>') if SLUG=='eidesk' else ''
    example = reading(groups[p['group']],p)
    content = (f'<p class="eyebrow">{escape(C["eyebrow"])}</p><h1>{escape(C["title"])}</h1><p class="lead">{escape(C["intro"])}</p>'
        '<p data-coolcode-commitments><small>No CoolCode account · No ads · <a href="https://coolcode.ca/about/#our-commitments">How CoolCode works</a></small></p>'
        f'{postal}<section><h2>Compare two areas</h2><form class="controls">{controls}</form><p id="status" role="status"></p>'
        f'<div id="output">{example}</div><noscript><p>Enable JavaScript to change the comparison. Saved comparisons below open as ordinary pages.</p></noscript>'
        f'</section><section><h2>Saved comparisons</h2>{results_links("results/")}</section><p class="checked">Sources checked {escape(index["checked_at"][:10])}. Selections stay in this browser.</p>')
    render_page('',C['search'],C['desc'],content,0,True)
    render_page('results/',C['search']+' · saved comparisons',C['desc'],
        f'<a href="../">← {escape(C["title"])}</a><h1>Saved comparisons</h1><p>{escape(C["desc"])}</p>{results_links("")}',1)
    paths=['','results/']
    for p in C['presets']:
        if not re.fullmatch(r'[a-z0-9]+(?:-[a-z0-9]+)*',p['slug']) or ('results/'+p['slug']+'/') in paths:
            raise ValueError('Invalid or repeated preset')
        group = groups[p['group']]
        metric=C['groups'][p['group']]['metrics'][p['metric']]
        path='results/'+p['slug']+'/'
        url='../../?'+urlencode({k:p[k] for k in ('group','a','b','metric')})
        body = f'<a href="../">← Saved comparisons</a><h1>{escape(p["title"])}</h1><p class="lead">{escape(p["detail"])}</p>'+reading(group,p)
        if SLUG == 'eidesk':
            annual = groups['history']
            body += '<h2>Regional EI unemployment rates</h2>'+history(annual,p,0,'%',sorted(annual['periods'],reverse=True)[:6])
        else:
            dates=sorted(group['periods'],reverse=True)
            same_season=[d for d in dates[1:] if d[-2:]==dates[0][-2:]][:4]
            body+=f'<h2>{escape(metric["name"])} in the same season</h2>'+history(group,p,p['metric'],metric['unit'],same_season)
        body+=f'<p><a class="button" href="{escape(url)}">Change areas or period</a></p>'
        render_page(path,p['title'],p['detail'],body,2)
        paths.append(path)
    root=ET.Element('urlset',xmlns='http://www.sitemaps.org/schemas/sitemap/0.9')
    for path in paths:
        ET.SubElement(ET.SubElement(root,'url'),'loc').text=BASE+path
    ET.ElementTree(root).write(DIST/'sitemap.xml',encoding='utf-8',xml_declaration=True)
    (DIST/'.nojekyll').touch()


if __name__ == '__main__':
    main()

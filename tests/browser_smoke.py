"""Exercise the release at a nested Pages-style path on a phone-sized screen."""
import functools
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread
from urllib.parse import parse_qs, urlsplit
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
cfg=json.loads((ROOT/'config.json').read_text())
slug=json.loads((ROOT/'tool.json').read_text())['id']
with TemporaryDirectory() as tmp:
    (Path(tmp)/slug).symlink_to(ROOT/'dist', target_is_directory=True)
    handler=functools.partial(SimpleHTTPRequestHandler,directory=tmp)
    with ThreadingHTTPServer(('127.0.0.1',0),handler) as server, sync_playwright() as p:
        Thread(target=server.serve_forever,daemon=True).start()
        browser=p.chromium.launch(executable_path=os.environ.get('CHROMIUM_PATH') or None)
        page=browser.new_page(viewport={'width':390,'height':844})
        errors=[]
        page.on('pageerror',lambda e:errors.append(str(e)))
        url=f'http://127.0.0.1:{server.server_port}/{slug}/'
        page.goto(url)
        assert page.get_by_role('link',name='Service Promise',exact=False).get_attribute('href') == 'https://coolcode.ca/servicepromise/#service=esdc-edsc.1003&standard=931'
        page.wait_for_function("document.querySelector('#a').options.length > 10")
        assert page.locator('.cards article').count()==2
        assert page.locator('.selected th').inner_text()==page.locator('#measure option:checked').inner_text()
        assert page.locator('a.postal').get_attribute('href') == cfg['sources'][0]['url']
        page.locator('[data-find="b"]').click()
        assert page.locator('#query').evaluate('el => document.activeElement === el')
        page.locator('#query').fill('not a region')
        assert page.locator('#choices button').count()==0
        page.locator('#query').fill('gaspesie')
        assert page.locator('#choices button').count()==1
        page.locator('#query').press('Enter')
        assert page.locator('#b').input_value()=='10'
        assert page.locator('.cards h3').last.inner_text()==page.locator('#b option:checked').inner_text()
        page.locator('[data-find="a"]').click()
        page.keyboard.press('Escape')
        assert not page.locator('#finder').is_visible()
        page.locator('#a').select_option('10')
        assert page.locator('#status').inner_text()=='Both selections show the same area.'
        page.locator('#a').select_option('52')
        page.locator('#measure').select_option('3')
        assert page.locator('.selected th').inner_text()==page.locator('#measure option:checked').inner_text()
        page.evaluate('Object.defineProperty(navigator,"clipboard",{value:undefined})')
        page.locator('#copy').click()
        link=page.locator('#copy-result input').input_value()
        assert link==page.url
        assert parse_qs(urlsplit(link).query)['b']==['10']
        page.goto(link)
        page.wait_for_function("document.querySelector('#b').value==='10'")
        assert page.locator('#a').input_value()=='52'
        assert page.locator('#measure').input_value()=='3'
        other=list(cfg['groups'])[1]
        page.locator('#group').select_option(other)
        page.wait_for_function("location.search.includes('group='+document.querySelector('#group').value)")
        page.locator('#a').select_option(index=5)
        page.wait_for_function("new URLSearchParams(location.search).get('a') === document.querySelector('#a').value")
        assert page.locator('.cards h3').first.inner_text()==page.locator('#a option:checked').inner_text()
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
        folder=ROOT/'browser-checks'
        folder.mkdir(exist_ok=True)
        page.screenshot(path=str(folder/'mobile-comparison.png'),full_page=True)
        page.goto(url+'results/'+cfg['presets'][1]['slug']+'/')
        assert page.locator('table').count()==2
        page.get_by_role('link',name='Change areas or period').click()
        page.wait_for_function("document.querySelector('#b').options.length > 10")
        assert page.locator('#b').input_value()==cfg['presets'][1]['b']
        page.goto(url+'?metric=constructor&a=unknown')
        page.wait_for_function("document.querySelector('#measure').options.length > 0")
        assert page.locator('.cards article').count()==2
        assert not errors,errors
        browser.close()
        server.shutdown()

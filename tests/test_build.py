import json
from pathlib import Path
import sys
import unittest
import xml.etree.ElementTree as ET
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
import build

class SavedResults(unittest.TestCase):
    def test_snapshot_and_result_pages(self):
        build.main()
        config=build.C
        urls=ET.parse(build.DIST/'sitemap.xml').findall('.//{*}loc')
        self.assertEqual(len(urls),2+len(config['presets']))
        for p in config['presets']:
            table=json.loads((build.DATA/(p['group']+'.json')).read_text())
            self.assertNotEqual(p['a'],p['b'])
            page=(build.DIST/'results'/p['slug']/'index.html').read_text()
            self.assertIn(table['periods'][max(table['periods'])],page)
            self.assertIn('Change areas or period',page)
            self.assertIn('<td>',page)
            self.assertEqual(page.count('rel="canonical"'),1)

    def test_snapshot_covers_every_period(self):
        for group in build.C['groups']:
            data=json.loads((build.DATA/(group+'.json')).read_text())
            dates={d for area in data['areas'].values() for d in area['rows']}
            self.assertEqual(set(data['periods']),dates)

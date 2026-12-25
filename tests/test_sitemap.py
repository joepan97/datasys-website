import json
import re
import unittest
import xml.etree.ElementTree as ET
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SITEMAP = ROOT / 'site' / 'sitemap.xml'
NS = {'sm': 'http://www.sitemaps.org/schemas/sitemap/0.9'}
EXPECTED_URLS = (
    'https://www.datasys.com.tw/',
    'https://www.datasys.com.tw/netapp.html',
    'https://www.datasys.com.tw/lto.html',
    'https://www.datasys.com.tw/parts.html',
    'https://www.datasys.com.tw/rental.html',
    'https://www.datasys.com.tw/security.html',
    'https://www.datasys.com.tw/ai.html',
    'https://www.datasys.com.tw/cases.html',
    'https://www.datasys.com.tw/about.html',
    'https://www.datasys.com.tw/contact.html',
    'https://www.datasys.com.tw/privacy-policy/',
    'https://www.datasys.com.tw/data-deletion/',
)


class SitemapTest(unittest.TestCase):
    def test_published_metadata_matches_sitemap(self):
        for entry in ET.parse(SITEMAP).findall('sm:url', NS):
            url = entry.findtext('sm:loc', namespaces=NS)
            path = url.removeprefix('https://www.datasys.com.tw/')
            if url.endswith('/'):
                path += 'index.html'
            with self.subTest(page=path):
                html = (SITEMAP.parent / path).read_text(encoding='utf-8')
                self.assertEqual(re.findall('<link rel="canonical" href="([^"]+)"', html), [url])
                self.assertEqual(re.findall('<meta property="og:url" content="([^"]+)"', html), [url])
                blocks = re.findall(r'<script type="application/ld\+json"[^>]*>(.*?)</script>', html, re.S)
                self.assertEqual(len(blocks), 1)
                graph = json.loads(blocks[0])['@graph']
                if path != 'index.html':
                    crumbs = next(n for n in graph if n['@type'] == 'BreadcrumbList')
                    self.assertEqual(crumbs['itemListElement'][-1]['item'], url)

    def test_content_dates_are_not_stale(self):
        dates = {e.findtext('sm:loc', namespaces=NS): e.findtext('sm:lastmod', namespaces=NS)
                 for e in ET.parse(SITEMAP).findall('sm:url', NS)}
        for path, minimum in [('', '2026-12-14'), ('ai.html', '2026-12-14'),
                              ('lto.html', '2026-12-03'), ('privacy-policy/', '2026-12-25'),
                              ('data-deletion/', '2026-12-25')]:
            self.assertGreaterEqual(dates['https://www.datasys.com.tw/' + path], minimum)

    def test_sitemap_contains_canonical_urls_with_lastmod_dates(self):
        root = ET.parse(SITEMAP).getroot()
        urls = root.findall('sm:url', NS)
        self.assertEqual(tuple(item.findtext('sm:loc', namespaces=NS) for item in urls), EXPECTED_URLS)
        self.assertTrue(all(item.find('sm:lastmod', NS) is not None for item in urls))
        for item in urls:
            value = item.findtext('sm:lastmod', namespaces=NS)
            self.assertIsNotNone(value)
            if value is None:
                continue
            with self.subTest(lastmod=value):
                self.assertEqual(date.fromisoformat(value).isoformat(), value)


if __name__ == '__main__':
    unittest.main()

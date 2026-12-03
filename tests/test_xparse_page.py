import json
import re
import unittest
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

SITE = Path(__file__).resolve().parents[1] / 'site'
URL = 'https://www.datasys.com.tw/xparse.html'


class XparsePageTest(unittest.TestCase):
    def test_home_and_ai_overview_lead_to_product(self):
        with self.subTest(page='home'):
            home = (SITE / 'index.html').read_text(encoding='utf-8')
            self.assertRegex(home, r'<a class="card" href="ai\.html">.*?<p>企業 AI 治理')
        with self.subTest(page='AI overview'):
            overview = (SITE / 'ai.html').read_text(encoding='utf-8')
            self.assertIn('href="xparse.html"', overview)
            self.assertNotIn('設備需求、零件急件、租賃詢價', overview)

    def test_product_has_canonical_and_matching_visible_faq_schema(self):
        path = SITE / 'xparse.html'
        self.assertTrue(path.is_file(), 'Xparse product page is missing')
        page = path.read_text(encoding='utf-8')
        self.assertIn(f'<link rel="canonical" href="{URL}">', page)
        self.assertIn(URL, (SITE / 'llms.txt').read_text(encoding='utf-8'))
        self.assertEqual(len(re.findall(r'<h1\b', page)), 1)
        self.assertNotRegex(page, '授權經銷商|原廠展示|合作分工|原廠提供')
        block = re.search(r'<script type="application/ld\+json" data-gen="inject_jsonld">(.*?)</script>', page, re.S)
        if block is None:
            self.fail('Missing static JSON-LD')
        graph = {node['@type']: node for node in json.loads(block[1])['@graph']}
        crumbs = graph['BreadcrumbList']['itemListElement']
        self.assertEqual([x['item'] for x in crumbs], ['https://www.datasys.com.tw/', 'https://www.datasys.com.tw/ai.html', URL])
        app = graph['SoftwareApplication']
        self.assertEqual(app['name'], 'Xparse AI Ruler')
        self.assertNotIn('offers', app)
        visible = re.findall(r'<details class="faq"><summary>([^<]+)</summary><p>([^<]+)</p></details>', page)
        structured = [(q['name'], q['acceptedAnswer']['text']) for q in graph['FAQPage']['mainEntity']]
        self.assertGreaterEqual(len(visible), 4)
        self.assertEqual(visible, structured)

    def test_hero_diagram_is_labeled_and_follows_the_sales_actions(self):
        page = (SITE / 'xparse.html').read_text(encoding='utf-8')
        hero = page.split('aria-labelledby="xparse-title"', 1)[1].split('</section>', 1)[0]
        diagram = re.search(r'<figure\b[^>]*>(.*?)</figure>', hero, re.S)
        if diagram is None:
            self.fail('No hero diagram')
        self.assertLess(hero.index('洽詢授權與採購</a>'), diagram.start())
        self.assertIn('治理流程示意', diagram[1])
        self.assertRegex(diagram[1], re.compile('人員與部門.*模型使用政策.*使用紀錄', re.S))

    def test_sales_buttons_distinguish_the_request_without_form_api(self):
        path = SITE / 'xparse.html'
        self.assertTrue(path.is_file(), 'Xparse product page is missing')
        page = path.read_text(encoding='utf-8')
        for label in ('預約產品展示', '洽詢授權與採購'):
            with self.subTest(label=label):
                link = re.search(r'<a\b[^>]*href="([^"]+)"[^>]*>' + label + '</a>', page)
                if link is None:
                    self.fail(f'Missing CTA: {label}')
                dest = urlsplit(link[1])
                self.assertEqual((dest.scheme, dest.path), ('mailto', 'sales@datasys.com.tw'))
                self.assertEqual(parse_qs(dest.query)['subject'], [f'Xparse｜{label}'])
        self.assertIn('href="tel:0226973311"', page)

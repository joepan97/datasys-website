import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / 'site'


class PausedProductTest(unittest.TestCase):
    def test_pause_page_is_not_indexable(self):
        html = (SITE / 'xparse.html').read_text(encoding='utf-8')
        self.assertIn('此頁面暫停提供', html)
        self.assertIn('<meta name="robots" content="noindex, nofollow">', html)
        self.assertNotRegex(html, 'canonical|application/ld[+]json|data-inquiry-form')
        for target in ['ai.html', 'contact.html']:
            self.assertIn(f'href="{target}"', html)

    def test_no_product_links_or_listing(self):
        for path in [*SITE.rglob('*.html'), SITE / 'sitemap.xml', SITE / 'llms.txt']:
            with self.subTest(path=path.name):
                self.assertNotIn('xparse', path.read_text(encoding='utf-8').lower())

    def test_generator_preserves_pause_and_policy_metadata(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            shutil.copytree(SITE, root / 'site')
            shutil.copytree(ROOT / 'tools', root / 'tools')
            subprocess.run([sys.executable, str(root / 'tools/inject_jsonld.py')],
                           check=True, capture_output=True)
            for name in ['xparse.html', 'privacy-policy/index.html', 'data-deletion/index.html']:
                with self.subTest(name=name):
                    self.assertEqual((SITE / name).read_bytes(), (root / 'site' / name).read_bytes())

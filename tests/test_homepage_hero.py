import ast
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def source_homepage():
    tree = ast.parse((ROOT / 'build.py').read_text(encoding='utf-8'))
    for node in tree.body:
        if isinstance(node, ast.Assign) and any(isinstance(target, ast.Name) and target.id == 'INDEX' for target in node.targets):
            return ast.literal_eval(node.value)
    raise AssertionError('INDEX template not found')


class HomepageHeroTest(unittest.TestCase):
    def test_home_hero_preserves_the_storage_message_and_legacy_template(self):
        for name, html in [('site', (ROOT / 'site/index.html').read_text(encoding='utf-8')), ('template', source_homepage())]:
            with self.subTest(name=name):
                match = re.search(r'<section class="hero hero-home">(.*?)</section>', html, re.S)
                if match is None:
                    self.fail('Homepage hero is missing')
                hero = match.group(1)
                self.assertRegex(hero, r'企業儲存與備份<br\s*/?><span>從建置到維護，都有人支援。</span>')
                self.assertIn('href="contact.html"', hero)
                self.assertIn('data-track-cta', hero)
                self.assertIn('IBM LTO', hero)

    def test_home_hero_offers_equipment_and_ai_paths_and_keeps_phone_in_header(self):
        html = (ROOT / 'site/index.html').read_text(encoding='utf-8')
        hero = html.split('<section class="hero hero-home">', 1)[1].split('</section>', 1)[0]
        actions = re.findall(r'<a\b[^>]*href="([^"]+)"[^>]*>([^<]+)</a>', hero)
        self.assertEqual(actions, [('contact.html', '洽詢設備與維護'), ('ai.html', '了解企業 AI 治理')])
        self.assertIn('href="tel:0226973311"', html.split('</header>', 1)[0])

    def test_home_ai_scenario_points_to_ai_overview(self):
        html = (ROOT / 'site/index.html').read_text(encoding='utf-8')
        scenario = html.split('03 / 企業 AI', 1)[1].split('</article>', 1)[0]
        self.assertIn('權限・用量・紀錄', scenario)
        self.assertIn('href="ai.html"', scenario)
        self.assertNotIn('想用 AI 自動化內部流程', scenario)


if __name__ == '__main__':
    unittest.main()

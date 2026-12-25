import shutil
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class ReleaseTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        for name in ('404.html', 'build.py'):
            shutil.copy(ROOT / name, self.root)
        self.site = self.root / 'site'
        self.site.mkdir()
        (self.site / 'index.html').write_text('published')

    def build(self, *args):
        return subprocess.run([sys.executable, 'build.py', *args], cwd=self.root,
                              capture_output=True, text=True)

    def test_default_and_explicit_publish_paths_are_blocked(self):
        for args in [(), ('--output', 'site'), ('--output', 'site/draft')]:
            with self.subTest(args=args):
                self.assertNotEqual(self.build(*args).returncode, 0)
                self.assertEqual((self.site / 'index.html').read_text(), 'published')
                self.assertEqual(list(self.site.iterdir()), [self.site / 'index.html'])

    def test_preview_is_isolated_and_never_overwritten(self):
        result = self.build('--output', 'preview')
        self.assertEqual(result.returncode, 0, result.stderr)
        for name in ('index.html', '404.html', 'contact.html'):
            self.assertTrue((self.root / 'preview' / name).is_file(), name)
        self.assertEqual((self.site / 'index.html').read_text(), 'published')
        self.assertNotEqual(self.build('--output', 'preview').returncode, 0)

    def test_archive_matches_release_tree(self):
        with zipfile.ZipFile(ROOT / 'site.zip') as archive:
            files = [str(p.relative_to(ROOT)) for p in (ROOT / 'site').rglob('*')
                     if p.is_file() and not p.name.startswith('.')]
            self.assertCountEqual(archive.namelist(), files)
            for name in files:
                self.assertEqual(archive.read(name), (ROOT / name).read_bytes(), name)

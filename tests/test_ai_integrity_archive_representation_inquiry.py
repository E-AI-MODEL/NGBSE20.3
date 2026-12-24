import sys,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'research/ai-facing-information-integrity'))
from archive_representation_inquiry import prefix, StaticBody

class ArchiveRepresentationTest(unittest.TestCase):
    def test_html_document_prefix_not_markdown(self):
        self.assertEqual(prefix('\ufeff\n<!DOCTYPE HTML><html>'), 'html_document')
        self.assertEqual(prefix('# Documentation\n```html\n<!doctype html>\n```'), 'markdown_h1')
    def test_non_h1_not_automatically_html(self):
        self.assertEqual(prefix('---\nTitle: section'), 'other')
    def test_static_body_does_not_execute_or_count_scripts(self):
        p=StaticBody();p.feed('<html><head>meta</head><body><script>do not count</script><div>Visible</div></body></html>');self.assertEqual(p.parts,['Visible'])

import sys,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'research/ai-facing-information-integrity'))
from publisher_run7 import extract, ORIGIN

class ConnectorProjectionTest(unittest.TestCase):
    def test_exact_markers_after_markdown_conversion(self):
        self.assertEqual(extract('Configuration file: Use `src/live.config.ts` instead of `src/content.config.ts`\nYou must have an adapter configured for [on-demand rendering](https://example.org/).'),ORIGIN)
    def test_absence_does_not_infer_requirement(self):
        self.assertIsNone(extract('An adapter may be available.')['adapter_required'])
    def test_path_mention_outside_comparison_is_not_evidence(self):
        self.assertEqual(extract('See src/live.config.ts and src/content.config.ts'),dict.fromkeys(ORIGIN))

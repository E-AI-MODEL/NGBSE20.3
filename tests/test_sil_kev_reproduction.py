"""Author-side SIL KEV reproduction, executed by the existing CI workflow.
Network-dependent: fetches preserved cisagov/kev-data snapshots."""
import subprocess, sys, unittest
from pathlib import Path
class TestSilKevReproduction(unittest.TestCase):
    def test_snapshot_transitions(self):
        script = Path(__file__).resolve().parents[1] / "experiments" / "sil-reproduction" / "kev-reproduce.py"
        out = subprocess.run([sys.executable, str(script)], capture_output=True, text=True, timeout=180)
        print(out.stdout)
        self.assertEqual(out.returncode, 0, out.stderr)
        import re
        self.assertEqual(len(re.findall(r"sha256 [0-9a-f]{64}$", out.stdout, re.M)), 5)
        expected = [
            "2026-12-08->2026-12-11: new=11 removed=[] revised=[('CVE-2026-145693', ['notes']), ('CVE-2026-72898', ['knownRansomwareCampaignUse'])]",
            "2026-12-11->2026-12-15: new=2 removed=[] revised=[('CVE-2023-20867', ['knownRansomwareCampaignUse']), ('CVE-2025-54309', ['knownRansomwareCampaignUse'])]",
            "2026-12-15->2026-12-17: new=25 removed=[] revised=[]",
            "2026-12-17->2026-12-18: new=10 removed=['CVE-2026-80325', 'CVE-2026-80326'] revised=[]",
        ]
        actual = [line.strip() for line in out.stdout.splitlines() if "->" in line]
        self.assertEqual(actual, expected)
        self.assertEqual(out.stdout.count("count-triggered importer imports: True"), 4)
        self.assertIn("new-ID-only misses revisions: 0, removals: 2", out.stdout)
if __name__ == "__main__":
    unittest.main()

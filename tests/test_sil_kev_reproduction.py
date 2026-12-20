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
        self.assertIn("CVE-2023-20867", out.stdout)
        self.assertIn("CVE-2025-54309", out.stdout)
        self.assertIn("CVE-2026-80325", out.stdout)
        self.assertIn("CVE-2026-80326", out.stdout)
if __name__ == "__main__":
    unittest.main()

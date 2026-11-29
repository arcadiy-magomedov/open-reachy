import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]


class FreeCADAutomationTest(unittest.TestCase):
    def test_feature_history_and_export_round_trips(self):
        with tempfile.TemporaryDirectory() as directory:
            result = subprocess.run(
                [
                    sys.executable,
                    str(ROOT / "scripts/run_freecad.py"),
                    str(ROOT / "scripts/freecad_smoke.py"),
                    "--output-dir", directory,
                ],
                cwd=ROOT,
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            report = json.loads(
                (Path(directory) / "diagnostics.json").read_text()
            )
            self.assertAlmostEqual(
                report["coupon_volume_mm3"],
                report["expected_coupon_volume_mm3"],
                places=6,
            )
            self.assertEqual(report["assembly_solids"], 2)
            self.assertAlmostEqual(report["instance_clearance_mm"], 20)
            self.assertTrue(report["stl_closed"])
            self.assertFalse(report["robot_manufacturing_ready"])
            for output in report["outputs"].values():
                self.assertGreater((Path(directory) / output).stat().st_size, 0)


if __name__ == "__main__":
    unittest.main()

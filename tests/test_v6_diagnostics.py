import tempfile
import unittest
from pathlib import Path
from self_repair import SelfRepairEngine

class V6DiagnosticsTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.engine = SelfRepairEngine(data_dir=self.temp.name)

    def tearDown(self):
        self.temp.cleanup()

    def test_inspection_targets_v6_sources(self):
        checks = self.engine.inspect_project()
        names = [item["file"] for item in checks]
        self.assertEqual(
            names,
            ["main.py", "engines/engine_v5_9.py", "self_repair.py"]
        )
        self.assertTrue(all(item["status"] == "PASS" for item in checks), checks)

    def test_diagnostics_report_is_written(self):
        report = self.engine.run_diagnostics()
        self.assertIn("project_checks", report)
        self.assertTrue(self.engine.report_file.is_file())

if __name__ == "__main__":
    unittest.main()

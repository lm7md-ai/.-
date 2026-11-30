"""Regression guard for unique Pages artifacts and required public acceptance."""
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

class PagesRecoveryTests(unittest.TestCase):
    def test_attempt_specific_names_and_metadata_gate(self):
        workflow = (ROOT / ".github/workflows/update-and-deploy.yml").read_text()
        name = "github-pages-" + "$" + "{{ github.run_id }}-" + "$" + "{{ github.run_attempt }}"
        self.assertIn("name: " + name, workflow)
        self.assertIn("artifact_name: " + name, workflow)
        self.assertIn("ARTIFACT_NAME: " + name, workflow)
        self.assertLess(workflow.index("Confirm unique Pages artifact is visible"), workflow.index("Deploy static website"))
        self.assertIn('if [ "$count" -eq 1 ]', workflow)
        self.assertIn('if [ "$count" -gt 1 ]', workflow)
        self.assertIn("actions: read", workflow)
        self.assertIn(r"\.github/workflows/update-and-deploy\.yml", workflow)
        self.assertIn("NABD_REQUIRE_PUBLIC: '1'", workflow)

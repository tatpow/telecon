import re
import unittest
from pathlib import Path

from build_windows import windows_version
from version import APP_VERSION


class BuildVersionTests(unittest.TestCase):
    def test_beta_label_maps_to_windows_numeric_version(self):
        self.assertEqual(windows_version("v0.3.0b"), "0.3.0.0")
        self.assertEqual(windows_version("v0.3.1b"), "0.3.1.0")
        self.assertEqual(windows_version("v0.3.2b"), "0.3.2.0")
        self.assertEqual(windows_version("v0.4.0b"), "0.4.0.0")
        self.assertEqual(windows_version("v0.2.0b"), "0.2.0.0")
        self.assertEqual(windows_version("v0.2.0b3"), "0.2.0.3")
        self.assertEqual(windows_version("v1.0.0rc2"), "1.0.0.2")
        self.assertEqual(windows_version("0.2.0"), "0.2.0.0")

    def test_existing_four_component_version_is_supported(self):
        self.assertEqual(windows_version("2026.10.17.1"), "2026.10.17.1")

    def test_unsafe_labels_and_out_of_range_versions_are_rejected(self):
        for label in ("../v0.2.0b", "v0.2", "v0.2.0beta", "v0.2.0b/1", "1.2.3.65536", "v65536.0.0"):
            with self.subTest(label=label), self.assertRaises(ValueError):
                windows_version(label)


class ReleaseWorkflowTests(unittest.TestCase):
    def test_build_workflow_triggers_on_tags_and_matches_app_version(self):
        workflow = (Path(__file__).resolve().parent.parent / ".github" / "workflows" / "build.yml").read_text(encoding="utf-8")
        default_match = re.search(r"^\s*default:\s*(\S+)\s*$", workflow, re.MULTILINE)
        self.assertIsNotNone(default_match)
        self.assertEqual(default_match.group(1), APP_VERSION)
        self.assertIn("\npermissions:\n  contents: read\n", workflow)
        self.assertIn("tags: ['v*']", workflow)
        self.assertIn("github.ref_type == 'tag' && github.ref_name", workflow)
        self.assertIn("\n  release:\n", workflow)
        self.assertIn("needs: package", workflow)
        self.assertIn("if: github.ref_type == 'tag' && startsWith(github.ref_name, 'v')", workflow)
        self.assertRegex(workflow, r"uses:\s+actions/download-artifact@[0-9a-f]{40}\b")
        release_job = workflow.split("\n  release:\n", 1)[1]
        self.assertRegex(release_job, r"uses:\s+actions/checkout@[0-9a-f]{40}\b")
        self.assertIn("GH_REPO: ${{ github.repository }}", release_job)
        self.assertIn('--repo "$GH_REPO"', release_job)
        self.assertIn('gh release create "$TAG"', workflow)
        self.assertIn("--verify-tag", workflow)


if __name__ == "__main__":
    unittest.main()
